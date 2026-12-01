import os
import json
import time
import shutil
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModel
from peft import get_peft_model, LoraConfig, TaskType
from sklearn.metrics import mean_squared_error

torch.set_num_threads(12)

MODEL_NAME = "DeepPavlov/rubert-base-cased"
MAX_LENGTH = 256
BATCH_SIZE = 32
EPOCHS = 3
LEARNING_RATE = 2e-4
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class ResumeVacancyDataset(Dataset):
    def __init__(self, filepath, tokenizer, max_length):
        self.data = []
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                self.data.append(json.loads(line))
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        text = f"{item['resume_text']} [SEP] {item['vacancy_text']}"
        encoding = self.tokenizer(
            text, truncation=True, max_length=self.max_length,
            padding="max_length", return_tensors="pt"
        )
        return {
            "input_ids": encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "label": torch.tensor(item["true_score"], dtype=torch.float32)
        }


class MatchingModel(nn.Module):
    def __init__(self, model_name):
        super().__init__()
        self.bert = AutoModel.from_pretrained(model_name)
        hidden_size = self.bert.config.hidden_size

        peft_config = LoraConfig(
            task_type=TaskType.SEQ_CLS, r=8, lora_alpha=16,
            lora_dropout=0.1, target_modules=["query", "value"]
        )
        self.bert = get_peft_model(self.bert, peft_config)
        self.bert.print_trainable_parameters()

        self.head = nn.Sequential(
            nn.Linear(hidden_size, 128), nn.ReLU(),
            nn.Dropout(0.1), nn.Linear(128, 1), nn.Sigmoid()
        )

    def forward(self, input_ids, attention_mask):
        outputs = self.bert(input_ids=input_ids, attention_mask=attention_mask)
        cls_embedding = outputs.last_hidden_state[:, 0, :]
        return self.head(cls_embedding).squeeze(-1)


def ndcg_at_k(y_true, y_pred, k=5):
    order = np.argsort(-np.array(y_pred))
    ranked_true = np.array(y_true)[order][:k]
    dcg = np.sum(ranked_true / np.log2(np.arange(2, len(ranked_true) + 2)))
    ideal = np.sort(y_true)[::-1][:k]
    idcg = np.sum(ideal / np.log2(np.arange(2, len(ideal) + 2)))
    return dcg / idcg if idcg > 0 else 0.0


def mrr(y_true, y_pred):
    order = np.argsort(-np.array(y_pred))
    for rank, idx in enumerate(order, start=1):
        if y_true[idx] >= 0.7:
            return 1.0 / rank
    return 0.0


def evaluate_loader(model, loader):
    model.eval()
    preds, trues = [], []
    with torch.no_grad():
        for batch in loader:
            input_ids = batch["input_ids"].to(DEVICE)
            attention_mask = batch["attention_mask"].to(DEVICE)
            labels = batch["label"].to(DEVICE)
            outputs = model(input_ids, attention_mask)
            preds.extend(outputs.cpu().tolist())
            trues.extend(labels.cpu().tolist())
    model.train()
    return trues, preds


def train():
    print(f"Устройство: {DEVICE}")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = MatchingModel(MODEL_NAME).to(DEVICE)

    train_dataset = ResumeVacancyDataset("data/processed/full/train.jsonl", tokenizer, MAX_LENGTH)
    val_dataset = ResumeVacancyDataset("data/processed/full/val.jsonl", tokenizer, MAX_LENGTH)
    test_dataset = ResumeVacancyDataset("data/processed/full/test.jsonl", tokenizer, MAX_LENGTH)

    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE, shuffle=False)

    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE)
    criterion = nn.MSELoss()

    history = {"epoch": [], "train_loss": [], "val_mse": [], "val_ndcg": []}

    print(f"Обучение, {EPOCHS} эпох")
    for epoch in range(EPOCHS):
        model.train()
        epoch_loss = 0.0
        for batch in train_loader:
            input_ids = batch["input_ids"].to(DEVICE)
            attention_mask = batch["attention_mask"].to(DEVICE)
            labels = batch["label"].to(DEVICE)

            optimizer.zero_grad()
            outputs = model(input_ids, attention_mask)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            epoch_loss += loss.item()

        train_loss = epoch_loss / len(train_loader)
        trues, preds = evaluate_loader(model, val_loader)
        val_mse = mean_squared_error(trues, preds)
        val_ndcg = ndcg_at_k(trues, preds, k=5)

        history["epoch"].append(epoch + 1)
        history["train_loss"].append(round(train_loss, 4))
        history["val_mse"].append(round(val_mse, 4))
        history["val_ndcg"].append(round(val_ndcg, 4))

        print(f"Эпоха {epoch + 1}/{EPOCHS} | Train Loss: {train_loss:.4f} | Val MSE: {val_mse:.4f} | Val NDCG@5: {val_ndcg:.4f}")

    os.makedirs("runs", exist_ok=True)
    with open("runs/history.json", "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    print("История обучения сохранена в runs/history.json")

    print("Оценка на тестовой выборке...")
    model.eval()
    preds, trues = [], []
    start_time = time.perf_counter()

    with torch.no_grad():
        for batch in test_loader:
            input_ids = batch["input_ids"].to(DEVICE)
            attention_mask = batch["attention_mask"].to(DEVICE)
            labels = batch["label"].to(DEVICE)
            outputs = model(input_ids, attention_mask)
            preds.extend(outputs.cpu().tolist())
            trues.extend(labels.cpu().tolist())

    inference_time_ms = (time.perf_counter() - start_time) * 1000
    mse = mean_squared_error(trues, preds)
    ndcg = ndcg_at_k(trues, preds, k=5)
    mrr_val = mrr(trues, preds)

    print("=" * 50)
    print("ИТОГОВЫЕ МЕТРИКИ (BERT + LoRA)")
    print(f"MSE:            {mse:.4f}")
    print(f"NDCG@5:         {ndcg:.4f}")
    print(f"MRR:            {mrr_val:.4f}")
    print(f"Inference time: {inference_time_ms:.2f} ms")
    print("=" * 50)

    save_path = "models/lora_resume_matcher"
    backup_path = "models/lora_resume_matcher_backup"
    if os.path.exists(save_path) and not os.path.exists(backup_path):
        shutil.copytree(save_path, backup_path)
        print(f"Бэкап старой модели: {backup_path}")

    os.makedirs(save_path, exist_ok=True)
    model.bert.save_pretrained(save_path)
    tokenizer.save_pretrained(save_path)
    torch.save(model.head.state_dict(), os.path.join(save_path, "head.pt"))
    print(f"Модель сохранена в {save_path}")


if __name__ == "__main__":
    train()