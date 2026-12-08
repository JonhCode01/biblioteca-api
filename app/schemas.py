"""Esquemas Pydantic: validam a entrada e definem o formato da saída (JSON)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

ANO_MAX = datetime.now().year


# ---------- Usuário / autenticação ----------
class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=150)
    senha: str = Field(min_length=6, max_length=72)


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Autor ----------
class AutorCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    nacionalidade: str | None = Field(default=None, max_length=60)


class AutorUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    nacionalidade: str | None = Field(default=None, max_length=60)


class AutorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    nacionalidade: str | None


# ---------- Livro ----------
class LivroCreate(BaseModel):
    titulo: str = Field(min_length=1, max_length=200)
    isbn: str = Field(pattern=r"^(\d{10}|\d{13})$", description="ISBN-10 ou ISBN-13, só dígitos")
    ano_publicacao: int = Field(ge=1000, le=ANO_MAX)
    genero: str | None = Field(default=None, max_length=60)
    disponivel: bool = True
    autor_id: int = Field(gt=0)


class LivroUpdate(BaseModel):
    titulo: str | None = Field(default=None, min_length=1, max_length=200)
    isbn: str | None = Field(default=None, pattern=r"^(\d{10}|\d{13})$")
    ano_publicacao: int | None = Field(default=None, ge=1000, le=ANO_MAX)
    genero: str | None = Field(default=None, max_length=60)
    disponivel: bool | None = None
    autor_id: int | None = Field(default=None, gt=0)


class LivroOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    titulo: str
    isbn: str
    ano_publicacao: int
    genero: str | None
    disponivel: bool
    autor: AutorOut
