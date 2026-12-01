import json
import torch
import torch.nn as nn
import numpy as np
from transformers import AutoTokenizer, AutoModel
from torch.utils.data import Dataset, DataLoader
from peft import PeftModel

MAX_LENGTH = 256
MODEL_PATH = "models/lora_resume_matcher"


class ResumeVacancyDataset(Dataset):
    def __init__(self, filepath, tokenizer, max_length=MAX_LENGTH):
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.data = []
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    self.data.append(json.loads(line))

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        resume = item['resume_text']
        vacancy = item['vacancy_text']
        score = float(item.get('true_score', 0.5))

        encoded = self.tokenizer(
            resume, vacancy,
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )

        return {
            'input_ids': encoded['input_ids'].squeeze(),
            'attention_mask': encoded['attention_mask'].squeeze(),
            'label': torch.tensor(score, dtype=torch.float32)
        }


class ResumeMatcherModel(nn.Module):
    def __init__(self, base_model_name="DeepPavlov/rubert-base-cased"):
        super().__init__()
        self.bert = AutoModel.from_pretrained(base_model_name)
        self.head = nn.Sequential(
            nn.Linear(768, 128),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )

    def forward(self, input_ids, attention_mask):
        outputs = self.bert(input_ids=input_ids, attention_mask=attention_mask)
        cls = outputs.last_hidden_state[:, 0, :]
        return self.head(cls).squeeze(-1)


def ndcg_at_k(y_true, y_pred, k=5):
    order = np.argsort(-y_pred)
    ranked_true = np.array(y_true)[order][:k]
    dcg = np.sum(ranked_true / np.log2(np.arange(2, len(ranked_true) + 2)))
    ideal = np.sort(y_true)[::-1][:k]
    idcg = np.sum(ideal / np.log2(np.arange(2, len(ideal) + 2)))
    return dcg / idcg if idcg > 0 else 0.0


def mrr(y_true, y_pred):
    order = np.argsort(-y_pred)
    ranked_true = np.array(y_true)[order]
    for i, v in enumerate(ranked_true):
        if v > 0.5:
            return 1.0 / (i + 1)
    return 0.0


def main():
    print("Загрузка модели...")
    from peft import PeftModel
    base_bert = AutoModel.from_pretrained("DeepPavlov/rubert-base-cased")
    bert_with_lora = PeftModel.from_pretrained(base_bert, MODEL_PATH)
    model = ResumeMatcherModel()
    model.bert = bert_with_lora

    head_state = torch.load(f"{MODEL_PATH}/head.pt", map_location='cpu')
    model.head.load_state_dict(head_state, strict=False)
    model.eval()

    print("Загрузка тестовых данных...")
    test_dataset = ResumeVacancyDataset("data/processed/full/test.jsonl", tokenizer, MAX_LENGTH)
    test_loader = DataLoader(test_dataset, batch_size=32, shuffle=False)

    all_preds, all_trues = [], []

    print("Прогон...")
    with torch.no_grad():
        for batch in test_loader:
            outputs = model(batch['input_ids'], batch['attention_mask'])
            all_preds.extend(outputs.numpy())
            all_trues.extend(batch['label'].numpy())

    all_preds = np.array(all_preds)
    all_trues = np.array(all_trues)

    mse = float(np.mean((all_preds - all_trues) ** 2))
    ndcg = float(ndcg_at_k(all_trues, all_preds, k=5))
    mrr_score = float(mrr(all_trues, all_preds))

    print(f"\n=== Результаты на тестовой выборке ({len(all_trues)} пар) ===")
    print(f"MSE:     {mse:.4f}")
    print(f"NDCG@5:  {ndcg:.4f}")
    print(f"MRR:     {mrr_score:.4f}")


if __name__ == "__main__":
    main()