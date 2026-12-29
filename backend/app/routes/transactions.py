from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Category, Transaction, User
from ..services import finance
from ..services.importer import ExtratoInvalido, ler_extrato

router = APIRouter(prefix="/transactions", tags=["Transactions"])

TAMANHO_MAXIMO = 5 * 1024 * 1024


class NovaCategoria(BaseModel):
    categoria_id: int


def buscar(db: Session, user: User, transacao_id: int) -> Transaction:
    transacao = db.query(Transaction).filter(
        Transaction.id == transacao_id, Transaction.user_id == user.id
    ).first()
    if not transacao:
        raise HTTPException(status_code=404, detail="Transação não encontrada")
    return transacao


@router.delete("/{transacao_id}")
def apagar(
    transacao_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.delete(buscar(db, current_user, transacao_id))
    db.commit()
    return {"saldo_atual": finance.saldo_atual(db, current_user)}


@router.patch("/{transacao_id}")
def corrigir_categoria(
    transacao_id: int,
    dados: NovaCategoria,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transacao = buscar(db, current_user, transacao_id)
    categoria = db.query(Category).filter(
        Category.id == dados.categoria_id, Category.user_id == current_user.id
    ).first()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    transacao.category_id = categoria.id
    db.commit()
    return finance.como_dict(transacao)


@router.post("/import")
def importar(
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.setup_step != "completed":
        raise HTTPException(status_code=400, detail="Antes, informe o saldo inicial e as categorias no chat.")

    conteudo = arquivo.file.read(TAMANHO_MAXIMO + 1)
    if len(conteudo) > TAMANHO_MAXIMO:
        raise HTTPException(status_code=413, detail="O arquivo passa de 5 MB.")
    try:
        linhas = ler_extrato(conteudo)
    except ExtratoInvalido as erro:
        raise HTTPException(status_code=400, detail=str(erro))

    ja_importadas = {
        x for (x,) in db.query(Transaction.external_id).filter(
            Transaction.user_id == current_user.id, Transaction.external_id.isnot(None)
        )
    }
    categorizador = finance.categorizador(db, current_user)
    novas = []
    for linha in linhas:
        if linha["external_id"] in ja_importadas:
            continue
        ja_importadas.add(linha["external_id"])
        despesa = linha["tipo"] == "despesa"
        novas.append(Transaction(
            description=linha["descricao"],
            amount=linha["valor"],
            date=linha["data"],
            kind=linha["tipo"],
            external_id=linha["external_id"],
            user_id=current_user.id,
            category_id=categorizador.escolher(linha["descricao"]) if despesa else None,
        ))
    db.add_all(novas)
    db.commit()

    return {
        "importadas": len(novas),
        "repetidas": len(linhas) - len(novas),
        "sem_categoria": sum(1 for t in novas if t.kind == "despesa" and not t.category_id),
        "mes_mais_recente": max(x["data"] for x in linhas).strftime("%Y-%m"),
        "saldo_atual": finance.saldo_atual(db, current_user),
    }
