import { ArrowUp, TriangleAlert, Undo2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import avatar from "../assets/image.png";
import CategorySelect from "../components/CategorySelect";
import Header from "../components/Header";
import TransactionItem from "../components/TransactionItem";
import { deleteTransaction, getChatStage, sendMessage, updateCategory } from "../services/api";
import { reais } from "../services/format";

const SUGESTOES = [
  "Quanto gastei este mês?",
  "Qual foi meu maior gasto?",
  "Últimas transações",
  "Ajuda",
];

const ABERTURA = {
  waiting_balance: "Para começar, qual é o seu saldo hoje?",
  waiting_categories: "Quais categorias você quer usar? Separe por vírgula.",
  completed: "Conte um gasto, uma receita ou faça uma pergunta.",
};

const EXEMPLO = {
  waiting_balance: "Ex.: 1500",
  waiting_categories: "Ex.: Mercado, Transporte, Lazer",
};

function Registrada({ msg, onDesfazer, onCategoria }) {
  if (msg.desfeita) {
    return <p className="mt-3 text-sm text-gray-400">Registro desfeito.</p>;
  }
  return (
    <div className="mt-3 rounded-2xl border border-white/10 bg-cartao px-4">
      <TransactionItem transacao={msg.registrada}>
        {msg.categorias_disponiveis.length > 0 && (
          <CategorySelect
            transacao={msg.registrada}
            categorias={msg.categorias_disponiveis}
            onChange={onCategoria}
          />
        )}
      </TransactionItem>
      <div className="flex items-center justify-between gap-3 border-t border-white/10 py-3">
        <span className="text-sm text-gray-400">Saldo atual: {reais(msg.saldo_atual)}</span>
        <button onClick={onDesfazer} className="botao-leve">
          <Undo2 size={14} aria-hidden="true" />
          Desfazer
        </button>
      </div>
    </div>
  );
}

function Categorias({ itens }) {
  const maior = Math.max(...itens.map((i) => i.total));
  return (
    <ul className="mt-3 space-y-3 rounded-2xl border border-white/10 bg-cartao p-4">
      {itens.map((item) => (
        <li key={item.categoria}>
          <div className="flex justify-between gap-4 text-sm">
            <span className="truncate text-gray-300">{item.categoria}</span>
            <span className="tabular-nums">{reais(item.total)}</span>
          </div>
          <div className="mt-1.5 h-1.5 rounded-full bg-balao">
            <div
              className="h-full rounded-full bg-pink-500"
              style={{ width: `${(item.total / maior) * 100}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

function Chat() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([]);
  const [etapa, setEtapa] = useState("completed");
  const [pensando, setPensando] = useState(false);
  const fim = useRef(null);

  useEffect(() => {
    getChatStage()
      .then((data) => data && setEtapa(data.etapa))
      .catch(() => {}); // o erro aparece quando a pessoa enviar a mensagem
  }, []);

  useEffect(() => {
    fim.current?.scrollIntoView({ block: "end" });
  }, [messages, pensando]);

  function alterar(index, mudanca) {
    setMessages((prev) => prev.map((m, i) => (i === index ? { ...m, ...mudanca } : m)));
  }

  async function handleSend(texto) {
    if (!texto.trim() || pensando) return;

    setMessages((prev) => [...prev, { type: "user", mensagem: texto }]);
    setMessage("");
    setPensando(true);

    try {
      const data = await sendMessage(texto);
      if (!data) return; // sessão expirada: já foi para o login
      setMessages((prev) => [...prev, { type: "bot", ...data }]);
      if (etapa !== "completed") {
        const nova = await getChatStage();
        if (nova) setEtapa(nova.etapa);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        { type: "bot", mensagem: "Erro ao conectar com o servidor 😕" },
      ]);
    } finally {
      setPensando(false);
    }
  }

  async function desfazer(index, id) {
    try {
      await deleteTransaction(id);
      alterar(index, { desfeita: true, alerta: null });
    } catch {
      alterar(index, { erro: "Não consegui desfazer. Tente de novo." });
    }
  }

  async function trocarCategoria(index, id, categoriaId) {
    try {
      const registrada = await updateCategory(id, categoriaId);
      if (registrada) alterar(index, { registrada, erro: "" });
    } catch {
      alterar(index, { erro: "Não consegui trocar a categoria. Tente de novo." });
    }
  }

  return (
    <div className="flex h-dvh flex-col">
      <Header />

      <main className="flex-1 overflow-y-auto px-4">
        <div className="mx-auto flex min-h-full max-w-2xl flex-col py-8">
          {messages.length === 0 ? (
            <div className="my-auto text-center">
              <img src={avatar} alt="" className="mx-auto mb-6 h-24 w-24 object-contain" />
              <h1 className="titulo">
                Olá 👋
                <br />O que vamos resolver hoje?
              </h1>
              <p className="mt-5 text-lg tracking-tight text-gray-400">{ABERTURA[etapa]}</p>
              {etapa === "completed" && (
                <div className="mt-8 flex flex-wrap justify-center gap-2">
                  {SUGESTOES.map((s) => (
                    <button key={s} onClick={() => handleSend(s)} className="botao-leve">
                      {s}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-6" aria-live="polite">
              {messages.map((msg, index) =>
                msg.type === "user" ? (
                  <p
                    key={index}
                    className="surgir ml-auto w-fit max-w-[80%] whitespace-pre-line break-words rounded-3xl rounded-br-md bg-pink-500 px-4 py-3 text-black"
                  >
                    {msg.mensagem}
                  </p>
                ) : (
                  <div key={index} className="surgir flex gap-3">
                    <img src={avatar} alt="" className="h-8 w-8 shrink-0 object-contain" />
                    <div className="min-w-0 flex-1 pt-1">
                      <p className="whitespace-pre-line break-words">{msg.mensagem}</p>
                      {msg.registrada && (
                        <Registrada
                          msg={msg}
                          onDesfazer={() => desfazer(index, msg.registrada.id)}
                          onCategoria={(id) => trocarCategoria(index, msg.registrada.id, id)}
                        />
                      )}
                      {msg.transacoes && (
                        <div className="mt-3 divide-y divide-white/10 rounded-2xl border border-white/10 bg-cartao px-4">
                          {msg.transacoes.map((t) => (
                            <TransactionItem key={t.id} transacao={t} />
                          ))}
                        </div>
                      )}
                      {msg.categorias?.length > 0 && <Categorias itens={msg.categorias} />}
                      {msg.alerta && (
                        <p className="mt-3 flex gap-2 text-sm text-gray-300">
                          <TriangleAlert
                            size={18}
                            className="shrink-0 text-pink-500"
                            aria-hidden="true"
                          />
                          {msg.alerta.texto}
                        </p>
                      )}
                      {msg.erro && (
                        <p role="alert" className="mt-3 text-sm text-pink-400">
                          {msg.erro}
                        </p>
                      )}
                    </div>
                  </div>
                ),
              )}
              {pensando && (
                <div className="flex items-center gap-3 text-gray-400">
                  <img src={avatar} alt="" className="h-8 w-8 object-contain" />
                  <span className="motion-safe:animate-pulse">Analisando…</span>
                </div>
              )}
            </div>
          )}
          <div ref={fim} />
        </div>
      </main>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend(message);
        }}
        className="px-4 pb-5"
      >
        <div className="mx-auto flex max-w-2xl items-center gap-2 rounded-full border border-white/15 bg-cartao p-2 pl-6 transition focus-within:border-pink-500">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            aria-label="Mensagem"
            placeholder={EXEMPLO[etapa] ?? "Ex.: mercado 50"}
            className="min-w-0 flex-1 bg-transparent text-white placeholder:text-gray-500 focus:outline-none"
          />
          <button
            type="submit"
            aria-label="Enviar"
            disabled={!message.trim() || pensando}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-pink-500 text-black transition hover:bg-pink-400 disabled:opacity-40"
          >
            <ArrowUp size={18} />
          </button>
        </div>
      </form>
    </div>
  );
}

export default Chat;
