import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout";
import { login } from "../services/api";

function Login() {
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
      titulo="Olá! Bem-vindo de volta."
      texto="Entre para registrar seus gastos e ver como está o seu mês."
    >
      <form onSubmit={handleSubmit} className="flex flex-col gap-5">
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
            autoComplete="current-password"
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
          Entrar
        </button>

        <p className="text-center text-sm text-gray-400">
          Não tem conta?{" "}
          <Link to="/" className="font-medium text-pink-500 hover:text-pink-400">
            Crie uma aqui
          </Link>
        </p>
      </form>
    </AuthLayout>
  );
}

export default Login;
