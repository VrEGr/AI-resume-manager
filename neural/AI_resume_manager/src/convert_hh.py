import pandas as pd, json, glob, os

pairs = []
for path in glob.glob("data/hh_raw/*.csv"):
    df = pd.read_csv(path, error_bad_lines=False)
    resume_col = None
    vac_col = None
    for c in df.columns:
        lc = c.lower()
        if resume_col is None and ("resume" in lc or "cv" in lc or "резюме" in lc):
            resume_col = c
        if vac_col is None and ("vacancy" in lc or "job" in lc or "description" in lc or "вакансия" in lc):
            vac_col = c
    if not (resume_col and vac_col):
        print("Пропускаю (нет пар колонок):", path); continue

    for _, row in df.iterrows():
        r = str(row[resume_col]).strip()
        v = str(row[vac_col]).strip()
        if len(r) > 50 and len(v) > 50:
            pairs.append({
                "resume_text": r[:1500],
                "vacancy_text": v[:1500],
                "true_score": 0.8,
                "source": "hh.ru"
            })

os.makedirs("data/processed/full", exist_ok=True)
with open("data/processed/full/hh_real.jsonl", "w", encoding="utf-8") as f:
    for p in pairs[:200]:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")

print("Готово пар:", min(len(pairs), 200))