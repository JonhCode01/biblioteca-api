"""Ponto de entrada da API Biblioteca."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (garante o registro dos modelos)
from app.config import CORS_ORIGINS
from app.database import Base, engine
from app.routers import auth, autores, livros

Base.metadata.create_all(bind=engine)  # cria as tabelas se ainda não existirem

app = FastAPI(
    title="API Biblioteca",
    description="API REST para gerenciar autores e livros de uma biblioteca. "
                "Leituras são públicas; criar, alterar e excluir exigem token JWT.",
    version="1.0.0",
)

# CORS restrito: apenas as origens listadas em CORS_ORIGINS (ver .env).
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=False,  # autenticação via cabeçalho Bearer, sem cookies
)


@app.exception_handler(RequestValidationError)
async def erro_de_validacao(_: Request, exc: RequestValidationError):
    """Converte erros do Pydantic em HTTP 400 com mensagens legíveis."""
    erros = [
        {"campo": ".".join(str(p) for p in e["loc"] if p != "body"), "mensagem": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=400, content={"detail": "Dados inválidos", "erros": erros})


app.include_router(auth.router)
app.include_router(autores.router)
app.include_router(livros.router)


@app.get("/", tags=["Status"])
def raiz():
    return {"api": "API Biblioteca", "documentacao": "/docs"}
