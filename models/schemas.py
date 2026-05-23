from pydantic import BaseModel
from typing import List, Optional

class UserCreate(BaseModel):
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class ProjectCreate(BaseModel):
    title: str
    user_id: str

class StyleLearningRequest(BaseModel):
    project_id: str
    texts: List[str]

class DraftingRequest(BaseModel):
    project_id: str
    title: str
