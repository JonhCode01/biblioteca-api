from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import schemas
from app.database import get_db
from app.models import Autor, Livro
from app.security import usuario_atual

router = APIRouter(prefix="/livros", tags=["Livros"])


def _buscar(db: Session, livro_id: int) -> Livro:
    livro = db.get(Livro, livro_id)
    if livro is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Livro não encontrado")
    return livro


def _isbn_em_uso(db: Session, isbn: str, ignorar_id: int | None = None) -> bool:
    livro = db.scalar(select(Livro).where(Livro.isbn == isbn))
    return livro is not None and livro.id != ignorar_id


def _exigir_autor(db: Session, autor_id: int) -> None:
    if db.get(Autor, autor_id) is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"autor_id {autor_id} não existe")


@router.get("", response_model=list[schemas.LivroOut])
def listar(
    titulo: str | None = Query(None, description="Parte do título"),
    genero: str | None = Query(None, description="Gênero exato (sem diferenciar maiúsculas)"),
    autor_id: int | None = Query(None, description="ID do autor"),
    ano_min: int | None = Query(None, description="Ano de publicação mínimo"),
    ano_max: int | None = Query(None, description="Ano de publicação máximo"),
    disponivel: bool | None = Query(None, description="Somente disponíveis / indisponíveis"),
    skip: int = Query(0, ge=0, description="Itens a pular (paginação)"),
    limit: int = Query(20, ge=1, le=100, description="Itens por página"),
    db: Session = Depends(get_db),
):
    consulta = select(Livro).options(joinedload(Livro.autor)).order_by(Livro.titulo)
    if titulo:
        consulta = consulta.where(Livro.titulo.ilike(f"%{titulo}%"))
    if genero:
        consulta = consulta.where(Livro.genero.ilike(genero))
    if autor_id is not None:
        consulta = consulta.where(Livro.autor_id == autor_id)
    if ano_min is not None:
        consulta = consulta.where(Livro.ano_publicacao >= ano_min)
    if ano_max is not None:
        consulta = consulta.where(Livro.ano_publicacao <= ano_max)
    if disponivel is not None:
        consulta = consulta.where(Livro.disponivel == disponivel)
    return db.scalars(consulta.offset(skip).limit(limit)).all()


@router.get("/{livro_id}", response_model=schemas.LivroOut)
def obter(livro_id: int, db: Session = Depends(get_db)):
    return _buscar(db, livro_id)


@router.post("", response_model=schemas.LivroOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(usuario_atual)])
def criar(dados: schemas.LivroCreate, db: Session = Depends(get_db)):
    _exigir_autor(db, dados.autor_id)
    if _isbn_em_uso(db, dados.isbn):
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe um livro com este ISBN")
    livro = Livro(**dados.model_dump())
    db.add(livro)
    db.commit()
    db.refresh(livro)
    return livro


@router.patch("/{livro_id}", response_model=schemas.LivroOut, dependencies=[Depends(usuario_atual)])
def atualizar(livro_id: int, dados: schemas.LivroUpdate, db: Session = Depends(get_db)):
    """PATCH (e não PUT): permite alterar só alguns campos, ex.: marcar como emprestado."""
    livro = _buscar(db, livro_id)
    campos = dados.model_dump(exclude_unset=True)
    for obrigatorio in ("titulo", "isbn", "ano_publicacao", "disponivel", "autor_id"):
        if obrigatorio in campos and campos[obrigatorio] is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"O campo '{obrigatorio}' não pode ser nulo")
    if "autor_id" in campos:
        _exigir_autor(db, campos["autor_id"])
    if "isbn" in campos and _isbn_em_uso(db, campos["isbn"], livro_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe um livro com este ISBN")
    for campo, valor in campos.items():
        setattr(livro, campo, valor)
    db.commit()
    db.refresh(livro)
    return livro


@router.delete("/{livro_id}", status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(usuario_atual)])
def excluir(livro_id: int, db: Session = Depends(get_db)):
    livro = _buscar(db, livro_id)
    db.delete(livro)
    db.commit()
