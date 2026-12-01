import json
import torch
from torch.utils.data import Dataset
from transformers import AutoTokenizer

MAX_LENGTH = 256


class ResumeVacancyDataset(Dataset):
    def __init__(self, filepath, tokenizer, max_length=MAX_LENGTH):
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.data = []
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                item = json.loads(line)
                self.data.append(item)

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        resume = item['resume_text']
        vacancy = item['vacancy_text']
        score = float(item['true_score'])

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