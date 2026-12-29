import os
import tempfile
from datetime import date, timedelta
from uuid import uuid4

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/teste.db"

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.importer import ExtratoInvalido, ler_extrato
from app.services.parser import extrair_valor

OFX = b"""OFXHEADER:100
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKACCTFROM><ACCTID>123</BANKACCTFROM><BANKTRANLIST>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261203120000[-3:BRT]<TRNAMT>-42.50<FITID>a1<MEMO>IFOOD *PIZZA &amp; CIA</STMTTRN>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20261205<TRNAMT>3000.00<FITID>a2<MEMO>SALARIO</STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"""


@pytest.fixture
def cliente():
    c = TestClient(app)
    conta = {"email": f"{uuid4().hex}@teste.test", "password": "segredo1"}
    token = c.post("/auth/register", json=conta).json()["access_token"]
    c.headers["Authorization"] = f"Bearer {token}"
    return c


@pytest.fixture
def pronto(cliente):
    falar(cliente, "R$ 1.000,00")
    falar(cliente, "Mercado, Transporte, Lazer")
    return cliente


def falar(c, texto):
    r = c.post("/chat/", json={"message": texto})
    assert r.status_code == 200, r.text
    return r.json()


def importar(c, conteudo, nome="extrato.ofx"):
    return c.post("/transactions/import", files={"arquivo": (nome, conteudo)})


@pytest.mark.parametrize("texto,valor", [
    ("mercado 50", 50), ("uber 23,90", 23.9), ("aluguel 1.234,56", 1234.56), ("tv 1.500", 1500),
    ("2 pizzas R$ 80", 80), ("recebi 2 mil", 2000), ("ganhei 10000", 10000), ("oi", None),
])
def test_valor(texto, valor):
    assert extrair_valor(texto) == valor


def test_configuracao_e_registro(cliente):
    assert "saldo inicial" in falar(cliente, "oi")["mensagem"]
    falar(cliente, "1000")
    falar(cliente, "Mercado, mercado, Lazer")
    r = falar(cliente, "mercado 50")
    assert (r["saldo_atual"], r["registrada"]["categoria"]) == (950, "Mercado")
    r = falar(cliente, "recebi 200 de freela")
    assert (r["saldo_atual"], r["registrada"]["tipo"]) == (1150, "receita")


def test_perguntas(pronto):
    falar(pronto, "mercado 50")
    falar(pronto, "uber 30")
    assert "R$ 80,00" in falar(pronto, "quanto gastei este mês?")["mensagem"]
    assert "R$ 30,00 com Transporte" in falar(pronto, "quanto gastei com transporte?")["mensagem"]
    assert "R$ 920,00" in falar(pronto, "qual é o meu saldo?")["mensagem"]
    assert falar(pronto, "qual foi meu maior gasto?")["transacoes"][0]["valor"] == 50
    assert len(falar(pronto, "últimas transações")["transacoes"]) == 2
    assert "Ainda não sei" in falar(pronto, "vai chover 20 mm?")["mensagem"]
    assert len(pronto.get("/dashboard/").json()["transacoes"]) == 2


def test_limite_saldo_e_categoria_nova(pronto):
    assert "R$ 100,00" in falar(pronto, "limite 100")["mensagem"]
    assert falar(pronto, "mercado 85")["alerta"]["nivel"] == "atencao"
    assert falar(pronto, "uber 30")["alerta"]["nivel"] == "critico"
    assert "Tirei" in falar(pronto, "tirar limite")["mensagem"]
    assert falar(pronto, "meu saldo é 500")["saldo_atual"] == 500
    assert pronto.get("/dashboard/").json()["saldo_atual"] == 500
    falar(pronto, "nova categoria Pets")
    assert falar(pronto, "pets 40")["registrada"]["categoria"] == "Pets"


def test_corrigir_categoria_e_aprender(pronto):
    r = falar(pronto, "gastei 40 na livraria")
    lazer = next(c["id"] for c in r["categorias_disponiveis"] if c["nome"] == "Lazer")
    assert r["registrada"]["categoria"] == "Sem categoria"
    pronto.patch(f"/transactions/{r['registrada']['id']}", json={"categoria_id": lazer})
    assert falar(pronto, "livraria 90")["registrada"]["categoria"] == "Lazer"


def test_desfazer_so_o_que_e_seu(pronto):
    feito = falar(pronto, "mercado 50")["registrada"]["id"]
    outra = TestClient(app)
    token = outra.post(
        "/auth/register", json={"email": f"{uuid4().hex}@teste.test", "password": "segredo1"}
    ).json()["access_token"]
    outra.headers["Authorization"] = f"Bearer {token}"
    assert outra.delete(f"/transactions/{feito}").status_code == 404
    assert pronto.delete(f"/transactions/{feito}").json()["saldo_atual"] == 1000


def test_importar_ofx_sem_duplicar(pronto):
    r = importar(pronto, OFX).json()
    assert (r["importadas"], r["repetidas"], r["saldo_atual"]) == (2, 0, 3957.5)
    r = importar(pronto, OFX).json()
    assert (r["importadas"], r["repetidas"], r["saldo_atual"]) == (0, 2, 3957.5)
    painel = pronto.get("/dashboard/?mes=2026-12").json()
    assert painel["total_recebido"] == 3000
    assert painel["transacoes"][1]["descricao"] == "IFOOD *PIZZA & CIA"


def test_importar_csv():
    fatura = "date,title,amount\n2026-12-01,Uber,20.00\n2026-12-01,Uber,20.00\n2026-12-02,Pagamento recebido,-500.00\n"
    linhas = ler_extrato(fatura.encode())
    assert [x["tipo"] for x in linhas] == ["despesa", "despesa"]
    assert linhas[0]["external_id"] != linhas[1]["external_id"]

    conta = "Extrato;;\nData;Histórico;Valor\n01/12/2026;Padaria;-1.234,56\n02/12/2026;Pix;10,00\n;Saldo;99\n"
    linhas = ler_extrato(conta.encode("cp1252"))
    assert [(x["tipo"], x["valor"]) for x in linhas] == [("despesa", 1234.56), ("receita", 10)]

    with pytest.raises(ExtratoInvalido):
        ler_extrato(b"qualquer coisa")


def test_alertas(pronto):
    dia = date.today().replace(day=10)
    linhas = ["Data,Valor,Descrição"]
    linhas += [f"{dia - timedelta(days=i * 2)},-{20 + i},Uber viagem {'abcd'[i]}" for i in range(4)]
    linhas += [f"{dia},-300,Uber aeroporto", f"{dia},-19.90,Streaming", f"{dia},-19.90,Streaming"]
    assert importar(pronto, "\n".join(linhas).encode(), "x.csv").json()["importadas"] == 7
    alertas = pronto.get("/dashboard/").json()["alertas"]
    assert sorted(a["tipo"] for a in alertas) == ["fora_do_padrao", "repetida"]


def test_erros(cliente):
    assert importar(cliente, OFX).status_code == 400
    assert cliente.get("/dashboard/?mes=dezembro").status_code == 400
    assert TestClient(app).get("/dashboard/").status_code == 401
