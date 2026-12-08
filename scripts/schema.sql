-- Script de criação do banco (SQLite). Gerado a partir dos modelos SQLAlchemy.
-- A API também cria estas tabelas sozinha na primeira execução (create_all).

PRAGMA foreign_keys = ON;

CREATE TABLE autores (
	id INTEGER NOT NULL, 
	nome VARCHAR(120) NOT NULL, 
	nacionalidade VARCHAR(60), 
	PRIMARY KEY (id), 
	UNIQUE (nome)
);

CREATE TABLE usuarios (
	id INTEGER NOT NULL, 
	nome VARCHAR(100) NOT NULL, 
	email VARCHAR(150) NOT NULL, 
	senha_hash VARCHAR(200) NOT NULL, 
	criado_em DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_usuarios_email ON usuarios (email);

CREATE TABLE livros (
	id INTEGER NOT NULL, 
	titulo VARCHAR(200) NOT NULL, 
	isbn VARCHAR(13) NOT NULL, 
	ano_publicacao INTEGER NOT NULL, 
	genero VARCHAR(60), 
	disponivel BOOLEAN NOT NULL, 
	criado_em DATETIME NOT NULL, 
	autor_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (isbn), 
	FOREIGN KEY(autor_id) REFERENCES autores (id)
);
CREATE INDEX ix_livros_genero ON livros (genero);
CREATE INDEX ix_livros_titulo ON livros (titulo);
