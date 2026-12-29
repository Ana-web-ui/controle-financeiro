import { ChevronLeft, ChevronRight, Trash2, TriangleAlert } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  Cell,
  LabelList,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import CategorySelect from "../components/CategorySelect";
import Header from "../components/Header";
import TransactionItem from "../components/TransactionItem";
import { deleteTransaction, getDashboard, updateCategory } from "../services/api";
import { nomeDoMes, reais, somarMes } from "../services/format";

const CORES = ["#F715AB", "#34EDF3", "#9201CB", "#0313A6"];
const COR_OUTRAS = "#6b7280";
const LINHAS_INICIAIS = 8;

const DICA = {
  contentStyle: {
    backgroundColor: "#0b0b15",
    border: "1px solid rgba(255,255,255,0.15)",
    borderRadius: "12px",
  },
  itemStyle: { color: "#fff" },
  labelStyle: { color: "#9ca3af" },
};

// As quatro maiores ganham cor própria, e o resto vira uma fatia só
function agrupar(gastos) {
  const fatias = gastos.slice(0, CORES.length).map((g, i) => ({ ...g, cor: CORES[i] }));
  const resto = gastos.slice(CORES.length);
  if (resto.length === 1) return [...fatias, { ...resto[0], cor: COR_OUTRAS }];
  if (resto.length > 1) {
    fatias.push({
      categoria: "Demais categorias",
      total: resto.reduce((soma, g) => soma + g.total, 0),
      cor: COR_OUTRAS,
    });
  }
  return fatias;
}

function Limite({ gasto, limite }) {
  if (!limite) {
    return (
      <div className="cartao">
        <p className="text-sm text-gray-400">Limite do mês</p>
        <p className="mt-2 text-gray-300">
          Escreva “limite 1500” no{" "}
          <Link to="/chat" className="text-pink-500 hover:text-pink-400">
            chat
          </Link>{" "}
          para criar.
        </p>
      </div>
    );
  }
  const parte = Math.round((gasto / limite) * 100);
  return (
    <div className="cartao">
      <p className="text-sm text-gray-400">Limite do mês</p>
      <p className="mt-2 text-2xl font-medium tracking-tight">{parte}% usado</p>
      <div className="mt-3 h-2 rounded-full bg-balao">
        <div
          className="h-full rounded-full bg-pink-500"
          style={{ width: `${Math.min(parte, 100)}%` }}
        />
      </div>
      <p className="mt-2 text-sm text-gray-400">de {reais(limite)}</p>
    </div>
  );
}

function Numero({ titulo, valor }) {
  return (
    <div className="cartao">
      <p className="text-sm text-gray-400">{titulo}</p>
      <p className="mt-2 text-2xl font-medium tracking-tight">{reais(valor)}</p>
    </div>
  );
}

