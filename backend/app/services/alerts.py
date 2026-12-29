from statistics import median

from .finance import nome_categoria, reais, total
from .parser import chave_descricao

MINIMO_FORA_DO_PADRAO = 50
VEZES_ACIMA_DO_NORMAL = 3


def alerta_limite(gasto: float, limite):
    if not limite:
        return None
    parte = gasto / limite
    if parte > 1:
        return {
            "tipo": "limite", "nivel": "critico", "titulo": "Limite do mês ultrapassado",
            "texto": f"Você gastou {reais(gasto)}, {reais(gasto - limite)} acima do limite de {reais(limite)}.",
        }
    if parte >= 0.8:
        return {
            "tipo": "limite", "nivel": "atencao", "titulo": "Perto do limite do mês",
            "texto": f"Você já usou {parte:.0%} do limite. Restam {reais(limite - gasto)}.",
        }
    return None


def alertas_repetidas(despesas):
    """Mesma descrição e mesmo valor, com no máximo um dia de diferença."""
    grupos = {}
    for t in sorted(despesas, key=lambda t: (t.date, t.id)):
        chave = chave_descricao(t.description)
        if chave:
            grupos.setdefault((chave, t.amount), []).append(t)

    alertas = []
    for grupo in grupos.values():
        if any((b.date - a.date).days <= 1 for a, b in zip(grupo, grupo[1:])):
            alertas.append({
                "tipo": "repetida", "nivel": "atencao", "titulo": "Cobrança que pode ser repetida",
                "texto": f"“{grupo[0].description}”, de {reais(grupo[0].amount)}, aparece mais de uma vez em datas próximas.",
            })
    return alertas


def alertas_fora_do_padrao(despesas_do_mes, historico):
    por_categoria = {}
    for t in historico:
        if t.category_id:
            por_categoria.setdefault(t.category_id, []).append(t)

    alertas = []
    for t in despesas_do_mes:
        outros = [o.amount for o in por_categoria.get(t.category_id, []) if o.id != t.id]
        if len(outros) < 4 or t.amount < MINIMO_FORA_DO_PADRAO:
            continue
        normal = median(outros)
        if t.amount > normal * VEZES_ACIMA_DO_NORMAL:
            alertas.append({
                "tipo": "fora_do_padrao", "nivel": "atencao", "titulo": "Gasto fora do padrão",
                "texto": f"“{t.description}” custou {reais(t.amount)}. Em {nome_categoria(t)}, o seu normal é perto de {reais(normal)}.",
            })
    return alertas


def gerar_alertas(despesas_do_mes, historico, limite):
    do_limite = alerta_limite(total(despesas_do_mes), limite)
    return (
        ([do_limite] if do_limite else [])
        + alertas_repetidas(despesas_do_mes)
        + alertas_fora_do_padrao(despesas_do_mes, historico)
    )
