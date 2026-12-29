import { BrowserRouter, Routes, Route } from "react-router-dom";
import Login from "./pages/Login";
import Registro from "./pages/Registro"
import Chat from "./pages/Chat"
import Dashboard from "./pages/Dashboard"
import Extrato from "./pages/Extrato"
import './index.css'

function App() {
   return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/chat" element={<Chat />} />
        <Route path="/" element={<Registro/>} />
        <Route path="/dashboard" element={<Dashboard/>} />
        <Route path="/extrato" element={<Extrato/>} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
