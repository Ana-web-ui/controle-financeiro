import { FileUp } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import Header from "../components/Header";
import { importStatement } from "../services/api";
import { reais } from "../services/format";

function plural(n, um, varios) {
  return `${n} ${n === 1 ? um : varios}`;
}

function Extrato() {
  const [resultado, setResultado] = useState(null);
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [arrastando, setArrastando] = useState(false);

  async function enviar(arquivo) {
    if (!arquivo || enviando) return;
    setErro("");
    setResultado(null);
    setEnviando(true);
    try {
      setResultado(await importStatement(arquivo));
    } catch (error) {
      setErro(error instanceof TypeError ? "Não consegui falar com o servidor." : error.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <>
      <Header />
      <main className="mx-auto max-w-2xl px-4 py-12">
        <h1 className="titulo">Traga o extrato do seu banco.</h1>
        <p className="mt-5 text-lg tracking-tight text-gray-400">
          Baixe o extrato ou a fatura no aplicativo do banco, em OFX ou CSV, e envie aqui. Nenhuma
          senha é pedida.
        </p>

        <label
          onDragOver={(e) => {
            e.preventDefault();
            setArrastando(true);
          }}
          onDragLeave={() => setArrastando(false)}
          onDrop={(e) => {
            e.preventDefault();
            setArrastando(false);
            enviar(e.dataTransfer.files[0]);
          }}
          className={`mt-8 flex cursor-pointer flex-col items-center gap-4 rounded-3xl border border-dashed bg-cartao px-6 py-14 text-center transition focus-within:border-pink-500 hover:border-pink-500 ${
            arrastando ? "border-pink-500" : "border-white/20"
          }`}
        >
          <FileUp size={32} className="text-pink-500" aria-hidden="true" />
          <span>{enviando ? "Lendo o extrato…" : "Arraste o arquivo ou clique para escolher"}</span>
          <input
            type="file"
            accept=".ofx,.csv"
            disabled={enviando}
            onChange={(e) => {
              enviar(e.target.files[0]);
              e.target.value = ""; // permite escolher o mesmo arquivo de novo
            }}
            className="sr-only"
          />
        </label>

        {erro && (
          <p role="alert" className="mt-6 text-pink-400">
            {erro}
          </p>
        )}

        {resultado && (
          <section className="cartao surgir mt-6" aria-live="polite">
            <h2 className="text-2xl font-medium tracking-tight">
              {plural(resultado.importadas, "transação importada", "transações importadas")}
            </h2>
            <div className="mt-3 space-y-2 text-gray-400">
              {resultado.repetidas > 0 && (
                <p>
                  {plural(resultado.repetidas, "já estava aqui e foi ignorada", "já estavam aqui e foram ignoradas")}.
                </p>
              )}
              {resultado.sem_categoria > 0 && (
                <p>
                  {plural(resultado.sem_categoria, "gasto ficou", "gastos ficaram")} sem categoria.
                  Escolha no painel, e os próximos iguais já entram certos.
                </p>
              )}
              <p>
                Saldo atual: {reais(resultado.saldo_atual)}. Se não bater com o do banco, escreva no
                chat, por exemplo, “meu saldo é 900”.
              </p>
            </div>
            <Link to={`/dashboard?mes=${resultado.mes_mais_recente}`} className="botao mt-6">
              Ver no painel
            </Link>
          </section>
        )}
      </main>
    </>
  );
}

export default Extrato;
