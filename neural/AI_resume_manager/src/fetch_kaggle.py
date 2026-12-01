import os
import kagglehub

DATASET_NAME = "darysha/hse-hackathon"
path = kagglehub.dataset_download(DATASET_NAME)

for root, dirs, files in os.walk(path):
    for file in files:
        filepath = os.path.join(root, file)
        size_mb = os.path.getsize(filepath) / (1024 * 1024)
        print(f"{file} ({size_mb:.2f} MB)")

import pandas as pd
df = pd.read_csv(os.path.join(path, "train.csv"), sep="|", nrows=3)
print(f"Колонки: {list(df.columns)}")
print(f"Размер: {df.shape}")
print(df.head())