import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./finance.db")

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Colunas criadas depois da primeira versão. O create_all só cria tabelas novas,
# então quem já tem um finance.db precisa receber estas colunas sem perder os dados.
NOVAS_COLUNAS = {
    "users": {"monthly_limit": "FLOAT"},
    "transactions": {
        "kind": "VARCHAR NOT NULL DEFAULT 'despesa'",
        "external_id": "VARCHAR",
    },
}


def atualizar_banco():
    existentes = inspect(engine)
    with engine.begin() as conexao:
        for tabela, colunas in NOVAS_COLUNAS.items():
            atuais = {c["name"] for c in existentes.get_columns(tabela)}
            for nome, tipo in colunas.items():
                if nome not in atuais:
                    conexao.execute(text(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo}"))
