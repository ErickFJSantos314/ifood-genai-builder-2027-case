import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Eye, EyeOff, Lock, Mail, ShieldCheck } from "lucide-react";
import { IfoodLogo } from "../../components/IfoodLogo";

export const InternalLogin: React.FC = () => {
  const navigate = useNavigate();
  const [email, setEmail] = useState("marina.silva@ifood.com.br");
  const [password, setPassword] = useState("••••••••••••");
  const [showPass, setShowPass] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail.includes("@")) {
      setErrorMsg("Informe um e-mail corporativo válido.");
      return;
    }
    if (!password.trim()) {
      setErrorMsg("Informe sua senha corporativa.");
      return;
    }
    const isMarianaOrMarina =
      cleanEmail.startsWith("marina.") || cleanEmail.startsWith("mariana.");
    localStorage.setItem(
      "ifood_internal_session",
      JSON.stringify({
        email: email.trim(),
        nome: isMarianaOrMarina ? "Marina Silva" : email.split("@")[0],
        cargo: "Expansão · Sul/Sudeste",
        loggedAt: new Date().toISOString(),
      })
    );
    navigate("/interno");
  };

  return (
    <div className="min-h-screen bg-[#141416] flex flex-col justify-between px-4 py-6 sm:px-6 sm:py-8">
      <div className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-3">
        <Link to="/" className="inline-flex items-center gap-3">
          <IfoodLogo variant="white" className="h-8 w-auto" />
          <span className="h-5 w-px bg-white/20" aria-hidden="true" />
          <span className="text-sm font-semibold text-zinc-300">Corporativo</span>
        </Link>
        <Link
          to="/parceiro/login"
          className="text-xs font-semibold text-zinc-400 transition hover:text-white"
        >
          Acessar Portal do Parceiro
        </Link>
      </div>

      <div className="mx-auto w-full max-w-md rounded-2xl border border-zinc-800 bg-white p-6 sm:p-8 shadow-2xl">
        <div className="flex items-center justify-between">
          <IfoodLogo variant="red" className="h-8 w-auto" />
          <span className="inline-flex items-center gap-1 rounded-full bg-zinc-100 px-2.5 py-1 text-[11px] font-bold text-[#3E3E3E]">
            <ShieldCheck className="h-3.5 w-3.5 text-[#EA1D2C]" />
            SSO Foodlover
          </span>
        </div>

        <h1 className="mt-6 font-display text-2xl font-extrabold text-[#1A1A1A]">
          Console de Expansão Comer Fora
        </h1>
        <p className="mt-1.5 text-sm text-[#717171]">
          Autenticação corporativa para gestão de praças, atendimento WhatsApp e funil comercial.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="corp-email" className="mb-1.5 block text-xs font-bold text-[#3E3E3E]">
              E-mail corporativo (@ifood.com.br)
            </label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-[#717171]" />
              <input
                id="corp-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="ifood-input pl-10"
              />
            </div>
          </div>

          <div>
            <label htmlFor="corp-pass" className="mb-1.5 block text-xs font-bold text-[#3E3E3E]">
              Senha de rede
            </label>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-[#717171]" />
              <input
                id="corp-pass"
                type={showPass ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="ifood-input pl-10 pr-10"
              />
              <button
                type="button"
                onClick={() => setShowPass((v) => !v)}
                aria-label={showPass ? "Ocultar senha" : "Mostrar senha"}
                className="absolute right-3 top-3 cursor-pointer text-[#717171] hover:text-[#1A1A1A]"
              >
                {showPass ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          {errorMsg && (
            <p className="rounded-xl bg-[#FEF2F2] px-3.5 py-2 text-xs font-semibold text-[#C81422]">
              {errorMsg}
            </p>
          )}

          <button type="submit" className="ifood-btn-primary w-full">
            Entrar no Console Interno
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>
      </div>

      <p className="text-center text-xs text-zinc-500">
        Acesso restrito a colaboradores autorizados · iFood Expansão & CRM
      </p>
    </div>
  );
};
