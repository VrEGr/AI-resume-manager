import pandas as pd, glob

for path in glob.glob("data/hh_raw/*.csv"):
    print("="*60)
    print("Файл:", path)
    df = pd.read_csv(path, nrows=5)
    print("Колонки:", list(df.columns))
    print(df.head(2).to_string())