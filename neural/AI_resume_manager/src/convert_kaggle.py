import os
import json
import kagglehub
import pandas as pd

DATASET_NAME = "darysha/hse-hackathon"
OUTPUT_FILE = "data/processed/kaggle_pairs.jsonl"


def convert_kaggle():
    print(f"Загружаю датасет {DATASET_NAME}...")
    path = kagglehub.dataset_download(DATASET_NAME)

    csv_file = os.path.join(path, "train.csv")
    print(f"Читаю {csv_file}...")

    df = pd.read_csv(csv_file, sep="|")
    print(f"Всего строк: {len(df)}")

    resume_cols = ["skills_cv", "experience", "positionName", "hardSkills_cv", "softSkills_cv"]
    vacancy_cols = ["responsibilities", "requirements", "vacancyName", "skills_vacancy", "qualifications"]

    pairs = []
    for _, row in df.iterrows():
        resume_parts = []
        for col in resume_cols:
            if col in row and pd.notna(row[col]):
                resume_parts.append(str(row[col]))
        resume_text = " ".join(resume_parts)

        vacancy_parts = []
        for col in vacancy_cols:
            if col in row and pd.notna(row[col]):
                vacancy_parts.append(str(row[col]))
        vacancy_text = " ".join(vacancy_parts)

        cv_status = row.get("cv_status", "")
        score = 1.0 if cv_status == "Приглашение" else 0.0

        if resume_text and vacancy_text:
            pairs.append({
                "resume_text": resume_text,
                "vacancy_text": vacancy_text,
                "true_score": score
            })

    print(f"Извлечено пар: {len(pairs)}")

    os.makedirs("data/processed", exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for pair in pairs:
            f.write(json.dumps(pair, ensure_ascii=False) + "\n")

    print(f"Сохранено в {OUTPUT_FILE}")


if __name__ == "__main__":
    convert_kaggle()