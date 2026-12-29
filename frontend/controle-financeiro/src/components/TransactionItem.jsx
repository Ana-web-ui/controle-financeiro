import { ArrowDownLeft, ArrowUpRight } from "lucide-react";
import { dataCurta, reais } from "../services/format";

// "children" recebe as ações da linha, como trocar a categoria ou apagar
function TransactionItem({ transacao, children }) {
  const receita = transacao.tipo === "receita";
  const Icone = receita ? ArrowDownLeft : ArrowUpRight;

  return (
    <div className="flex items-center gap-3 py-3">
      <div
        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-balao ${
          receita ? "text-ciano" : "text-pink-500"
        }`}
      >
        <Icone size={18} aria-hidden="true" />
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex justify-between gap-3">
          <p className="truncate">{transacao.descricao}</p>
          <p className="shrink-0 tabular-nums">
            {receita ? "+ " : "− "}
            {reais(transacao.valor)}
          </p>
        </div>
        <div className="flex justify-between gap-3 text-sm text-gray-400">
          {children || <span className="truncate">{transacao.categoria}</span>}
          <span className="shrink-0">{dataCurta(transacao.data)}</span>
        </div>
      </div>
    </div>
  );
}

export default TransactionItem;
