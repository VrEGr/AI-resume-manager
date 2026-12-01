import os
import json
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime
from llm_service import chat_with_llm, generate_resume, generate_vacancy_description
from fastapi.responses import FileResponse
from docx import Document as DocxDocument
from io import BytesIO
import PyPDF2

from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from passlib.context import CryptContext
from typing import List

from database import engine, Base, get_db
from schemas import (
    UserRegister, UserLogin,
    ResumeCreate, VacancyCreate,
    MatchRequest, BulkMatchRequest
)
from ml_service import ResumeMatcher
import models


def extract_text_from_file(filename, content):
    ext = filename.lower().split('.')[-1]
    if ext == 'docx':
        doc = DocxDocument(BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs)
    if ext == 'pdf':
        reader = PyPDF2.PdfReader(BytesIO(content))
        return "\n".join((page.extract_text() or '') for page in reader.pages)
    return content.decode('utf-8', errors='ignore')


def detect_resume_signals(filename, text):
    name = filename.lower()
    body = text.lower()
    markers = []

    if any(k in name for k in ("resume", "cv", "резюме")):
        markers.append("имя файла = resume/cv")
    if "@" in body:
        markers.append("email")
    if ("+" in body and any(c.isdigit() for c in body)) or "тел" in body:
        markers.append("телефон")
    if any(k in body for k in ("опыт работы", "experience", "стаж", "место работы", "должност", "компани")):
        markers.append("раздел: опыт работы")
    if any(k in body for k in ("образован", "вуз", "университет", "колледж", "академи", "бакалавр", "специальност")):
        markers.append("раздел: образование")
    if any(k in body for k in ("навык", "компетенц", "умения", "квалификац", "сертификат", "лиценз", "разряд", "категори", "skill")):
        markers.append("раздел: навыки/квалификация")
    if any(k in body for k in ("целевая должност", "желаем", "ищу", "рассматриваю", "цель")):
        markers.append("раздел: целевая должность")

    anti = any(k in body for k in (
        "цель работы", "ход работы", "список литературы", "теоретическая часть",
        "введение", "лабораторная", "курсовая", "реферат", "конспект лекций",
        "япис", "дипломная работа", "отчёт по практике"
    ))

    is_resume = (len(markers) >= 2) and not anti
    return is_resume, markers


pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
FRONT_DIR = Path(__file__).resolve().parents[2] / "front"
matcher = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global matcher
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Загрузка модели...")
    matcher = ResumeMatcher()
    print("Модель готова")
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
async def main_page():
    return (FRONT_DIR / "web.html").read_text(encoding="utf-8")

@app.get("/login", response_class=HTMLResponse)
async def login_page():
    return (FRONT_DIR / "login.html").read_text(encoding="utf-8")

@app.get("/register", response_class=HTMLResponse)
async def register_page():
    return (FRONT_DIR / "register.html").read_text(encoding="utf-8")


@app.post("/api/register")
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.User).where(models.User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")
    hashed = pwd_context.hash(data.password)
    user = models.User(name=data.name, email=data.email, password_hash=hashed, role=data.role)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {"user_id": user.id, "name": user.name, "role": user.role}


@app.post("/api/login")
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.User).where(models.User.email == data.email))
    user = result.scalar_one_or_none()
    if not user or not pwd_context.verify(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    return {"user_id": user.id, "name": user.name, "role": user.role}


@app.get("/api/resumes")
async def list_resumes(user_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Resume).where(models.Resume.user_id == user_id))
    resumes = result.scalars().all()
    return [{"id": r.id, "title": r.title, "user_id": r.user_id} for r in resumes]


@app.post("/api/resumes")
async def create_resume(data: ResumeCreate, db: AsyncSession = Depends(get_db)):
    resume = models.Resume(user_id=data.user_id, title=data.title, raw_text=data.raw_text)
    db.add(resume)
    await db.commit()
    await db.refresh(resume)
    return {"resume_id": resume.id}


@app.get("/api/vacancies")
async def list_vacancies(user_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Vacancy).where(models.Vacancy.user_id == user_id))
    vacancies = result.scalars().all()
    return [{"id": v.id, "title": v.title, "user_id": v.user_id} for v in vacancies]


@app.post("/api/vacancies")
async def create_vacancy(data: VacancyCreate, db: AsyncSession = Depends(get_db)):
    vacancy = models.Vacancy(user_id=data.user_id, title=data.title, description=data.description)
    db.add(vacancy)
    await db.commit()
    await db.refresh(vacancy)
    return {"vacancy_id": vacancy.id}


@app.post("/api/match")
async def match(data: MatchRequest, db: AsyncSession = Depends(get_db)):
    if matcher is None:
        raise HTTPException(status_code=503, detail="Модель не загружена")
    resume = await db.get(models.Resume, data.resume_id)
    vacancy = await db.get(models.Vacancy, data.vacancy_id)
    if not resume or not vacancy:
        raise HTTPException(status_code=404, detail="Резюме или вакансия не найдены")
    score, ms = await run_in_threadpool(matcher.predict, resume.raw_text, vacancy.description)
    db.add(models.Match(resume_id=resume.id, vacancy_id=vacancy.id, score=score,
                        model_name="rubert-lora-r8", inference_ms=int(ms)))
    await db.commit()
    return {"score": round(score, 4), "inference_ms": round(ms, 1)}


