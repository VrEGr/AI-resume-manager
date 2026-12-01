import os
import json
import random

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
KAGGLE_FILE = PROJECT_ROOT / "data" / "processed" / "kaggle_pairs.jsonl"
SYNTHETIC_FILE = PROJECT_ROOT / "data" / "processed" / "train.jsonl"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "mixed"



def load_jsonl(filepath):
    pairs = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            pairs.append(json.loads(line))
    return pairs

def save_jsonl(pairs, filepath):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        for pair in pairs:
            f.write(json.dumps(pair, ensure_ascii=False) + "\n")


def mix_datasets():
    print("Загружаю Kaggle пары...")
    kaggle_pairs = load_jsonl(KAGGLE_FILE)
    print(f"Всего Kaggle: {len(kaggle_pairs)}")

    print("Загружаю синтетические пары...")
    synth_pairs = load_jsonl(SYNTHETIC_FILE)
    print(f"Всего синтетика: {len(synth_pairs)}")

    # Берём 2500 случайных из Kaggle
    kaggle_sample = random.sample(kaggle_pairs, min(2500, len(kaggle_pairs)))
    print(f"Выбрано из Kaggle: {len(kaggle_sample)}")

    # Миксуем
    mixed = kaggle_sample + synth_pairs
    random.shuffle(mixed)
    print(f"Всего в миксе: {len(mixed)}")

    # Разделяем 80/10/10
    n = len(mixed)
    train_end = int(n * 0.8)
    val_end = int(n * 0.9)

    train_data = mixed[:train_end]
    val_data = mixed[train_end:val_end]
    test_data = mixed[val_end:]

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    save_jsonl(train_data, os.path.join(OUTPUT_DIR, "train.jsonl"))
    save_jsonl(val_data, os.path.join(OUTPUT_DIR, "val.jsonl"))
    save_jsonl(test_data, os.path.join(OUTPUT_DIR, "test.jsonl"))

    print(f"\nСохранено:")
    print(f"  Train: {len(train_data)}")
    print(f"  Val:   {len(val_data)}")
    print(f"  Test:  {len(test_data)}")


if __name__ == "__main__":
    mix_datasets()