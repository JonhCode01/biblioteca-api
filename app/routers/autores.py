from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.models import Autor
from app.security import usuario_atual

router = APIRouter(prefix="/autores", tags=["Autores"])


def _buscar(db: Session, autor_id: int) -> Autor:
    autor = db.get(Autor, autor_id)
    if autor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Autor não encontrado")
    return autor


def _nome_em_uso(db: Session, nome: str, ignorar_id: int | None = None) -> bool:
    autor = db.scalar(select(Autor).where(Autor.nome == nome))
    return autor is not None and autor.id != ignorar_id


@router.get("", response_model=list[schemas.AutorOut])
def listar(
    nome: str | None = Query(None, description="Filtra por parte do nome"),
    db: Session = Depends(get_db),
):
    consulta = select(Autor).order_by(Autor.nome)
    if nome:
        consulta = consulta.where(Autor.nome.ilike(f"%{nome}%"))
    return db.scalars(consulta).all()


@router.get("/{autor_id}", response_model=schemas.AutorOut)
def obter(autor_id: int, db: Session = Depends(get_db)):
    return _buscar(db, autor_id)


@router.post("", response_model=schemas.AutorOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(usuario_atual)])
def criar(dados: schemas.AutorCreate, db: Session = Depends(get_db)):
    if _nome_em_uso(db, dados.nome):
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe um autor com este nome")
    autor = Autor(**dados.model_dump())
    db.add(autor)
    db.commit()
    db.refresh(autor)
    return autor


@router.patch("/{autor_id}", response_model=schemas.AutorOut, dependencies=[Depends(usuario_atual)])
def atualizar(autor_id: int, dados: schemas.AutorUpdate, db: Session = Depends(get_db)):
    autor = _buscar(db, autor_id)
    campos = dados.model_dump(exclude_unset=True)
    if "nome" in campos and campos["nome"] is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "O nome não pode ser nulo")
    if "nome" in campos and _nome_em_uso(db, campos["nome"], autor_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe um autor com este nome")
    for campo, valor in campos.items():
        setattr(autor, campo, valor)
    db.commit()
    db.refresh(autor)
    return autor


@router.delete("/{autor_id}", status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(usuario_atual)])
def excluir(autor_id: int, db: Session = Depends(get_db)):
    autor = _buscar(db, autor_id)
    if autor.livros:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Não é possível excluir um autor que possui livros cadastrados",
        )
    db.delete(autor)
    db.commit()
