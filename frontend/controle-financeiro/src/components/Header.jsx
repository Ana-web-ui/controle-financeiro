import { FileUp, LayoutDashboard, LogOut, MessageCircle } from "lucide-react";
import { NavLink } from "react-router-dom";
import avatar from "../assets/image.png";
import { logout } from "../services/api";

const LINKS = [
  { para: "/chat", nome: "Chat", Icone: MessageCircle },
  { para: "/dashboard", nome: "Painel", Icone: LayoutDashboard },
  { para: "/extrato", nome: "Extrato", Icone: FileUp },
];

function Header() {
  return (
    <header className="sticky top-0 z-20 px-4 pt-4">
      <div className="mx-auto flex max-w-5xl items-center justify-center rounded-full border border-white/10 bg-fundo/80 px-4 py-2 backdrop-blur-md sm:justify-between">
        <div className="flex items-center gap-3">
          <img src={avatar} alt="" className="hidden h-9 w-9 object-contain sm:block" />
          <span className="hidden font-medium tracking-tight sm:block">Controle Financeiro</span>
        </div>

        <nav className="flex items-center gap-1">
          {LINKS.map(({ para, nome, Icone }) => (
            <NavLink
              key={para}
              to={para}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-full px-3 py-2 text-sm transition ${
                  isActive ? "bg-pink-500 text-black" : "text-gray-300 hover:text-white"
                }`
              }
            >
              <Icone size={16} aria-hidden="true" />
              {nome}
            </NavLink>
          ))}
          <button
            onClick={logout}
            aria-label="Sair"
            title="Sair"
            className="rounded-full p-2 text-gray-400 transition hover:text-white"
          >
            <LogOut size={16} />
          </button>
        </nav>
      </div>
    </header>
  );
}

export default Header;
