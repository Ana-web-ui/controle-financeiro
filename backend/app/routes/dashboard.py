from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from ..models import Transaction, Category, User
from ..auth import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/")
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # total gasto
    total_gasto = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == current_user.id
    ).scalar() or 0

    saldo_atual = current_user.balance - total_gasto

    categorias = db.query(Category).filter(
        Category.user_id == current_user.id
    ).all()

    # outerjoin mantém os gastos sem categoria, para a soma bater com o total
    gastos_categoria = (
        db.query(
            func.coalesce(Category.name, "Sem categoria"),
            func.sum(Transaction.amount)
        )
        .select_from(Transaction)
        .outerjoin(Category, Transaction.category_id == Category.id)
        .filter(Transaction.user_id == current_user.id)
        .group_by(Category.name)
        .all()
    )

    return {
        "saldo_inicial": current_user.balance,
        "saldo_atual": saldo_atual,
        "total_gasto": total_gasto,
        "categorias": [c.name for c in categorias],
        "gastos_por_categoria": [
            {"categoria": g[0], "total": g[1]} for g in gastos_categoria
        ]
    }