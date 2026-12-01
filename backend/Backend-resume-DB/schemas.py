from pydantic import BaseModel
from typing import List

class UserRegister(BaseModel):
    name: str
    email: str
    password: str
    role: str

class UserLogin(BaseModel):
    email: str
    password: str

class ResumeCreate(BaseModel):
    user_id: int
    title: str
    raw_text: str

class VacancyCreate(BaseModel):
    user_id: int
    title: str
    description: str

class MatchRequest(BaseModel):
    resume_id: int
    vacancy_id: int

class BulkMatchRequest(BaseModel):
    vacancy_id: int

class ReportCreate(BaseModel):
    user_id: int
    requirements: str
    analysis: str
    files: List[str]