@app.post("/api/bulk_match")
async def bulk_match(data: BulkMatchRequest, db: AsyncSession = Depends(get_db)):
    if matcher is None:
        raise HTTPException(status_code=503, detail="Модель не загружена")
    vacancy = await db.get(models.Vacancy, data.vacancy_id)
    if not vacancy:
        raise HTTPException(status_code=404, detail="Вакансия не найдена")
    result = await db.execute(select(models.Resume))
    resumes = result.scalars().all()
    out = []
    for r in resumes:
        score, ms = await run_in_threadpool(matcher.predict, r.raw_text, vacancy.description)
        out.append({"resume_id": r.id, "title": r.title, "score": round(score, 4), "inference_ms": round(ms, 1)})
        db.add(models.Match(resume_id=r.id, vacancy_id=vacancy.id, score=score,
                            model_name="rubert-lora-r8", inference_ms=int(ms)))
    await db.commit()
    out.sort(key=lambda x: x["score"], reverse=True)
    return {"vacancy_id": vacancy.id, "results": out}


@app.post("/api/chat")
async def chat(request: Request):
    data = await request.json()
    messages = data.get("messages", [])
    if not messages:
        raise HTTPException(400, "Нет сообщений")
    response = chat_with_llm(messages)
    return {"response": response}


@app.post("/api/generate_resume")
async def gen_resume_endpoint(request: Request):
    data = await request.json()
    description = data.get("description", "")
    if not description:
        raise HTTPException(400, "Нет описания")
    prompt = f"""Создай профессиональное резюме на основе описания:
{description}

ПРАВИЛА:
1. Убери клише: "молодой и амбициозный", "стремлюсь к росту", "обладаю хорошими знаниями"
2. Пиши конкретно: "Опыт работы с React 2 года, разработал 10+ компонентов"
3. Достижения: "Участие в разработке X проектов", "Внедрение Y технологии"
4. Навыки: перечисли конкретно те, что типичны для профессии из описания (для врача — методики/диагностика; для учителя — предметы/методики; для программиста — языки/фреймворки). НЕ подставляй то, чего нет в описании.
5. Формат: обратный хронологический порядок
6. Без воды, только факты
7. Если чего-то нет — напиши "Не указано", не выдумывай

СТРУКТУРА:
- ФИО
- Целевая должность
- Контакты (если есть)
- Краткое описание (2-3 предложения, без клише)
- Опыт работы (компания/учреждение, должность, период, 3-5 задач/достижений)
- Образование
- Навыки / квалификация
- Достижения (если есть)
- Дополнительная информация (если есть)

Определи профессию из описания и адаптируй терминологию под неё. Отвечай на русском, без markdown."""
    messages = [{"role": "user", "content": prompt}]
    resume_text = chat_with_llm(messages, temperature=0.7)
    return {"resume_text": resume_text}


@app.post("/api/generate_vacancy")
async def gen_vacancy(request: Request):
    data = await request.json()
    title = data.get("title", "")
    requirements = data.get("requirements", "")
    if not title:
        raise HTTPException(400, "Нет названия вакансии")
    vacancy_text = generate_vacancy_description(title, requirements)
    return {"vacancy_text": vacancy_text}


@app.post("/api/employer/analyze")
async def employer_analyze(
        files: List[UploadFile] = File(...),
        requirements: str = Form(...)
):
    evidence_lines = []
    for f in files:
        content = await f.read()
        text = extract_text_from_file(f.filename, content)
        text_clean = text.strip()
        if len(text_clean) < 50:
            evidence_lines.append({"file": f.filename, "is_resume": False,
                                   "markers": ["текст не извлечён / пустой"],
                                   "score": 0, "preview": ""})
            continue
        is_resume, markers = detect_resume_signals(f.filename, text_clean)
        score = 0
        if is_resume and matcher is not None:
            s, _ = await run_in_threadpool(matcher.predict, text_clean, requirements)
            score = round(s * 100)
        evidence_lines.append({"file": f.filename, "is_resume": is_resume,
                               "markers": markers, "score": score, "preview": text_clean[:700]})

    facts = "\n\n".join(
        f"Файл: {e['file']}\n"
        f"Класс (уже определён): {'Резюме' if e['is_resume'] else 'Не резюме'}\n"
        f"Найденные маркеры: {', '.join(e['markers']) if e['markers'] else 'нет'}\n"
        f"Оценка релевантности (уже посчитана моделью): {e['score']}%\n"
        f"Фрагмент текста резюме:\n{e['preview'] if e['preview'] else '(пусто)'}"
        for e in evidence_lines
    )

    prompt = f"""Ты строгий HR-аналитик с 10-летним опытом. Работодатель ищет кандидата с требованиями:
{requirements}

Ниже — файлы с УЖЕ ПОСЧИТАННЫМИ классом и процентом (их НЕ менять, НЕ выдумывать новые числа). Твоя задача — по фрагменту текста и требованиям сделать gap-разбор: где кандидат проваливается.

{facts}

Для каждого файла выдай ровно такой блок (без markdown, без звёздочек):

[filename]: [Резюме/Не резюме]
Соответствие: [X]%
Закрытые требования: [перечисли что реально есть в тексте и совпадает с требованиями; если ничего — напиши "нет"]
Пробелы: [конкретно чего не хватает по сравнению с требованиями: навыки, опыт, образование; если резюме не найдено — напиши почему]
Вывод: [брать/не брать/уточнить]

Правила:
- Пробелы пиши конкретно, не "недостаточно информации", а "нет упоминания React, требуется 2+ года"
- Если класс "Не резюме" — в Пробелы объясни что это за документ (лаба/курсовая/пусто)
- Не добавляй файлов которых нет в фактах
- Пиши по-русски"""

    try:
        messages = [{"role": "user", "content": prompt}]
        analysis = chat_with_llm(messages, temperature=0.0)
        analysis = analysis.replace('**', '').replace('__', '')
        return {"analysis": analysis}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/employer/save_report")
