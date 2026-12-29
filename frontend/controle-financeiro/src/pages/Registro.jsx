import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout";
import { login, register } from "../services/api";

function Registro() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setErro("");
    setEnviando(true);

    try {
      await register(email, password);
      // o login salva os dois tokens que o chat e o dashboard usam
      await login(email, password);
      navigate("/chat");
    } catch (error) {
      setErro(
        error instanceof TypeError ? "Não consegui falar com o servidor." : error.message,
      );
      setEnviando(false);
    }
  }

  return (
    <AuthLayout
      titulo="Seu dinheiro em uma conversa."
      texto="Conte o que gastou, pergunte para onde foi e receba um aviso quando algo sair do padrão."
    >
      <form onSubmit={handleSubmit} className="flex flex-col gap-5">
        <h2 className="text-2xl font-medium tracking-tight">Bora começar?</h2>

        <label className="text-sm text-gray-300">
          E-mail
          <input
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            className="campo"
          />
        </label>

        <label className="text-sm text-gray-300">
          Senha
          <input
            type="password"
            autoComplete="new-password"
            placeholder="Pelo menos 6 caracteres"
            minLength={6}
            maxLength={72}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            className="campo"
          />
        </label>

        {erro && (
          <p role="alert" className="text-sm text-pink-400">
            {erro}
          </p>
        )}

        <button type="submit" disabled={enviando} className="botao mt-2">
          Criar conta
        </button>

        <p className="text-center text-sm text-gray-400">
          Já tem conta?{" "}
          <Link to="/login" className="font-medium text-pink-500 hover:text-pink-400">
            Entre aqui
          </Link>
        </p>
      </form>
    </AuthLayout>
  );
}

export default Registro;
