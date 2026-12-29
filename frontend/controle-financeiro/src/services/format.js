const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

export function reais(valor) {
  return moeda.format(valor ?? 0);
}

// As datas chegam como AAAA-MM-DD. O horário evita que o fuso mude o dia.
export function dataCurta(iso) {
  return new Date(`${iso}T12:00:00`)
    .toLocaleDateString("pt-BR", { day: "2-digit", month: "short" })
    .replace(".", "");
}

export function nomeDoMes(mes) {
  const nome = new Date(`${mes}-01T12:00:00`).toLocaleDateString("pt-BR", {
    month: "long",
    year: "numeric",
  });
  return nome[0].toUpperCase() + nome.slice(1);
}

export function somarMes(mes, quantidade) {
  const [ano, numero] = mes.split("-").map(Number);
  const data = new Date(ano, numero - 1 + quantidade, 1);
  return `${data.getFullYear()}-${String(data.getMonth() + 1).padStart(2, "0")}`;
}