function PorCategoria({ gastos, total }) {
  const [tipo, setTipo] = useState("pizza");
  const fatias = agrupar(gastos);

  return (
    <section className="cartao">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg font-medium tracking-tight">Por categoria</h2>
        <div className="flex gap-1 rounded-full border border-white/10 p-1">
          {["pizza", "barras"].map((t) => (
            <button
              key={t}
              onClick={() => setTipo(t)}
              aria-pressed={tipo === t}
              className={`rounded-full px-3 py-1 text-sm capitalize transition ${
                tipo === t ? "bg-pink-500 text-black" : "text-gray-300 hover:text-white"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      {gastos.length === 0 ? (
        <p className="py-16 text-center text-gray-400">Nenhum gasto neste mês.</p>
      ) : tipo === "pizza" ? (
        <>
          <div className="relative mt-4 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={fatias}
                  dataKey="total"
                  nameKey="categoria"
                  innerRadius={74}
                  outerRadius={100}
                  paddingAngle={fatias.length > 1 ? 3 : 0}
                  stroke="rgba(255,255,255,0.45)"
                >
                  {fatias.map((f) => (
                    <Cell key={f.categoria} fill={f.cor} />
                  ))}
                </Pie>
                <Tooltip {...DICA} formatter={(valor, nome) => [reais(valor), nome]} />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-sm text-gray-400">Total</span>
              <span className="text-lg font-medium tracking-tight">{reais(total)}</span>
            </div>
          </div>
          <ul className="mt-4 space-y-2 text-sm">
            {fatias.map((f) => (
              <li key={f.categoria} className="flex items-center gap-3">
                <span
                  className="h-3 w-3 shrink-0 rounded-full border border-white/40"
                  style={{ backgroundColor: f.cor }}
                />
                <span className="min-w-0 flex-1 truncate text-gray-300">{f.categoria}</span>
                <span className="text-gray-400">{Math.round((f.total / total) * 100)}%</span>
                <span className="tabular-nums">{reais(f.total)}</span>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <ul className="mt-6 space-y-4 text-sm">
          {gastos.map((g) => (
            <li key={g.categoria}>
              <div className="flex justify-between gap-4">
                <span className="truncate text-gray-300">{g.categoria}</span>
                <span className="tabular-nums">{reais(g.total)}</span>
              </div>
              <div className="mt-2 h-2.5 rounded-full bg-balao">
                <div
                  className="h-full rounded-full bg-pink-500"
                  style={{ width: `${(g.total / gastos[0].total) * 100}%` }}
                />
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function PorSemana({ semanas }) {
  return (
    <section className="cartao flex flex-col">
      <h2 className="text-lg font-medium tracking-tight">Por semana</h2>
      <div className="mt-4 h-72 grow basis-72">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={semanas} margin={{ top: 24, right: 0, bottom: 0, left: 0 }}>
            <XAxis dataKey="semana" stroke="#9ca3af" tickLine={false} axisLine={false} fontSize={13} />
            <YAxis hide domain={[0, "dataMax"]} />
            <Tooltip
              {...DICA}
              cursor={{ fill: "rgba(255,255,255,0.04)" }}
              formatter={(valor) => [reais(valor), "Gastos"]}
            />
            <Bar dataKey="total" fill="#F715AB" radius={[8, 8, 0, 0]} maxBarSize={44}>
              <LabelList
                dataKey="total"
                position="top"
                fill="#d1d5db"
                fontSize={12}
                formatter={(v) => (v ? `R$\u00a0${Math.round(v).toLocaleString("pt-BR")}` : "")}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}

function Transacoes({ dados, onCategoria, onApagar }) {
  const [todas, setTodas] = useState(false);
  const [confirmando, setConfirmando] = useState(null);
  const lista = todas ? dados.transacoes : dados.transacoes.slice(0, LINHAS_INICIAIS);

  return (
    <section className="cartao">
      <h2 className="text-lg font-medium tracking-tight">Transações</h2>
      {lista.length === 0 ? (
        <p className="py-8 text-center text-gray-400">
          Nada por aqui neste mês. Conte um gasto no{" "}
          <Link to="/chat" className="text-pink-500">
            chat
          </Link>{" "}
          ou{" "}
          <Link to="/extrato" className="text-pink-500">
            importe um extrato
          </Link>
          .
        </p>
      ) : (
        <ul className="mt-2 divide-y divide-white/10">
          {lista.map((t) => (
            <li key={t.id} className="flex items-center gap-2">
              <div className="min-w-0 flex-1">
                <TransactionItem transacao={t}>
                  {t.tipo === "despesa" && (
                    <CategorySelect
                      transacao={t}
                      categorias={dados.categorias}
                      onChange={(id) => onCategoria(t.id, id)}
                    />
                  )}
                </TransactionItem>
              </div>
              {confirmando === t.id ? (
                <button
                  autoFocus
                  onClick={() => onApagar(t.id)}
                  onBlur={() => setConfirmando(null)}
                  className="rounded-full bg-pink-500 px-3 py-1 text-sm text-black"
                >
                  Apagar?
                </button>
              ) : (
                <button
                  onClick={() => setConfirmando(t.id)}
                  aria-label={`Apagar ${t.descricao}`}
                  className="rounded-full p-2 text-gray-500 transition hover:text-pink-500"
                >
                  <Trash2 size={16} />
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      {dados.transacoes.length > LINHAS_INICIAIS && (
        <button onClick={() => setTodas(!todas)} className="botao-leve mt-4">
          {todas ? "Mostrar menos" : `Ver todas as ${dados.transacoes.length}`}
        </button>
      )}
    </section>
  );
}

function Dashboard() {
  const [params, setParams] = useSearchParams();
  const mes = params.get("mes");
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState("");

  const carregar = useCallback(async () => {
    try {
      const data = await getDashboard(mes);
      if (!data) return; // sessão expirada: já foi para o login
      setDados(data);
      setErro("");
    } catch {
      setErro("Não consegui carregar o painel. Tente de novo.");
    }
  }, [mes]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  async function executar(acao) {
    try {
      await acao();
      await carregar();
    } catch (error) {
      setErro(error.message);
    }
  }

  return (
    <>
      <Header />
      <main className="mx-auto max-w-5xl space-y-4 px-4 py-10">
        {erro && (
          <p role="alert" className="text-pink-400">
            {erro}
          </p>
        )}

        {dados && (
          <>
            <div className="flex flex-wrap items-end justify-between gap-6 pb-4">
              <div>
                <p className="text-gray-400">Saldo atual</p>
                <h1 className="titulo mt-2">{reais(dados.saldo_atual)}</h1>
                <p className="mt-3 text-sm text-gray-400">
                  Saldo inicial: {reais(dados.saldo_inicial)}
                </p>
              </div>
              <div className="flex items-center gap-1 rounded-full border border-white/10 p-1">
                <button
                  aria-label="Mês anterior"
                  onClick={() => setParams({ mes: somarMes(dados.mes, -1) })}
                  className="rounded-full p-2 text-gray-300 hover:text-white"
                >
                  <ChevronLeft size={18} />
                </button>
                <span className="min-w-[9.5rem] text-center text-sm">{nomeDoMes(dados.mes)}</span>
                <button
                  aria-label="Próximo mês"
                  onClick={() => setParams({ mes: somarMes(dados.mes, 1) })}
                  className="rounded-full p-2 text-gray-300 hover:text-white"
                >
                  <ChevronRight size={18} />
                </button>
              </div>
            </div>

            {!dados.configurado && (
              <p className="cartao text-gray-300">
                Sua conta ainda não está pronta.{" "}
                <Link to="/chat" className="text-pink-500">
                  Informe o saldo e as categorias no chat
                </Link>
                .
              </p>
            )}

            {dados.alertas.length > 0 && (
              <section aria-label="Alertas" className="grid gap-3 sm:grid-cols-2">
                {dados.alertas.map((a, i) => (
                  <div
                    key={i}
                    className={`flex gap-3 rounded-3xl border bg-cartao p-5 ${
                      a.nivel === "critico" ? "border-pink-500" : "border-pink-500/30"
                    }`}
                  >
                    <TriangleAlert size={20} className="shrink-0 text-pink-500" aria-hidden="true" />
                    <div className="min-w-0">
                      <h2 className="font-medium">{a.titulo}</h2>
                      <p className="mt-1 break-words text-sm text-gray-400">{a.texto}</p>
                    </div>
                  </div>
                ))}
              </section>
            )}

            <div className="grid gap-4 sm:grid-cols-3">
              <Numero titulo="Gastos do mês" valor={dados.total_gasto} />
              <Numero titulo="Receitas do mês" valor={dados.total_recebido} />
              <Limite gasto={dados.total_gasto} limite={dados.limite_mensal} />
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <PorCategoria gastos={dados.gastos_por_categoria} total={dados.total_gasto} />
              <PorSemana semanas={dados.gastos_por_semana} />
            </div>

            <Transacoes
              key={dados.mes}
              dados={dados}
              onCategoria={(id, categoria) => executar(() => updateCategory(id, categoria))}
              onApagar={(id) => executar(() => deleteTransaction(id))}
            />
          </>
        )}
      </main>
    </>
  );
}

export default Dashboard;
