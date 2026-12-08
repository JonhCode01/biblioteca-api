"""Testes automatizados da API (banco SQLite em memória, isolado a cada teste)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Sessao = sessionmaker(bind=engine, autoflush=False)

    def _db():
        db = Sessao()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def auth(client):
    client.post("/auth/registro", json={"nome": "Ana", "email": "ana@exemplo.com", "senha": "segredo123"})
    r = client.post("/auth/login", data={"username": "ana@exemplo.com", "password": "segredo123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def autor(client, auth):
    return client.post("/autores", json={"nome": "Machado de Assis", "nacionalidade": "Brasileira"}, headers=auth).json()


def novo_livro(autor_id, **extra):
    base = {"titulo": "Dom Casmurro", "isbn": "9788535910663", "ano_publicacao": 1899,
            "genero": "Romance", "autor_id": autor_id}
    return {**base, **extra}


# ---------- Autenticação ----------
def test_registro_e_login(client):
    r = client.post("/auth/registro", json={"nome": "Ana", "email": "ana@exemplo.com", "senha": "segredo123"})
    assert r.status_code == 201 and "senha" not in r.json()
    r = client.post("/auth/login", data={"username": "ana@exemplo.com", "password": "segredo123"})
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"


def test_registro_email_duplicado(client):
    dados = {"nome": "Ana", "email": "ana@exemplo.com", "senha": "segredo123"}
    client.post("/auth/registro", json=dados)
    assert client.post("/auth/registro", json=dados).status_code == 409


def test_login_senha_errada(client):
    client.post("/auth/registro", json={"nome": "Ana", "email": "ana@exemplo.com", "senha": "segredo123"})
    r = client.post("/auth/login", data={"username": "ana@exemplo.com", "password": "errada"})
    assert r.status_code == 401


def test_rota_protegida_sem_token(client):
    assert client.post("/autores", json={"nome": "Alguém"}).status_code == 401
    assert client.get("/auth/me").status_code == 401


def test_token_invalido(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer abc.def.ghi"})
    assert r.status_code == 401


def test_rota_protegida_com_token(client, auth):
    r = client.get("/auth/me", headers=auth)
    assert r.status_code == 200 and r.json()["email"] == "ana@exemplo.com"


# ---------- CRUD de livros ----------
def test_crud_completo_de_livros(client, auth, autor):
    # POST
    r = client.post("/livros", json=novo_livro(autor["id"]), headers=auth)
    assert r.status_code == 201
    livro = r.json()
    assert livro["autor"]["nome"] == "Machado de Assis"
    # GET lista
    r = client.get("/livros")
    assert r.status_code == 200 and len(r.json()) == 1
    # GET individual
    assert client.get(f"/livros/{livro['id']}").json()["titulo"] == "Dom Casmurro"
    # PATCH
    r = client.patch(f"/livros/{livro['id']}", json={"disponivel": False}, headers=auth)
    assert r.status_code == 200 and r.json()["disponivel"] is False
    assert r.json()["titulo"] == "Dom Casmurro"  # campos não enviados permanecem
    # DELETE
    assert client.delete(f"/livros/{livro['id']}", headers=auth).status_code == 204
    assert client.get(f"/livros/{livro['id']}").status_code == 404


def test_filtros_de_livros(client, auth, autor):
    client.post("/livros", json=novo_livro(autor["id"]), headers=auth)
    client.post("/livros", json=novo_livro(autor["id"], titulo="Memórias Póstumas", isbn="9788535911000",
                                           ano_publicacao=1881, genero="Realismo", disponivel=False), headers=auth)
    assert len(client.get("/livros", params={"titulo": "casmurro"}).json()) == 1
    assert len(client.get("/livros", params={"genero": "realismo"}).json()) == 1
    assert len(client.get("/livros", params={"ano_max": 1890}).json()) == 1
    assert len(client.get("/livros", params={"disponivel": True}).json()) == 1
    assert len(client.get("/livros", params={"autor_id": autor["id"]}).json()) == 2
    assert len(client.get("/livros", params={"limit": 1}).json()) == 1


# ---------- Validação e erros ----------
def test_livro_inexistente(client):
    assert client.get("/livros/999").status_code == 404


def test_post_dados_invalidos(client, auth, autor):
    r = client.post("/livros", json=novo_livro(autor["id"], isbn="123"), headers=auth)
    assert r.status_code == 400 and r.json()["erros"][0]["campo"] == "isbn"
    r = client.post("/livros", json=novo_livro(autor["id"], ano_publicacao=3000), headers=auth)
    assert r.status_code == 400
    r = client.post("/livros", json={"titulo": "Sem ISBN"}, headers=auth)
    assert r.status_code == 400


def test_post_autor_inexistente(client, auth):
    r = client.post("/livros", json=novo_livro(999), headers=auth)
    assert r.status_code == 400


def test_isbn_duplicado(client, auth, autor):
    client.post("/livros", json=novo_livro(autor["id"]), headers=auth)
    r = client.post("/livros", json=novo_livro(autor["id"], titulo="Outro"), headers=auth)
    assert r.status_code == 409


def test_patch_e_delete_inexistentes(client, auth):
    assert client.patch("/livros/999", json={"titulo": "X"}, headers=auth).status_code == 404
    assert client.delete("/livros/999", headers=auth).status_code == 404


def test_patch_campo_nulo(client, auth, autor):
    livro = client.post("/livros", json=novo_livro(autor["id"]), headers=auth).json()
    r = client.patch(f"/livros/{livro['id']}", json={"titulo": None}, headers=auth)
    assert r.status_code == 400


def test_nao_exclui_autor_com_livros(client, auth, autor):
    client.post("/livros", json=novo_livro(autor["id"]), headers=auth)
    assert client.delete(f"/autores/{autor['id']}", headers=auth).status_code == 409


def test_crud_autor(client, auth):
    r = client.post("/autores", json={"nome": "Clarice Lispector"}, headers=auth)
    assert r.status_code == 201
    aid = r.json()["id"]
    assert client.patch(f"/autores/{aid}", json={"nacionalidade": "Brasileira"}, headers=auth).json()["nacionalidade"] == "Brasileira"
    assert client.delete(f"/autores/{aid}", headers=auth).status_code == 204


# ---------- CORS ----------
def test_cors_origem_permitida(client):
    r = client.options("/livros", headers={"Origin": "http://localhost:3000",
                                           "Access-Control-Request-Method": "POST",
                                           "Access-Control-Request-Headers": "Authorization"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_origem_bloqueada(client):
    r = client.options("/livros", headers={"Origin": "http://site-malicioso.com",
                                           "Access-Control-Request-Method": "GET"})
    assert r.status_code == 400
    assert "access-control-allow-origin" not in r.headers
