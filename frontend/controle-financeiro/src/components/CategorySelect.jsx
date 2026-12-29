function CategorySelect({ transacao, categorias, onChange }) {
  return (
    <select
      value={transacao.categoria_id ?? ""}
      onChange={(e) => onChange(Number(e.target.value))}
      aria-label={`Categoria de ${transacao.descricao}`}
      className="min-w-0 max-w-[9rem] cursor-pointer truncate rounded-md bg-transparent text-gray-300 underline decoration-white/20 underline-offset-4 hover:text-white"
    >
      {!transacao.categoria_id && <option value="">Sem categoria</option>}
      {categorias.map((c) => (
        <option key={c.id} value={c.id} className="bg-cartao">
          {c.nome}
        </option>
      ))}
    </select>
  );
}

export default CategorySelect;
