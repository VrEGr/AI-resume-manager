import time
from pathlib import Path

import torch
import torch.nn as nn
from transformers import AutoTokenizer, AutoModel
from peft import PeftModel

MODEL_DIR = Path(__file__).resolve().parents[2] / "neural" / "AI_resume_manager" / "src" / "models" / "lora_resume_matcher"
BASE_MODEL = "DeepPavlov/rubert-base-cased"
MAX_LENGTH = 256
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class ResumeMatcher:
    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
        base = AutoModel.from_pretrained(BASE_MODEL)
        self.bert = PeftModel.from_pretrained(base, MODEL_DIR)
        self.bert.to(DEVICE).eval()

        hidden = base.config.hidden_size
        self.head = nn.Sequential(
            nn.Linear(hidden, 128), nn.ReLU(), nn.Dropout(0.1),
            nn.Linear(128, 1), nn.Sigmoid()
        )
        self.head.load_state_dict(torch.load(MODEL_DIR / "head.pt", map_location=DEVICE))
        self.head.to(DEVICE).eval()

    @torch.no_grad()
    def predict(self, resume_text: str, vacancy_text: str):
        enc = self.tokenizer(
            f"{resume_text} [SEP] {vacancy_text}",
            truncation=True, max_length=MAX_LENGTH,
            padding="max_length", return_tensors="pt"
        ).to(DEVICE)
        t0 = time.perf_counter()
        out = self.bert(**enc)
        score = self.head(out.last_hidden_state[:, 0, :]).squeeze(-1).item()
        ms = (time.perf_counter() - t0) * 1000
        return score, ms