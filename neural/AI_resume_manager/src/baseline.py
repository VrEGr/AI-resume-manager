
import time
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import mean_squared_error


"""синтетический датасет"""
def make_synthetic_dataset():
    """
    Генерирует пары (резюме, вакансия, true_score).
    true_score — это "идеальная" оценка совпадения, которую мы
    в реальности получим от GPT-4o mini или ручной разметки.
    """
    resumes = [
        "Python разработчик, опыт 3 года. Стек: FastAPI, PostgreSQL, Docker, REST API. "
        "Опыт разработки микросервисов и CI/CD.",

        "Junior менеджер по продажам B2B. Коммуникабельный, знаю Excel, CRM Bitrix24. "
        "Опыт холодных звонков и ведения переговоров.",

        "Data Scientist. Опыт работы с PyTorch, Transformers, NLP. "
        "Разрабатывал модели классификации текстов на русском языке.",

        "DevOps инженер. Kubernetes, Terraform, AWS, мониторинг Prometheus+Grafana. "
        "Опыт построения CI/CD пайплайнов.",

        "Frontend разработчик. React, TypeScript, Redux, Next.js. "
        "Верстка, адаптивный дизайн, работа с REST API.",
    ]

    vacancies = [
        "Ищем Middle Python Backend разработчика. Стек: FastAPI, PostgreSQL, Docker. "
        "Задачи: разработка микросервисов, интеграции, code review.",

        "Требуется менеджер по продажам в B2B сегмент. Опыт работы с CRM, "
        "холодные продажи, ведение клиентской базы.",

        "Вакансия NLP инженера. Необходимо знание PyTorch, HuggingFace, "
        "опыт работы с трансформерами и русскоязычными корпусами.",

        "Ищем DevOps/SRE инженера. Kubernetes, AWS, Terraform. "
        "Настройка мониторинга и автоматизация деплоя.",

        "Middle Frontend разработчик. React, TypeScript. "
        "Разработка UI компонентов, оптимизация производительности.",
    ]

    true_scores = [0.92, 0.88, 0.95, 0.90, 0.85]

    return list(zip(resumes, vacancies, true_scores))


"""TF-IDF матчинг"""
def tfidf_match(resumes: list[str], vacancy: str, max_features=5000) -> tuple[list[float], float]:
    """
    Считает косинусную близость между вакансией и списком резюме.
    Возвращает (список скоров, время инференса в мс).
    """
    vectorizer = TfidfVectorizer(
        max_features=max_features,
        stop_words='english',
        ngram_range=(1, 2),
    )

    all_texts = resumes + [vacancy]
    vectors = vectorizer.fit_transform(all_texts)

    vacancy_vec = vectors[-1:]
    resume_vecs = vectors[:-1]

    start = time.perf_counter()
    scores = cosine_similarity(resume_vecs, vacancy_vec).flatten().tolist()
    elapsed_ms = (time.perf_counter() - start) * 1000

    return scores, elapsed_ms



"""metrics"""

def ndcg_at_k(y_true: list[float], y_pred: list[float], k: int = 5) -> float:
    """Normalized Discounted Cumulative Gain — ранжирование важнее абсолютного скора."""
    order = np.argsort(-np.array(y_pred))
    ranked_true = np.array(y_true)[order][:k]

    dcg = np.sum(ranked_true / np.log2(np.arange(2, len(ranked_true) + 2)))

    ideal = np.sort(y_true)[::-1][:k]
    idcg = np.sum(ideal / np.log2(np.arange(2, len(ideal) + 2)))

    return dcg / idcg if idcg > 0 else 0.0


def mrr(y_true: list[float], y_pred: list[float]) -> float:
    """Mean Reciprocal Rank — на какой позиции первое релевантное (score > 0.8)."""
    order = np.argsort(-np.array(y_pred))
    for rank, idx in enumerate(order, start=1):
        if y_true[idx] >= 0.8:
            return 1.0 / rank
    return 0.0





def main():
    print("BASELINE: TF-IDF + Cosine Similarity")

    dataset = make_synthetic_dataset()
    resumes = [r for r, _, _ in dataset]
    vacancies = [v for _, v, _ in dataset]
    true_scores = [s for _, _, s in dataset]

    all_pred_scores = []
    total_time_ms = 0.0

    print(f"\nДатасет: {len(resumes)} резюме, {len(vacancies)} вакансий\n")

    for i, vacancy in enumerate(vacancies):
        scores, elapsed = tfidf_match(resumes, vacancy)
        all_pred_scores.extend(scores)  # по парам
        total_time_ms += elapsed

        print(f"Вакансия #{i + 1}: {vacancy[:50]}...")
        print(f"  Скоры по резюме: {[f'{s:.3f}' for s in scores]}")
        print(f"  Время: {elapsed:.2f} ms\n")

    """ финальные метрики """
    paired_pred = []
    for i, vacancy in enumerate(vacancies):
        scores, _ = tfidf_match(resumes, vacancy)
        paired_pred.append(scores[i])

    mse = mean_squared_error(true_scores, paired_pred)
    ndcg = ndcg_at_k(true_scores, paired_pred, k=5)
    mrr_val = mrr(true_scores, paired_pred)

    print("ИТОГОВЫЕ МЕТРИКИ")
    print(f"  MSE:            {mse:.4f}")
    print(f"  NDCG@5:         {ndcg:.4f}")
    print(f"  MRR:            {mrr_val:.4f}")
    print(f"  Inference time: {total_time_ms:.2f} ms (весь датасет)")
    print(f"  VRAM:           0 MB (CPU-only)")



if __name__ == "__main__":
    main()