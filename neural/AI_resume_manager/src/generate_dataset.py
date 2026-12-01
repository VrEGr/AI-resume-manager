import os
import json
import random

ROLES = {
    "python_backend": {
        "resume_templates": [
            "Python разработчик с опытом {exp} года. Стек: FastAPI, PostgreSQL, Docker, Redis. Опыт разработки микросервисов и CI/CD.",
            "Backend разработчик (Python). Работал с Django, FastAPI, SQLAlchemy. Оптимизировал запросы к PostgreSQL, настраивал Docker контейнеры.",
        ],
        "vacancy_templates": [
            "Ищем Middle Python Backend разработчика. Стек: FastAPI, PostgreSQL, Docker. Задачи: разработка микросервисов, интеграции.",
            "Вакансия Python разработчика в команду бэкенда. Требуется опыт с FastAPI, SQL, понимание асинхронного программирования.",
        ]
    },
    "frontend": {
        "resume_templates": [
            "Frontend разработчик. Стек: React, TypeScript, Redux, Next.js. Верстка, адаптивный дизайн, работа с REST API.",
            "JavaScript/TypeScript разработчик. Опыт создания SPA на React, работа с состоянием (Redux/Zustand), оптимизация производительности.",
        ],
        "vacancy_templates": [
            "Middle Frontend разработчик. React, TypeScript. Разработка UI компонентов, оптимизация производительности, code review.",
            "Ищем Frontend инженера в команду продукта. Стек: React, Next.js, TypeScript. Опыт работы с REST и GraphQL.",
        ]
    },
    "data_science": {
        "resume_templates": [
            "Data Scientist. Опыт работы с PyTorch, Transformers, NLP. Разрабатывал модели классификации текстов и извлечения сущностей.",
            "ML инженер. Стек: Python, Scikit-learn, PyTorch, HuggingFace. Опыт деплоя моделей через FastAPI и Docker.",
        ],
        "vacancy_templates": [
            "Вакансия NLP инженера. Необходимо знание PyTorch, HuggingFace, опыт работы с трансформерами и русскоязычными корпусами.",
            "Ищем Data Scientist в команду ML. Задачи: обучение и дообучение языковых моделей, работа с текстовыми данными.",
        ]
    },
    "devops": {
        "resume_templates": [
            "DevOps инженер. Kubernetes, Terraform, AWS, мониторинг Prometheus+Grafana. Опыт построения CI/CD пайплайнов.",
            "Системный инженер. Администрирование Linux, написание Ansible плейбуков, работа с Docker и Kubernetes.",
        ],
        "vacancy_templates": [
            "Ищем DevOps/SRE инженера. Kubernetes, AWS, Terraform. Настройка мониторинга, автоматизация деплоя и инфраструктуры.",
            "Вакансия DevOps разработчика. Требуется опыт с CI/CD (GitLab CI), контейнеризацией и оркестрацией.",
        ]
    }
}


def add_noise(text, noise_level=0.1):
    """Добавляет 10% опечаток (симуляция проблем из ТЗ)"""
    if random.random() > noise_level:
        return text
    chars = list(text)
    num_typos = max(1, int(len(chars) * 0.05))
    for _ in range(num_typos):
        idx = random.randint(0, len(chars) - 1)
        if chars[idx].isalpha():
            chars[idx] = random.choice("аоиеёэыуюя")  # простая симуляция опечатки
    return "".join(chars)


def generate_dataset(num_samples=1000):
    data = []
    roles = list(ROLES.keys())

    for _ in range(num_samples):
        role = random.choice(roles)
        resume_tpl = random.choice(ROLES[role]["resume_templates"])
        vacancy_tpl = random.choice(ROLES[role]["vacancy_templates"])

        if random.random() < 0.8:
            score = round(random.uniform(0.75, 0.98), 2)
            vacancy_text = vacancy_tpl
        else:
            other_role = random.choice([r for r in roles if r != role])
            vacancy_text = random.choice(ROLES[other_role]["vacancy_templates"])
            score = round(random.uniform(0.15, 0.45), 2)

        resume_text = add_noise(resume_tpl.format(exp=random.randint(1, 5)))
        vacancy_text = add_noise(vacancy_text)

        data.append({
            "resume_text": resume_text,
            "vacancy_text": vacancy_text,
            "true_score": score
        })

    random.shuffle(data)
    return data


def save_splits(data, train_ratio=0.8, val_ratio=0.1):
    os.makedirs("data/processed", exist_ok=True)

    n = len(data)
    train_end = int(n * train_ratio)
    val_end = int(n * (train_ratio + val_ratio))

    train_data = data[:train_end]
    val_data = data[train_end:val_end]
    test_data = data[val_end:]

    with open("data/processed/train.jsonl", "w", encoding="utf-8") as f:
        for item in train_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    with open("data/processed/val.jsonl", "w", encoding="utf-8") as f:
        for item in val_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    with open("data/processed/test.jsonl", "w", encoding="utf-8") as f:
        for item in test_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"Сгенерировано и сохранено: {len(train_data)} train, {len(val_data)} val, {len(test_data)} test")


if __name__ == "__main__":
    print("Генерация датасета (1000 пар с шумом и hard negatives)...")
    dataset = generate_dataset(1000)
    save_splits(dataset)
    print("Готово! Файлы в data/processed/")