import calendar
from datetime import date

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from ..models import Category, Transaction, User
from .parser import Categorizador


def reais(valor: float) -> str:
    texto = f"{abs(valor):,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{'-' if valor < 0 else ''}R$ {texto}"


def movimento(db: Session, user: User) -> float:
    """Receitas menos despesas de todo o histórico."""
    com_sinal = case((Transaction.kind == "receita", Transaction.amount), else_=-Transaction.amount)
    return db.query(func.sum(com_sinal)).filter(Transaction.user_id == user.id).scalar() or 0


def saldo_atual(db: Session, user: User) -> float:
    return round((user.balance or 0) + movimento(db, user), 2)


def limites_do_mes(dia: date):
    ultimo = calendar.monthrange(dia.year, dia.month)[1]
    return dia.replace(day=1), dia.replace(day=ultimo)


def transacoes(db: Session, user: User, inicio=None, fim=None, tipo=None):
    consulta = db.query(Transaction).filter(Transaction.user_id == user.id)
    if inicio:
        consulta = consulta.filter(Transaction.date >= inicio)
    if fim:
        consulta = consulta.filter(Transaction.date <= fim)
    if tipo:
        consulta = consulta.filter(Transaction.kind == tipo)
    return consulta.order_by(Transaction.date.desc(), Transaction.id.desc()).all()


def categorias(db: Session, user: User):
    return db.query(Category).filter(Category.user_id == user.id).order_by(Category.id).all()


def categorizador(db: Session, user: User) -> Categorizador:
    historico = (
        db.query(Transaction).filter(Transaction.user_id == user.id).order_by(Transaction.id).all()
    )
    return Categorizador(categorias(db, user), historico)


def total(lista) -> float:
    return round(sum(t.amount for t in lista), 2)


def nome_categoria(transacao: Transaction) -> str:
    if transacao.category:
        return transacao.category.name
    return "Receita" if transacao.kind == "receita" else "Sem categoria"


def por_categoria(despesas):
    somas = {}
    for t in despesas:
        nome = nome_categoria(t)
        somas[nome] = somas.get(nome, 0) + t.amount
    return [
        {"categoria": nome, "total": round(valor, 2)}
        for nome, valor in sorted(somas.items(), key=lambda item: -item[1])
    ]


def como_dict(t: Transaction) -> dict:
    return {
        "id": t.id,
        "descricao": t.description,
        "valor": t.amount,
        "data": t.date.isoformat(),
        "tipo": t.kind,
        "categoria_id": t.category_id,
        "categoria": nome_categoria(t),
    }
