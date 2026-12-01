import pandas as pd
import json

df = pd.read_csv('data/hh_raw/IT_vacancies_full.csv', nrows=800)

pairs = []
for idx, row in df.iterrows():
    vacancy = f"{row['Name']}\n{row['Description']}"

    resume = f"Опытный специалист с навыками: {', '.join(row['Keys']) if pd.notna(row['Keys']) else 'профессиональные навыки'}. "
    resume += f"Опыт работы: {row['Experience'] if pd.notna(row['Experience']) else 'несколько лет'}. "
    resume += f"Готов к работе в режиме: {row['Schedule'] if pd.notna(row['Schedule']) else 'полный день'}."

    pairs.append({
        "resume_text": resume,
        "vacancy_text": vacancy[:1500],
        "true_score": 0.7,
        "source": "hh.ru_stub"
    })

with open('data/processed/full/hh_real.jsonl', 'w', encoding='utf-8') as f:
    for p in pairs:
        f.write(json.dumps(p, ensure_ascii=False) + '\n')

print(f"Создано пар: {len(pairs)}")