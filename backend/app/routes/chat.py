import re
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Category, Transaction, User
from ..schemas import ChatMessage
from ..services import finance
from ..services.alerts import alerta_limite
from ..services.assistant import AJUDA, eh_pergunta, responder
from ..services.finance import reais
from ..services.parser import extrair_valor, normalizar, parse_message

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.get("/")
def inicio(current_user: User = Depends(get_current_user)):
    """Diz em que etapa a conta está, para o chat abrir com a pergunta certa."""
    return {"etapa": current_user.setup_step}


@router.post("/")
def chat(
    payload: ChatMessage,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    mensagem = payload.message.strip()
    if current_user.setup_step == "waiting_balance":
        return configurar_saldo(db, current_user, mensagem)
    if current_user.setup_step == "waiting_categories":
        return configurar_categorias(db, current_user, mensagem)

    t = normalizar(mensagem)
    valor = extrair_valor(mensagem)
    pergunta = eh_pergunta(mensagem)

    if t in ("ajuda", "help", "oi", "ola"):
        return {"mensagem": AJUDA}

    if re.match(r"(meu |definir |mudar |novo |qual |tirar |remover |sem )?(e )?(o )?(meu )?limite\b", t):
        return limite(db, current_user, t, None if pergunta else valor)

    if not pergunta and valor is not None and re.match(r"(meu saldo|corrigir saldo|ajustar saldo)\b", t):
        novo = -valor if re.search(r"-\s*(r\$)?\s*\d", t) else valor
        current_user.balance = round(novo - finance.movimento(db, current_user), 2)
        db.commit()
        return {"mensagem": f"Pronto, ajustei seu saldo atual para {reais(novo)}.", "saldo_atual": novo}

    nova = re.match(r"(?:nova|criar|adicionar)\s+categoria:?\s+(.+)", mensagem, re.I)
    if nova:
        return criar_categoria(db, current_user, nova.group(1).strip())

    if pergunta:
        return responder(db, current_user, mensagem, date.today())

    return registrar(db, current_user, mensagem)


def configurar_saldo(db: Session, user: User, mensagem: str):
    saldo = extrair_valor(mensagem)
    if saldo is None:
        return {"mensagem": "Qual é o seu saldo inicial? 💰"}
    if re.search(r"-\s*(r\$)?\s*\d", normalizar(mensagem)):
        saldo = -saldo
    user.balance = saldo
    user.setup_step = "waiting_categories"
    db.commit()
    return {
        "mensagem": "Perfeito! 💜 Agora me diga quais categorias você quer usar (separadas por vírgula)."
    }


def configurar_categorias(db: Session, user: User, mensagem: str):
    sem_repetir = {}
    for nome in (c.strip() for c in mensagem.split(",")):
        if nome:
            sem_repetir.setdefault(normalizar(nome), nome)
    nomes = list(sem_repetir.values())
    if not nomes:
        return {"mensagem": "Por favor, informe ao menos uma categoria."}
    for nome in nomes:
        db.add(Category(name=nome, user_id=user.id))
    user.setup_step = "completed"
    user.is_configured = True
    db.commit()
    return {
        "mensagem": "Configuração concluída com sucesso 🎉 Agora você pode registrar seus gastos!\n\n" + AJUDA
    }


def criar_categoria(db: Session, user: User, nome: str):
    if any(normalizar(c.name) == normalizar(nome) for c in finance.categorias(db, user)):
        return {"mensagem": f"Você já tem a categoria {nome}."}
    db.add(Category(name=nome, user_id=user.id))
    db.commit()
    return {"mensagem": f"Criei a categoria {nome}."}


def gasto_do_mes(db: Session, user: User) -> float:
    return finance.total(
        finance.transacoes(db, user, *finance.limites_do_mes(date.today()), tipo="despesa")
    )


def limite(db: Session, user: User, texto: str, valor):
    if re.match(r"(tirar|remover|sem)\b", texto):
        user.monthly_limit = None
        db.commit()
        return {"mensagem": "Tirei o limite do mês."}
    if valor:
        user.monthly_limit = valor
        db.commit()
    if not user.monthly_limit:
        return {"mensagem": "Você ainda não tem um limite. Para criar, escreva por exemplo: limite 1500"}
    gasto = gasto_do_mes(db, user)
    return {
        "mensagem": f"Seu limite do mês é {reais(user.monthly_limit)}. Você já gastou {reais(gasto)}."
    }


def registrar(db: Session, user: User, mensagem: str):
    data = parse_message(mensagem)
    if not data["valor"]:
        return {"mensagem": "Não consegui identificar o valor 😕\n\n" + AJUDA}

    despesa = data["tipo"] == "despesa"
    transacao = Transaction(
        description=data["descricao"],
        amount=data["valor"],
        date=date.today(),
        kind=data["tipo"],
        user_id=user.id,
        category_id=finance.categorizador(db, user).escolher(mensagem) if despesa else None,
    )
    db.add(transacao)
    db.commit()

    return {
        "mensagem": "Gasto registrado com sucesso ✅" if despesa else "Receita registrada com sucesso ✅",
        "saldo_atual": finance.saldo_atual(db, user),
        "registrada": finance.como_dict(transacao),
        "categorias_disponiveis": [
            {"id": c.id, "nome": c.name} for c in finance.categorias(db, user)
        ] if despesa else [],
        "alerta": alerta_limite(gasto_do_mes(db, user), user.monthly_limit) if despesa else None,
    }
