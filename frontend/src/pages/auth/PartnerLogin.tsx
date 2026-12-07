import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Check, Eye, EyeOff, Lock, Search } from "lucide-react";
import { api } from "../../api";
import { BagzinhoAvatar } from "../../components/BagzinhoAvatar";
import { IfoodLogo } from "../../components/IfoodLogo";

export const PartnerLogin: React.FC = () => {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [selectedStore, setSelectedStore] = useState<{
    id: number;
    nome_fantasia: string;
    codigo_parceiro: string;
    cidade: string;
  } | null>(null);
  const [password, setPassword] = useState("••••••••••••");
  const [showPass, setShowPass] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    api
      .demoPresets()
      .then((res) => {
        if (res.presets.length > 0) {
          const first = res.presets[0];
          setSelectedStore({
            id: first.restaurante_id,
            nome_fantasia: first.nome_fantasia,
            codigo_parceiro: first.codigo_parceiro,
            cidade: first.cidade,
          });
          setQuery(`${first.nome_fantasia} (${first.codigo_parceiro})`);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const clean = query.trim();
    if (!clean || (selectedStore && clean.includes(selectedStore.codigo_parceiro))) {
      setSearchResults([]);
      return;
    }
    const timer = setTimeout(() => {
      api
        .listRestaurantes({ search: clean, page: 1, page_size: 5 })
        .then((res) => setSearchResults(res.items))
        .catch(() => {});
    }, 180);
    return () => clearTimeout(timer);
  }, [query, selectedStore]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedStore) {
      setErrorMsg("Selecione uma loja parceira para acessar o portal.");
      return;
    }
    if (!password.trim()) {
      setErrorMsg("Informe sua senha de acesso.");
      return;
    }
    setSubmitting(true);
    setErrorMsg("");
    localStorage.setItem(
      "ifood_partner_session",
      JSON.stringify({
        restauranteId: selectedStore.id,
        codigoParceiro: selectedStore.codigo_parceiro,
        nomeFantasia: selectedStore.nome_fantasia,
        cidade: selectedStore.cidade,
        loggedAt: new Date().toISOString(),
      })
    );
    navigate(`/parceiro?loja=${selectedStore.id}`);
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-white">
      {/* Coluna Esquerda Institucional Vermelho iFood */}
      <div className="relative hidden flex-col justify-between overflow-hidden bg-[#EA1D2C] p-12 text-white lg:col-span-5 lg:flex">
        {/* Curva decorativa sutil inspirada no sorriso */}
        <div
          className="pointer-events-none absolute -bottom-32 -right-32 h-96 w-96 rounded-full border-[40px] border-white/10"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -top-24 -left-24 h-72 w-72 rounded-full bg-white/5"
          aria-hidden="true"
        />

        <div className="relative z-10">
          <Link to="/" className="inline-flex items-center gap-3">
            <IfoodLogo variant="white" className="h-9 w-auto" />
            <span className="h-5 w-px bg-white/30" aria-hidden="true" />
            <span className="font-display text-base font-bold text-white">Portal do Parceiro</span>
          </Link>

          <h1 className="mt-14 font-display text-3xl font-extrabold leading-tight">
            Mais clientes no seu salão, sem bagunçar seu delivery.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-white/90">
            Gerencie a operação presencial do iFood Comer Fora com visibilidade de capacidade, horários inteligentes e ferramentas de retorno.
          </p>

          <ul className="mt-8 space-y-3.5 text-sm font-medium text-white/95">
            <li className="flex items-start gap-2.5">
              <Check className="mt-0.5 h-4 w-4 shrink-0" />
              <span>Ocupação de mesas nos horários de menor movimento</span>
            </li>
            <li className="flex items-start gap-2.5">
              <Check className="mt-0.5 h-4 w-4 shrink-0" />
              <span>Proteção automática da cozinha nos picos de delivery</span>
            </li>
            <li className="flex items-start gap-2.5">
              <Check className="mt-0.5 h-4 w-4 shrink-0" />
              <span>QR Code de mesa e campanhas de retorno com Giftback</span>
            </li>
          </ul>
        </div>

        <p className="relative z-10 text-xs text-white/75">
          iFood Comer Fora · Ambiente exclusivo para estabelecimentos parceiros
        </p>
      </div>

      {/* Coluna Direita Formulário de Acesso */}
      <div className="flex flex-col justify-between px-5 py-6 sm:px-12 lg:col-span-7 lg:px-20 lg:py-12">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Link to="/" className="inline-flex items-center gap-2.5 lg:invisible">
            <IfoodLogo variant="red" className="h-7 w-auto" />
          </Link>
          <Link
            to="/interno/login"
            className="text-xs font-semibold text-[#717171] transition hover:text-[#EA1D2C]"
          >
            É colaborador iFood? Acessar Console Interno
          </Link>
        </div>

        <div className="mx-auto w-full max-w-md py-8">
          <h2 className="font-display text-2xl font-extrabold text-[#1A1A1A]">
            Acesse sua loja
          </h2>
          <p className="mt-1.5 text-sm text-[#717171]">
            Entre com o código, nome ou CNPJ do seu restaurante para gerenciar o Comer Fora.
          </p>

          <form onSubmit={handleSubmit} className="mt-7 space-y-5">
            <div className="relative">
              <label htmlFor="partner-store" className="mb-1.5 block text-xs font-bold text-[#3E3E3E]">
                Estabelecimento ou código da loja
              </label>
              <div className="relative">
                <Search className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-[#717171]" />
                <input
                  id="partner-store"
                  type="text"
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value);
                    setSelectedStore(null);
                  }}
                  placeholder="Digite o nome do restaurante ou código IFD..."
                  className="ifood-input pl-10"
                />
              </div>

              {searchResults.length > 0 && (
                <div className="absolute z-20 mt-1.5 w-full rounded-xl border border-[#EBEBEB] bg-white p-1.5 shadow-xl">
                  {searchResults.map((item) => (
                    <button
                      key={item.restaurante_id}
                      type="button"
                      onClick={() => {
                        setSelectedStore({
                          id: item.restaurante_id,
                          nome_fantasia: item.nome_fantasia,
                          codigo_parceiro: item.codigo_parceiro,
                          cidade: item.cidade,
                        });
                        setQuery(`${item.nome_fantasia} (${item.codigo_parceiro})`);
                        setSearchResults([]);
                      }}
                      className="flex w-full cursor-pointer items-center justify-between rounded-lg px-3 py-2 text-left text-xs hover:bg-[#FEF2F2]"
                    >
                      <span className="font-semibold text-[#1A1A1A]">{item.nome_fantasia}</span>
                      <span className="text-[#717171]">
                        {item.codigo_parceiro} · {item.cidade}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label htmlFor="partner-password" className="text-xs font-bold text-[#3E3E3E]">
                  Senha
                </label>
                <span className="text-xs font-semibold text-[#EA1D2C]">Esqueci minha senha</span>
              </div>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-[#717171]" />
                <input
                  id="partner-password"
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
              <p className="rounded-xl bg-[#FEF2F2] px-3.5 py-2.5 text-xs font-semibold text-[#C81422]">
                {errorMsg}
              </p>
            )}

            <button type="submit" disabled={submitting} className="ifood-btn-primary w-full">
              {submitting ? "Entrando..." : "Continuar para o Portal"}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <div className="mt-6 flex items-center gap-3 rounded-2xl border border-[#F8C5CC] bg-[#FEF2F2]/60 p-4 text-xs">
            <BagzinhoAvatar size="sm" showStatusDot />
            <div className="min-w-0 flex-1">
              <p className="font-bold text-[#1A1A1A]">
                Recebeu convite no WhatsApp e ainda não ativou sua conta?
              </p>
              <Link
                to={selectedStore ? `/diagnostico?loja=${selectedStore.id}` : "/diagnostico"}
                className="mt-0.5 inline-flex items-center gap-1 font-extrabold text-[#C81422] hover:underline"
              >
                Fazer diagnóstico inicial com o Bagzinho
                <ArrowRight className="h-3 w-3" />
              </Link>
            </div>
          </div>
        </div>

        <div className="text-center text-xs text-[#717171]">
          Central de Ajuda ao Parceiro · iFood Brasil
        </div>
      </div>
    </div>
  );
};
