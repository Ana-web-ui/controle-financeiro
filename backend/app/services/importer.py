"""Lê extratos em OFX ou CSV e devolve as transações em um formato só."""
import csv
import hashlib
import html
import io
import re
from datetime import date, datetime

from .parser import normalizar, para_numero

COLUNAS = {
    "data": ("data", "date", "data lancamento", "data da compra", "data movimento"),
    "valor": ("valor", "amount", "valor (r$)", "valor r$", "valor (em r$)"),
    "descricao": ("descricao", "title", "description", "historico", "lancamento", "estabelecimento", "memo"),
    "id": ("identificador", "id"),
}


class ExtratoInvalido(ValueError):
    pass


def ler_extrato(conteudo: bytes):
    texto = _decodificar(conteudo)
    linhas = _ler_ofx(texto) if "<ofx>" in texto.lower() else _ler_csv(texto)
    if not linhas:
        raise ExtratoInvalido("Não encontrei transações neste arquivo.")
    return linhas


def _decodificar(conteudo: bytes) -> str:
    try:
        return conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return conteudo.decode("cp1252", errors="replace")


def _linha(dia: date, descricao: str, valor: float, identificador: str, cartao: bool):
    """valor negativo é despesa. Devolve None quando a linha não deve entrar."""
    if not valor:
        return None
    # pagar a fatura não é receita, é só o dinheiro mudando de lugar
    if cartao and valor > 0 and "pagamento" in normalizar(descricao):
        return None
    return {
        "data": dia,
        "descricao": descricao or "Sem descrição",
        "valor": round(abs(valor), 2),
        "tipo": "receita" if valor > 0 else "despesa",
        "external_id": hashlib.sha256(identificador.encode()).hexdigest()[:32],
    }


def _ler_ofx(texto: str):
    def campo(nome, bloco):
        achado = re.search(rf"<{nome}>([^<\r\n]*)", bloco, re.I)
        return html.unescape(achado.group(1)).strip() if achado else ""

    cartao = "<ccstmtrs>" in texto.lower()
    conta = campo("ACCTID", texto)
    linhas = []
    for bloco in re.split(r"<STMTTRN>", texto, flags=re.I)[1:]:
        bloco = re.split(r"</STMTTRN>|</BANKTRANLIST>", bloco, flags=re.I)[0]
        try:
            dia = datetime.strptime(campo("DTPOSTED", bloco)[:8], "%Y%m%d").date()
            valor = para_numero(campo("TRNAMT", bloco))
        except ValueError:
            raise ExtratoInvalido("O arquivo OFX tem uma transação sem data ou valor.")
        descricao = campo("MEMO", bloco) or campo("NAME", bloco)
        # alguns bancos repetem o FITID, por isso a data e o valor também entram
        chave = f"ofx|{conta}|{campo('FITID', bloco)}|{dia}|{valor}|{descricao}"
        linhas.append(_linha(dia, descricao, valor, chave, cartao))
    return [x for x in linhas if x]


def _data(texto: str) -> date:
    texto = texto.strip()[:10]
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    raise ValueError(texto)


def _ler_csv(texto: str):
    linhas_texto = texto.splitlines()
    for inicio, linha in enumerate(linhas_texto[:30]):
        separador = max(";,\t", key=linha.count)
        cabecalho = [normalizar(c) for c in next(csv.reader([linha], delimiter=separador), [])]
        posicao = {
            campo: next((cabecalho.index(n) for n in nomes if n in cabecalho), None)
            for campo, nomes in COLUNAS.items()
        }
        if posicao["data"] is not None and posicao["valor"] is not None:
            break
    else:
        raise ExtratoInvalido("Não reconheci este arquivo. Envie um OFX, ou um CSV com colunas de data e valor.")

    # a fatura do Nubank (date, title, amount) mostra as compras com valor positivo
    cartao = "title" in cabecalho and "amount" in cabecalho
    linhas, repeticoes = [], {}
    corpo = io.StringIO("\n".join(linhas_texto[inicio + 1:]))
    for colunas in csv.reader(corpo, delimiter=separador):
        def campo(nome):
            i = posicao[nome]
            return colunas[i].strip() if i is not None and i < len(colunas) else ""

        try:
            dia, valor = _data(campo("data")), para_numero(campo("valor"))
        except ValueError:
            continue  # linha de saldo, total ou em branco
        if cartao:
            valor = -valor
        base = f"csv|{campo('id')}|{dia}|{campo('descricao')}|{valor}"
        # duas compras iguais no mesmo arquivo são duas compras, e não uma repetição da importação
        repeticoes[base] = repeticoes.get(base, 0) + 1
        linhas.append(_linha(dia, campo("descricao"), valor, f"{base}|{repeticoes[base]}", cartao))
    return [x for x in linhas if x]
