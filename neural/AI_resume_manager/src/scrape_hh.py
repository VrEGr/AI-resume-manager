import requests
import json
import time
import re
import random

HEADERS = {
    "User-Agent": "ResumeMatcher/1.0 (https://github.com/yourname; youremail@example.com)"
}

def clean_html(text):
    """Удаляет HTML-теги из описания вакансии"""
    if not text:
        return ""
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = re.sub(r'</p>', '\n', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'&nbsp;', ' ', text)
    text = re.sub(r'&[a-z]+;', '', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def get_vacancies(query, per_page=10):
    """Ищет вакансии через официальный API HH.ru"""
    url = "https://api.hh.ru/vacancies"
    params = {
        "text": query,
        "per_page": per_page,
        "search_field": "name,description"
    }
    try:
        resp = requests.get(url, headers=HEADERS, params=params, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            results = []
            for v in data.get("items", []):
                title = v.get("name", "")
                desc = clean_html(v.get("description", ""))
                if title and desc and len(desc) > 100:
                    results.append({
                        "id": v.get("id"),
                        "title": title,
                        "description": desc[:1500]
                    })
            return results
        else:
            print(f"HTTP {resp.status_code} для '{query}'")
            return []
    except Exception as e:
        print(f"Ошибка для '{query}': {e}")
        return []

queries = [
    "python разработчик", "веб-разработчик", "frontend",
    "backend", "data analyst", "маркетолог",
    "менеджер проектов", "бухгалтер", "дизайнер", "QA инженер"
]

all_vacancies = []
seen_ids = set()

for q in queries:
    print(f"Ищем: {q}...")
    vacancies = get_vacancies(q, per_page=10)
    for v in vacancies:
        if v["id"] not in seen_ids:
            seen_ids.add(v["id"])
            all_vacancies.append(v)
            print(f"  ✓ {v['title'][:60]}")
    time.sleep(random.uniform(1.5, 3))

with open("data/hh_vacancies.json", "w", encoding="utf-8") as f:
    json.dump(all_vacancies, f, ensure_ascii=False, indent=2)

print("Файл сохранён: data/hh_vacancies.json")