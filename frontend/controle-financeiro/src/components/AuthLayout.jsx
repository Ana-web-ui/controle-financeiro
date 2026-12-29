import avatar from "../assets/image.png";

function AuthLayout({ titulo, texto, children }) {
  return (
    <main className="mx-auto grid min-h-screen max-w-5xl items-center gap-10 px-6 py-12 md:grid-cols-2 md:gap-16">
      <div>
        <img src={avatar} alt="" className="mb-8 h-20 w-20 object-contain" />
        <h1 className="titulo">{titulo}</h1>
        <p className="mt-5 max-w-sm text-lg tracking-tight text-gray-400">{texto}</p>
      </div>
      <div className="cartao w-full">{children}</div>
    </main>
  );
}

export default AuthLayout;
