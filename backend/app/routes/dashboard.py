from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import User
from ..services import finance
from ..services.alerts import gerar_alertas

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/")
def get_dashboard(
    mes: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Resumo de um mês (AAAA-MM). Sem o parâmetro, usa o mês atual."""
    try:
        dia = datetime.strptime(mes, "%Y-%m").date() if mes else date.today()
    except ValueError:
        raise HTTPException(status_code=400, detail="Use o mês no formato AAAA-MM.")

    inicio, fim = finance.limites_do_mes(dia)
    do_mes = finance.transacoes(db, current_user, inicio, fim)
    despesas = [t for t in do_mes if t.kind == "despesa"]
    receitas = [t for t in do_mes if t.kind == "receita"]
    historico = finance.transacoes(db, current_user, tipo="despesa")

    semanas = [0.0] * ((fim.day - 1) // 7 + 1)
    for t in despesas:
        semanas[(t.date.day - 1) // 7] += t.amount

    return {
        "mes": inicio.strftime("%Y-%m"),
        "configurado": bool(current_user.is_configured),
        "saldo_inicial": current_user.balance,
        "saldo_atual": finance.saldo_atual(db, current_user),
        "total_gasto": finance.total(despesas),
        "total_recebido": finance.total(receitas),
        "limite_mensal": current_user.monthly_limit,
        "categorias": [{"id": c.id, "nome": c.name} for c in finance.categorias(db, current_user)],
        "gastos_por_categoria": finance.por_categoria(despesas),
        "gastos_por_semana": [
            {"semana": f"Sem {i}", "total": round(v, 2)} for i, v in enumerate(semanas, 1)
        ],
        "transacoes": [finance.como_dict(t) for t in do_mes],
        "alertas": gerar_alertas(despesas, historico, current_user.monthly_limit),
    }
