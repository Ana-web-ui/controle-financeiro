import re
import unicodedata

# palavras que aparecem na mensagem ou no extrato -> nomes de categoria que combinam com elas
SUGESTOES = [
    (("ifood", "rappi", "delivery"), ("delivery", "aliment", "comida")),
    (("mercado", "supermercado", "padaria", "restaurante", "lanche", "almoco", "jantar", "hortifruti"),
     ("mercado", "aliment", "comida")),
    (("uber", "99app", "taxi", "onibus", "metro", "gasolina", "combustivel", "posto", "estacionamento"),
     ("transporte", "carro")),
    (("farmacia", "drogaria", "medico", "consulta", "dentista", "academia"), ("saude",)),
    (("aluguel", "condominio", "luz", "energia", "agua", "internet"), ("casa", "moradia", "contas")),
    (("netflix", "spotify", "cinema", "show", "bar"), ("lazer", "assinatura")),
    (("curso", "faculdade", "escola", "livro"), ("educa", "estudo")),
]

PALAVRAS_RECEITA = r"\b(recebi|recebido|recebimento|salario|ganhei|receita|entrou|rendimento|deposito)\b"

PALAVRAS_VAZIAS = {
    "gastei", "paguei", "comprei", "gasto", "despesa", "reais", "real", "conto", "contos", "r",
    "no", "na", "nos", "nas", "de", "do", "da", "em", "com", "o", "a", "um", "uma", "por", "pra", "para", "hoje",
}

NUMERO = r"(?:\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?!\d)"


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para comparar textos."""
    sem_acento = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in sem_acento if not unicodedata.combining(c)).lower().strip()


def para_numero(texto: str) -> float:
    """Entende 1.234,56 (Brasil), 1,234.56 e 1234.56."""
    limpo = re.sub(r"[^\d.,-]", "", texto)
    if "," in limpo and "." in limpo:
        if limpo.rfind(",") > limpo.rfind("."):
            limpo = limpo.replace(".", "").replace(",", ".")
        else:
            limpo = limpo.replace(",", "")
    elif "," in limpo:
        limpo = limpo.replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", limpo):
        limpo = limpo.replace(".", "")
    return float(limpo)


def extrair_valor(texto: str):
    """Acha o valor da mensagem. Um número com R$ na frente tem prioridade."""
    texto = normalizar(texto)
    achado = (
        re.search(rf"r\$\s*({NUMERO})(\s*mil\b)?", texto)
        or re.search(rf"(?<![\d.,])({NUMERO})(\s*mil\b)?", texto)
    )
    if not achado:
        return None
    return round(para_numero(achado.group(1)) * (1000 if achado.group(2) else 1), 2)


def chave_descricao(descricao: str) -> str:
    """O que sobra da descrição sem números e palavras comuns: 'gastei 50 no mercado' -> 'mercado'."""
    palavras = re.findall(r"[a-z]+", normalizar(descricao))
    return " ".join(p for p in palavras if p not in PALAVRAS_VAZIAS)


def parse_message(message: str):
    receita = re.search(PALAVRAS_RECEITA, normalizar(message))
    return {
        "valor": extrair_valor(message),
        "tipo": "receita" if receita else "despesa",
        "descricao": message.strip(),
    }


class Categorizador:
    """Escolhe a categoria de um gasto e aprende com o que a pessoa já corrigiu."""

    def __init__(self, categorias, transacoes):
        self.categorias = [(normalizar(c.name), c) for c in categorias]
        # a mais recente vence, porque as transações vêm em ordem de criação
        self.aprendidas = {
            chave_descricao(t.description): t.category_id
            for t in transacoes
            if t.category_id and t.kind == "despesa"
        }
        self.aprendidas.pop("", None)

    def citada(self, texto: str):
        """A categoria escrita no texto, se houver."""
        texto = normalizar(texto)
        return next(
            (c for nome, c in self.categorias if re.search(rf"\b{re.escape(nome)}\b", texto)), None
        )

    def escolher(self, descricao: str):
        """Devolve o id da categoria, ou None."""
        aprendida = self.aprendidas.get(chave_descricao(descricao))
        if aprendida:
            return aprendida

        citada = self.citada(descricao)
        if citada:
            return citada.id

        texto = normalizar(descricao)
        for palavras, nomes in SUGESTOES:
            if any(re.search(rf"\b{p}\b", texto) for p in palavras):
                for parte in nomes:
                    for nome, categoria in self.categorias:
                        if parte in nome:
                            return categoria.id

        return next((c.id for nome, c in self.categorias if nome in ("outros", "outro")), None)
