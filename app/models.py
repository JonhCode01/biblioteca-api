"""Modelos ORM (SQLAlchemy): cada classe corresponde a uma tabela."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _agora():
    return datetime.now(timezone.utc)


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(200))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=_agora)


class Autor(Base):
    __tablename__ = "autores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True)
    nacionalidade: Mapped[str | None] = mapped_column(String(60), nullable=True)

    # 1 autor -> N livros
    livros: Mapped[list["Livro"]] = relationship(back_populates="autor")


class Livro(Base):
    __tablename__ = "livros"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200), index=True)
    isbn: Mapped[str] = mapped_column(String(13), unique=True)
    ano_publicacao: Mapped[int] = mapped_column(Integer)
    genero: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    disponivel: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=_agora)
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))

    autor: Mapped[Autor] = relationship(back_populates="livros")
