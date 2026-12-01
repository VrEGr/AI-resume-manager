import os
from openai import OpenAI

AIAI_API_KEY = "sk-aiai-WtCyXpWL1M9sKO-sBxQ8JSqNP5171oUGjsnPyGmWlTg"
AIAI_BASE_URL = "https://api.aiai.by/v1"
AIAI_MODEL = "gpt-4o-mini"

client = OpenAI(api_key=AIAI_API_KEY, base_url=AIAI_BASE_URL)


def chat_with_llm(messages: list, temperature: float = 0.7) -> str:
    """Общий чат с LLM"""
    try:
        response = client.chat.completions.create(
            model=AIAI_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=2000
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"LLM Error: {e}")
        return f"Ошибка: {str(e)}"


def generate_resume(user_description: str) -> str:
    """Генерация резюме из описания пользователя"""
    prompt = f"""Ты - профессиональный HR-специалист и карьерный консультант. 
На основе описания пользователя составь структурированное резюме на русском языке.

Описание пользователя:
{user_description}

Составь резюме в следующем формате (БЕЗ звёздочек и markdown-разметки, просто текст с отступами):
- ФИО (если указано)
- Целевая должность
- Контактная информация (если указана)
- О себе (краткое описание)
- Опыт работы (с датами, если указаны)
- Образование
- Навыки (технические и soft skills)
- Достижения
- Дополнительная информация

Если какой-то информации нет в описании - оставь поле пустым или напиши "Не указано".
Сделай резюме профессиональным, структурированным и привлекательным для работодателей."""

    messages = [
        {"role": "system", "content": "Ты профессиональный HR-специалист, который составляет резюме."},
        {"role": "user", "content": prompt}
    ]

    return chat_with_llm(messages, temperature=0.6)


def generate_vacancy_description(job_title: str, requirements: str) -> str:
    """Генерация описания вакансии"""
    prompt = f"""Ты - HR-менеджер. Составь привлекательное описание вакансии.

Название должности: {job_title}
Требования: {requirements}

Составь описание в формате:
- Описание компании (кратко)
- Обязанности
- Требования
- Условия работы
- Что мы предлагаем

Сделай текст привлекательным для соискателей."""

    messages = [
        {"role": "system", "content": "Ты HR-менеджер, составляющий описания вакансий."},
        {"role": "user", "content": prompt}
    ]

    return chat_with_llm(messages, temperature=0.7)