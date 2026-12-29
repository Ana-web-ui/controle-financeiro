"""Respostas do chat para perguntas sobre os gastos. Funciona por regras, sem serviço externo."""
import re
from datetime import date, timedelta

from . import finance
from .finance import reais
from .parser import normalizar

AJUDA = (
    "Você pode me dizer, por exemplo:\n"
    "• mercado 50\n"
    "• recebi 2000 de salário\n"
    "• quanto gastei este mês?\n"
    "• quanto gastei com transporte na semana?\n"
    "• qual foi meu maior gasto?\n"
    "• limite 1500\n"
    "• nova categoria pets\n"
    "• meu saldo é 900"
)


def eh_pergunta(texto: str) -> bool:
    t = normalizar(texto)
    return t.endswith("?") or bool(
        re.match(r"(quanto|quantos|qual|quais|como|onde|mostr\w*|list\w*|resumo|saldo|ultim\w+|extrato)\b", t)
    )


def periodo(t: str, hoje: date):
    if "ontem" in t:
        ontem = hoje - timedelta(days=1)
        return ontem, ontem, "ontem"
    if "hoje" in t:
        return hoje, hoje, "hoje"
    if "semana" in t:
        return hoje - timedelta(days=hoje.weekday()), hoje, "nesta semana"
    if "mes passado" in t or "ultimo mes" in t:
        inicio, fim = finance.limites_do_mes(hoje.replace(day=1) - timedelta(days=1))
        return inicio, fim, "no mês passado"
    dias = re.search(r"(\d{1,3}) dias", t)
    if dias:
        return hoje - timedelta(days=int(dias.group(1)) - 1), hoje, f"nos últimos {dias.group(1)} dias"
    if re.search(r"\bano\b", t):
        return hoje.replace(month=1, day=1), hoje, "neste ano"
    if re.search(r"\b(total|tudo|sempre)\b", t):
        return None, None, "até agora"
    return *finance.limites_do_mes(hoje), "neste mês"


def responder(db, user, texto: str, hoje: date) -> dict:
    t = normalizar(texto)
    inicio, fim, quando = periodo(t, hoje)

    if re.search(r"\bultim[ao]s\b", t) and "dias" not in t or "extrato" in t:
        ultimas = finance.transacoes(db, user)[:5]
        if not ultimas:
            return {"mensagem": "Você ainda não registrou nada."}
        return {"mensagem": "Estas são as suas últimas transações:",
                "transacoes": [finance.como_dict(x) for x in ultimas]}

    if re.search(r"\b(recebi|receita|receitas|ganhei|entrou)\b", t):
        valor = finance.total(finance.transacoes(db, user, inicio, fim, "receita"))
        return {"mensagem": f"Você recebeu {reais(valor)} {quando}."}

    if "saldo" in t:
        return {"mensagem": f"Seu saldo atual é {reais(finance.saldo_atual(db, user))}."}

    categoria = finance.categorizador(db, user).citada(t)
    if not categoria and not re.search(r"gast|despesa|resumo|categoria|compr|pagu|onde", t):
        return {"mensagem": "Ainda não sei responder isso. " + AJUDA}

    despesas = finance.transacoes(db, user, inicio, fim, "despesa")
    if categoria:
        despesas = [d for d in despesas if d.category_id == categoria.id]
    onde = f" com {categoria.name}" if categoria else ""

    if not despesas:
        return {"mensagem": f"Não encontrei gastos{onde} {quando}."}

    if "maior" in t and "categoria" not in t:
        maior = max(despesas, key=lambda d: d.amount)
        return {"mensagem": f"Seu maior gasto{onde} {quando} foi este:",
                "transacoes": [finance.como_dict(maior)]}

    resposta = {"mensagem": f"Você gastou {reais(finance.total(despesas))}{onde} {quando}."}
    if not categoria:
        resposta["categorias"] = finance.por_categoria(despesas)[:5]
    return resposta
