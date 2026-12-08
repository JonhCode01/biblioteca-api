# API Biblioteca

API REST para gerenciar o acervo de uma biblioteca (**autores** e **livros**), desenvolvida como Atividade Prática da disciplina *Arquitetura e Desenvolvimento de APIs* (UNINTER).

Qualquer pessoa pode **consultar** o acervo. Para **cadastrar, alterar ou excluir** é preciso estar autenticado (token JWT).

## Tecnologias

| Item | Tecnologia |
|------|-----------|
| Linguagem | Python 3.10+ |
| Framework | FastAPI |
| Banco de dados | SQLite (arquivo `biblioteca.db`) |
| ORM | SQLAlchemy 2.0 |
| Validação | Pydantic |
| Autenticação | JWT (PyJWT) + senhas com PBKDF2-SHA256 |
| Testes | pytest + TestClient, Swagger UI e cURL |

## Pré-requisitos

- Python 3.10 ou superior
- `pip` e (recomendado) `venv`

## Instalação

```bash
git clone <URL-DO-REPOSITORIO>
cd biblioteca-api

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Configuração (variáveis de ambiente)

```bash
cp .env.example .env             # Windows: copy .env.example .env
```

Edite o `.env` e defina uma `SECRET_KEY` própria (para gerar uma: `python -c "import secrets; print(secrets.token_hex(32))"`).

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `DATABASE_URL` | String de conexão do banco | `sqlite:///./biblioteca.db` |
| `SECRET_KEY` | Chave de assinatura dos tokens JWT | *(definir no .env)* |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do token | `30` |
| `CORS_ORIGINS` | Origens permitidas, separadas por vírgula | `http://localhost:3000,http://localhost:5173` |

### Banco de dados

Não é preciso fazer nada: as tabelas são criadas automaticamente na primeira execução (`Base.metadata.create_all`). Para criar a estrutura manualmente, use o script `scripts/schema.sql`:

```bash
sqlite3 biblioteca.db < scripts/schema.sql
```

## Executando

```bash
uvicorn app.main:app --reload
```

- API: <http://localhost:8000>
- **Swagger UI:** <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>

## Testes automatizados

```bash
pytest -v
```

Os testes usam um banco SQLite em memória; não afetam o `biblioteca.db`.

## Endpoints

| Método | Endpoint | Finalidade | Autenticação | Respostas |
|--------|----------|-----------|:---:|-----------|
| POST | `/auth/registro` | Cadastrar usuário | – | 201 / 400 / 409 |
| POST | `/auth/login` | Obter token JWT | – | 200 / 401 |
| GET | `/auth/me` | Dados do usuário logado | ✔ | 200 / 401 |
| GET | `/autores` | Listar autores (filtro `nome`) | – | 200 |
| GET | `/autores/{id}` | Consultar autor | – | 200 / 404 |
| POST | `/autores` | Criar autor | ✔ | 201 / 400 / 401 / 409 |
| PATCH | `/autores/{id}` | Atualizar autor | ✔ | 200 / 400 / 401 / 404 / 409 |
| DELETE | `/autores/{id}` | Excluir autor (sem livros) | ✔ | 204 / 401 / 404 / 409 |
| GET | `/livros` | Listar livros com filtros e paginação | – | 200 / 400 |
| GET | `/livros/{id}` | Consultar livro | – | 200 / 404 |
| POST | `/livros` | Criar livro | ✔ | 201 / 400 / 401 / 409 |
| PATCH | `/livros/{id}` | Atualizar livro (parcial) | ✔ | 200 / 400 / 401 / 404 / 409 |
| DELETE | `/livros/{id}` | Excluir livro | ✔ | 204 / 401 / 404 |

**Filtros de `GET /livros`:** `titulo`, `genero`, `autor_id`, `ano_min`, `ano_max`, `disponivel`, `skip`, `limit`.

## Exemplo de uso

```bash
# 1) Cadastrar um usuário
curl -X POST http://localhost:8000/auth/registro \
  -H "Content-Type: application/json" \
  -d '{"nome":"Ana Souza","email":"ana@exemplo.com","senha":"segredo123"}'

# 2) Fazer login (o campo "username" recebe o e-mail)
curl -X POST http://localhost:8000/auth/login \
  -d "username=ana@exemplo.com&password=segredo123"
# -> {"access_token":"<TOKEN>","token_type":"bearer"}

# 3) Criar um autor e um livro usando o token
curl -X POST http://localhost:8000/autores \
  -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" \
  -d '{"nome":"Machado de Assis","nacionalidade":"Brasileira"}'

curl -X POST http://localhost:8000/livros \
  -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" \
  -d '{"titulo":"Dom Casmurro","isbn":"9788535910663","ano_publicacao":1899,"genero":"Romance","autor_id":1}'

# 4) Consultar (público)
curl "http://localhost:8000/livros?genero=Romance&ano_max=1900"
```

### Testando a autenticação no Swagger

1. Abra `/docs` e use `POST /auth/registro` para criar um usuário de teste (você escolhe e-mail e senha; nenhuma credencial vem fixa no repositório).
2. Clique em **Authorize**, informe o e-mail em *username* e a senha em *password*.
3. As rotas com cadeado (POST/PATCH/DELETE) passam a funcionar.

## Estrutura do projeto

```
biblioteca-api/
├── app/
│   ├── main.py          # aplicação, CORS e tratamento global de erros
│   ├── config.py        # leitura das variáveis de ambiente
│   ├── database.py      # engine, sessão e Base do SQLAlchemy
│   ├── models.py        # modelos ORM (Usuario, Autor, Livro)
│   ├── schemas.py       # validação/serialização (Pydantic)
│   ├── security.py      # hash de senha, JWT e dependência de autenticação
│   └── routers/         # rotas: auth.py, autores.py, livros.py
├── tests/test_api.py    # testes automatizados
├── scripts/schema.sql   # script de criação do banco
├── requirements.txt
├── .env.example
└── README.md
```

## Decisões de projeto (resumo)

- **PATCH em vez de PUT:** permite alterações parciais (ex.: apenas `disponivel`), sem reenviar o recurso inteiro.
- **HTTP 400 para dados inválidos:** os erros de validação do Pydantic são convertidos em 400 com lista de campos e mensagens.
- **CORS restrito:** só as origens do `CORS_ORIGINS`, métodos `GET/POST/PATCH/DELETE/OPTIONS` e cabeçalhos `Authorization`/`Content-Type`.
- **Leitura pública, escrita protegida:** consultar o acervo não exige login; alterar dados exige token.