async def save_report(request: Request):
    data = await request.json()
    user_id = data.get('user_id')
    requirements = data.get('requirements', '')
    analysis = data.get('analysis', '')
    files_list = data.get('files', [])
    if not user_id:
        raise HTTPException(400, "Нет user_id")
    report = {"user_id": user_id, "requirements": requirements, "analysis": analysis,
              "files": files_list, "created_at": datetime.now().isoformat()}
    os.makedirs("reports", exist_ok=True)
    report_id = int(datetime.now().timestamp())
    path = f"reports/report_{report_id}.json"
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return {"report_id": report_id, "path": path}


@app.get("/api/resumes/{resume_id}/export/{fmt}")
async def export_resume(resume_id: int, fmt: str, db: AsyncSession = Depends(get_db)):
    resume = await db.get(models.Resume, resume_id)
    if not resume:
        raise HTTPException(404, "Резюме не найдено")
    os.makedirs("exports", exist_ok=True)
    if fmt == "docx":
        doc = DocxDocument()
        doc.add_heading(resume.title, level=0)
        for line in resume.raw_text.split('\n'):
            line = line.replace('**', '')
            if line.strip().endswith(':'):
                doc.add_heading(line, level=2)
            elif line.strip().startswith('-'):
                doc.add_paragraph(line.strip()[1:].strip(), style='List Bullet')
            elif line.strip():
                doc.add_paragraph(line)
        path = f"exports/resume_{resume_id}.docx"
        doc.save(path)
    elif fmt == "pdf":
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        path = f"exports/resume_{resume_id}.pdf"
        c = canvas.Canvas(path, pagesize=A4)
        width, height = A4
        try:
            arial_path = r"C:\Windows\Fonts\arial.ttf"
            arial_bold_path = r"C:\Windows\Fonts\arialbd.ttf"
            if os.path.exists(arial_path):
                pdfmetrics.registerFont(TTFont('Arial', arial_path))
                if os.path.exists(arial_bold_path):
                    pdfmetrics.registerFont(TTFont('Arial-Bold', arial_bold_path))
                else:
                    pdfmetrics.registerFont(TTFont('Arial-Bold', arial_path))
                title_font, body_font = 'Arial-Bold', 'Arial'
            else:
                title_font, body_font = 'Helvetica-Bold', 'Helvetica'
        except Exception:
            title_font, body_font = 'Helvetica-Bold', 'Helvetica'
        y = height - 50
        c.setFont(title_font, 18)
        c.drawString(50, y, resume.title)
        y -= 30
        c.setFont(body_font, 11)
        for line in resume.raw_text.split('\n'):
            line = line.replace('**', '')
            if y < 50:
                c.showPage(); y = height - 50; c.setFont(body_font, 11)
            if line.strip():
                max_chars = 95
                while len(line) > max_chars:
                    split_idx = line.rfind(' ', 0, max_chars)
                    if split_idx == -1: split_idx = max_chars
                    c.drawString(50, y, line[:split_idx])
                    line = line[split_idx:].lstrip(); y -= 18
                    if y < 50:
                        c.showPage(); y = height - 50; c.setFont(body_font, 11)
                if line:
                    c.drawString(50, y, line); y -= 18
        c.save()
    elif fmt == "xlsx":
        from openpyxl import Workbook
        path = f"exports/resume_{resume_id}.xlsx"
        wb = Workbook(); ws = wb.active
        ws.append(["Поле", "Значение"])
        ws.append(["Название", resume.title])
        ws.append(["Текст", resume.raw_text])
        wb.save(path)
    else:
        raise HTTPException(400, "Неизвестный формат. Используйте: docx, pdf, xlsx")
    return FileResponse(path, filename=path.split("/")[-1])


app.mount("/", StaticFiles(directory=str(FRONT_DIR), html=True), name="static")