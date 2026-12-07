import React, { useEffect, useState } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  CalendarClock,
  Check,
  CheckCircle2,
  ChevronDown,
  ClipboardCheck,
  ClipboardCopy,
  Flame,
  Gift,
  Home,
  Loader2,
  LogOut,
  Menu,
  QrCode,
  RefreshCw,
  Save,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Store,
  TrendingUp,
  X,
} from "lucide-react";
import { api, DemoPreset } from "../../api";
import { BagzinhoAvatar } from "../../components/BagzinhoAvatar";
import { BagzinhoMultimodalChat } from "../../components/BagzinhoMultimodalChat";
import { IfoodLogo } from "../../components/IfoodLogo";
import { PartnerImplementationPlanTab } from "../../components/PartnerImplementationPlanTab";
import { ElegibilidadeLabel, OperacaoLabel } from "../../components/StatusBadges";
import { ToastBanner, ToastMessage } from "../../components/ToastBanner";

type SectionKey = "overview" | "capacity" | "plan" | "marketing" | "consultant";

/** QR Code vetorial estilizado para preview de display de mesa */
const MesaQrSvg: React.FC = () => (
  <svg viewBox="0 0 100 100" className="h-28 w-28 text-[#1A1A1A]" aria-hidden="true">
    <rect width="100" height="100" rx="8" fill="#FFFFFF" />
    {/* Cantos fiduciais */}
    <path d="M10 10h24v24H10V10zm5 5v14h14V15H15zm4 4h6v6h-6v-6z" fill="currentColor" />
    <path d="M66 10h24v24H66V10zm5 5v14h14V15H71zm4 4h6v6h-6v-6z" fill="currentColor" />
    <path d="M10 66h24v24H10V66zm5 5v14h14V71H15zm4 4h6v6h-6v-6z" fill="currentColor" />
    {/* Módulos de dados */}
    <rect x="40" y="12" width="6" height="6" fill="currentColor" />
    <rect x="52" y="12" width="8" height="6" fill="currentColor" />
    <rect x="42" y="22" width="12" height="6" fill="currentColor" />
    <rect x="12" y="42" width="10" height="6" fill="currentColor" />
    <rect x="28" y="42" width="18" height="6" fill="currentColor" />
    <rect x="54" y="40" width="12" height="10" fill="currentColor" />
    <rect x="74" y="42" width="14" height="6" fill="currentColor" />
    <rect x="14" y="54" width="14" height="6" fill="currentColor" />
    <rect x="38" y="54" width="8" height="12" fill="currentColor" />
    <rect x="64" y="56" width="10" height="8" fill="currentColor" />
    <rect x="80" y="54" width="10" height="10" fill="currentColor" />
    <rect x="42" y="72" width="14" height="6" fill="currentColor" />
    <rect x="64" y="70" width="10" height="10" fill="currentColor" />
    <rect x="80" y="70" width="10" height="6" fill="currentColor" />
    <rect x="42" y="84" width="10" height="6" fill="currentColor" />
    <rect x="60" y="84" width="16" height="6" fill="currentColor" />
    <rect x="82" y="82" width="8" height="8" fill="#EA1D2C" />
  </svg>
);

export const PartnerPortalLayout: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const sessionRaw = localStorage.getItem("ifood_partner_session");
  const session = sessionRaw ? JSON.parse(sessionRaw) : null;
  const lojaParam = searchParams.get("loja");
  const modoParam = searchParams.get("modo");
  const activeStoreId = lojaParam ? Number(lojaParam) : session?.restauranteId || null;

  const [section, setSection] = useState<SectionKey>("overview");
  const [bagzinhoContextQuestion, setBagzinhoContextQuestion] = useState<string | null>(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [storeSwitcherOpen, setStoreSwitcherOpen] = useState(false);
  const [groupStores, setGroupStores] = useState<DemoPreset[]>([]);
  const [storeSearch, setStoreSearch] = useState("");
  const [storeSearchResults, setStoreSearchResults] = useState<any[]>([]);

  const [detail, setDetail] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<ToastMessage | null>(null);

  // Planejador de Capacidade
  const [capPct, setCapPct] = useState(35);
  const [protegerPico, setProtegerPico] = useState(true);
  const [metaConv, setMetaConv] = useState(12);
  const [simResult, setSimResult] = useState<any>(null);
  const [savingPlan, setSavingPlan] = useState(false);
  const [copiedCopy, setCopiedCopy] = useState(false);

  const notify = (text: string, type: "success" | "error" = "success") => {
    const id = Date.now();
    setToast({ id, text, type });
    setTimeout(() => setToast((c) => (c?.id === id ? null : c)), 4000);
  };

  useEffect(() => {
    api
      .demoPresets()
      .then((res) => setGroupStores(res.presets))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!storeSearch.trim()) {
      setStoreSearchResults([]);
      return;
    }
    const timer = setTimeout(() => {
      api
        .listRestaurantes({ search: storeSearch, page: 1, page_size: 5 })
        .then((res) => setStoreSearchResults(res.items))
        .catch(() => {});
    }, 180);
    return () => clearTimeout(timer);
  }, [storeSearch]);

  const loadStore = async (id: number) => {
    setLoading(true);
    try {
      const res = await api.getRestaurante(id);
      setDetail(res);
      if (res.restaurante) {
        localStorage.setItem(
          "ifood_partner_session",
          JSON.stringify({
            restauranteId: id,
            nomeFantasia: res.restaurante.nome_fantasia,
            codigoParceiro: res.restaurante.codigo_parceiro,
            cidade: res.restaurante.cidade,
            loggedAt: new Date().toISOString(),
          })
        );
      }
      const savedSim = res.restaurante?.plano_operacao?.simulacao_parametros;
      if (savedSim && typeof savedSim.capacidade_alocada_pct === "number") {
        setCapPct(savedSim.capacidade_alocada_pct);
        setProtegerPico(Boolean(savedSim.proteger_pico_delivery));
        setMetaConv(Number(savedSim.meta_conversao_recorrentes_pct || 12));
        setSimResult(savedSim.resultado_projecao || res.simulacao_padrao);
      } else {
        setCapPct(res.eligibility?.status_elegibilidade === "pronto_gradual_vales" ? 25 : 40);
        setProtegerPico(res.eligibility?.risco_canibalizacao !== "baixo");
        setMetaConv(12);
        setSimResult(res.simulacao_padrao);
      }
    } catch (err: any) {
      notify(err.message || "Erro ao carregar dados da loja.", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (activeStoreId) {
      loadStore(activeStoreId);
    }
  }, [activeStoreId]);

  if (modoParam === "bagzinho" || modoParam === "formulario") {
    return (
      <Navigate
        to={`/diagnostico${activeStoreId ? `?loja=${activeStoreId}` : ""}`}
        replace
      />
    );
  }

  if (!activeStoreId) {
    return <Navigate to="/parceiro/login" replace />;
  }

  const switchStore = (id: number, nome?: string, codigo?: string, cidade?: string) => {
    localStorage.setItem(
      "ifood_partner_session",
      JSON.stringify({
        restauranteId: id,
        nomeFantasia: nome || rest?.nome_fantasia,
        codigoParceiro: codigo || rest?.codigo_parceiro,
        cidade: cidade || rest?.cidade,
        loggedAt: new Date().toISOString(),
      })
    );
    setSearchParams({ loja: String(id) });
    setStoreSwitcherOpen(false);
    setStoreSearch("");
  };

  const runLiveSimulation = async (nextCap: number, nextProt: boolean, nextMeta: number) => {
    try {
      const sim = await api.simulate(activeStoreId, {
        capacidade_alocada_pct: nextCap,
        proteger_pico_delivery: nextProt,
        meta_conversao_recorrentes_pct: nextMeta,
      });
      setSimResult(sim);
    } catch {
      // ignore while sliding
    }
  };

  const handleSavePlan = async (checklistUpdates?: Record<string, boolean>, regenerate = false) => {
    setSavingPlan(true);
    try {
      const saved = await api.savePlan(activeStoreId, {
        capacidade_alocada_pct: capPct,
        proteger_pico_delivery: protegerPico,
        meta_conversao_recorrentes_pct: metaConv,
        checklist_updates: checklistUpdates,
        use_ai: true,
      });
      setDetail((prev: any) =>
        prev
          ? {
              ...prev,
              restaurante: { ...prev.restaurante, plano_operacao: saved },
            }
          : prev
      );
      if (regenerate) {
        const src = saved?.playbook_ativo?.fonte_geracao;
        notify(
          src === "gemini_ai"
            ? "Roteiro personalizado atualizado com IA mantendo seu progresso."
            : "Roteiro operacional estruturado atualizado mantendo seu progresso."
        );
      } else {
        notify("Progresso e configurações do plano salvos.");
      }
    } catch (err: any) {
      notify(err.message || "Não foi possível salvar agora.", "error");
    } finally {
      setSavingPlan(false);
    }
  };

  const handleCopyText = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedCopy(true);
      notify("Texto copiado para a área de transferência.");
      setTimeout(() => setCopiedCopy(false), 1800);
    } catch {
      notify("Não foi possível copiar automaticamente.", "error");
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("ifood_partner_session");
    navigate("/parceiro/login");
  };

  const rest = detail?.restaurante;
  const eligibility = detail?.eligibility;
  const plano = rest?.plano_operacao;
  const playbook = plano?.playbook_ativo;
  const checklist: any[] = playbook?.checklist || [];
  const elegMeta = ElegibilidadeLabel[eligibility?.status_elegibilidade || "pronto_salao_completo"] || {
    titulo: "Diagnóstico da Unidade",
    desc: "",
    tone: "neutral",
  };

  const toneBanner: Record<string, string> = {
    success: "border-emerald-200 bg-emerald-50/70",
    warning: "border-amber-200 bg-amber-50/70",
    danger: "border-red-200 bg-red-50/80",
    neutral: "border-[#EBEBEB] bg-white",
  };

  const navItems: Array<{ key: SectionKey; label: string; icon: React.ReactNode }> = [
    { key: "overview", label: "Visão da Unidade", icon: <Home className="h-4 w-4" /> },
    { key: "capacity", label: "Capacidade & Horários", icon: <Sliders className="h-4 w-4" /> },
    { key: "plan", label: "Plano de Implantação", icon: <ClipboardCheck className="h-4 w-4" /> },
    { key: "marketing", label: "Salão & Giftback", icon: <QrCode className="h-4 w-4" /> },
    { key: "consultant", label: "Consultor Bagzinho", icon: <BagzinhoAvatar size="xs" /> },
  ];

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between bg-white border-r border-[#EBEBEB]">
      <div>
        {/* Logo oficial iFood */}
        <div className="flex items-center justify-between border-b border-[#EBEBEB] px-5 py-4">
          <div className="flex items-center gap-2.5">
            <IfoodLogo variant="red" className="h-7 w-auto" />
            <span className="rounded-md bg-[#F7F7F7] px-2 py-0.5 text-[11px] font-bold text-[#3E3E3E]">
              Parceiros
            </span>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="cursor-pointer rounded-lg p-1 text-[#717171] lg:hidden"
            aria-label="Fechar menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Seletor de Loja ("Minha Unidade") */}
        <div className="relative border-b border-[#EBEBEB] p-4">
          <button
            type="button"
            onClick={() => setStoreSwitcherOpen((v) => !v)}
            className="flex w-full cursor-pointer items-center justify-between gap-2 rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] px-3 py-2.5 text-left transition hover:border-[#DCDCDC]"
          >
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#FEF2F2] text-[#EA1D2C]">
                <Store className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-bold text-[#1A1A1A]">
                  {rest?.nome_fantasia || session?.nomeFantasia || "Minha Loja"}
                </p>
                <p className="truncate text-[11px] text-[#717171]">
                  {rest ? `${rest.bairro} · ${rest.cidade}` : session?.cidade || "Carregando..."}
                </p>
              </div>
            </div>
            <ChevronDown className="h-4 w-4 shrink-0 text-[#717171]" />
          </button>

          {storeSwitcherOpen && (
            <div className="absolute left-3 right-3 top-[74px] z-30 rounded-xl border border-[#EBEBEB] bg-white p-2.5 shadow-xl">
              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#717171]" />
                <input
                  type="text"
                  value={storeSearch}
                  onChange={(e) => setStoreSearch(e.target.value)}
                  placeholder="Buscar unidade..."
                  className="w-full rounded-lg border border-[#DCDCDC] py-1.5 pl-8 pr-2 text-xs focus:border-[#1A1A1A] focus:outline-none"
                />
              </div>

              <div className="mt-2 max-h-56 space-y-1 overflow-y-auto">
                {(storeSearchResults.length > 0 ? storeSearchResults : groupStores).map((item: any) => {
                  const id = item.restaurante_id;
                  return (
                    <button
                      key={id}
                      type="button"
                      onClick={() => switchStore(id, item.nome_fantasia, item.codigo_parceiro, item.cidade)}
                      className={`flex w-full cursor-pointer items-center justify-between rounded-lg px-2.5 py-2 text-left text-xs transition ${
                        id === activeStoreId ? "bg-[#FEF2F2] font-bold text-[#C81422]" : "hover:bg-[#F7F7F7]"
                      }`}
                    >
                      <div className="min-w-0">
                        <p className="truncate">{item.nome_fantasia}</p>
                        <p className="text-[10px] text-[#717171]">
                          {item.cidade} · {item.codigo_parceiro}
                        </p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* Navegação Lateral */}
        <nav className="space-y-1 p-3" aria-label="Menu do Portal do Parceiro">
          {navItems.map((item) => {
            const active = section === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => {
                  setSection(item.key);
                  setMobileMenuOpen(false);
                }}
                className={`flex w-full cursor-pointer items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition ${
                  active
                    ? "bg-[#FEF2F2] text-[#EA1D2C]"
                    : "text-[#3E3E3E] hover:bg-[#F7F7F7] hover:text-[#1A1A1A]"
                }`}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Rodapé Sidebar */}
      <div className="border-t border-[#EBEBEB] p-4">
        <div className="mb-3 flex items-center gap-2.5 rounded-xl bg-[#FAFAFA] px-3 py-2.5 text-xs">
          <BagzinhoAvatar size="sm" showStatusDot />
          <div className="min-w-0">
            <p className="font-bold text-[#1A1A1A]">Bagzinho · Comer Fora</p>
            <p className="mt-0.5 truncate text-[11px] text-[#717171]">
              {rest?.status_adesao === "adepto" ? "Loja ativa no canal presencial" : "Acompanhamento de adesão"}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full cursor-pointer items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-[#717171] transition hover:bg-[#F7F7F7] hover:text-[#1A1A1A]"
        >
          <LogOut className="h-4 w-4" />
          Sair do Portal
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#F7F7F7] lg:flex lg:h-screen lg:overflow-hidden">
      {/* Sidebar Desktop */}
      <aside className="hidden w-64 shrink-0 lg:block lg:h-screen">
        {SidebarContent}
      </aside>

      {/* Sidebar Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-72 max-w-[85vw]">{SidebarContent}</div>
          <div className="flex-1 bg-black/40" onClick={() => setMobileMenuOpen(false)} />
        </div>
      )}

      {/* Área Principal */}
      <div className="flex flex-1 min-w-0 flex-col lg:h-screen lg:overflow-hidden">
        {/* Header Mobile / Subheader limpo */}
        <header className="sticky top-0 z-20 flex shrink-0 items-center justify-between border-b border-[#EBEBEB] bg-white px-5 py-3.5 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="cursor-pointer rounded-lg p-1.5 text-[#3E3E3E] hover:bg-[#F7F7F7] lg:hidden"
              aria-label="Abrir menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <p className="font-display text-base font-bold text-[#1A1A1A]">
                {navItems.find((n) => n.key === section)?.label}
              </p>
              {rest && (
                <p className="text-xs text-[#717171]">
                  {rest.nome_fantasia} · {rest.categoria_culinaria} · {rest.cidade}/{rest.uf}
                </p>
              )}
            </div>
          </div>

          {rest && (
            <div className="flex items-center gap-2.5">
              {section !== "consultant" && (
                <button
                  type="button"
                  onClick={() => setSection("consultant")}
                  className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-[#F8C5CC] bg-[#FEF2F2] px-3 py-1.5 text-xs font-bold text-[#C81422] transition hover:bg-[#EA1D2C] hover:text-white"
                >
                  <BagzinhoAvatar size="xs" showStatusDot />
                  Falar com o Bagzinho
                </button>
              )}
              <span className="hidden sm:inline-block rounded-full border border-[#EBEBEB] bg-[#FAFAFA] px-3 py-1 text-xs font-semibold text-[#3E3E3E]">
                Código {rest.codigo_parceiro}
              </span>
            </div>
          )}
        </header>

        <main
          className={
            section === "consultant" && !loading && rest
              ? "h-[calc(100vh-68px)] w-full overflow-hidden p-0 lg:h-auto lg:flex-1 lg:min-h-0"
              : "flex-1 overflow-y-auto"
          }
        >
          <div
            className={
              section === "consultant" && !loading && rest
                ? "h-full w-full"
                : "mx-auto max-w-6xl space-y-6 p-5 lg:p-8"
            }
          >
          {loading || !rest ? (
            <div className="ifood-card flex h-64 items-center justify-center gap-2 text-sm text-[#717171]">
              <Loader2 className="h-5 w-5 animate-spin text-[#EA1D2C]" />
              Carregando painel da loja...
            </div>
          ) : (
            <>
              {/* CONSULTOR CONTÍNUO BAGZINHO PÓS-CONTA */}
              {section === "consultant" && activeStoreId && (
                <BagzinhoMultimodalChat
                  restauranteId={activeStoreId}
                  mode="consultant"
                  contextQuestion={bagzinhoContextQuestion}
                  onConsumeContextQuestion={() => setBagzinhoContextQuestion(null)}
                  onCompleted={() => loadStore(activeStoreId)}
                  onNotify={notify}
                />
              )}

              {/* SEÇÃO 1: VISÃO DA UNIDADE */}
              {section === "overview" && (
                <div className="space-y-6">
                  <div className={`rounded-2xl border p-6 ${toneBanner[elegMeta.tone]}`}>
                    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
                      <div className="flex items-start gap-4">
                        <BagzinhoAvatar size="xl" showStatusDot className="hidden sm:inline-flex" />
                        <div>
                          <span className="text-xs font-bold uppercase tracking-wide text-[#717171]">
                            Status da Unidade · Acompanhamento Bagzinho
                          </span>
                          <h1 className="mt-1 font-display text-2xl font-extrabold text-[#1A1A1A]">
                            {elegMeta.titulo}
                          </h1>
                          <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-[#3E3E3E]">
                            {elegMeta.desc}
                          </p>
                          <div className="mt-3 flex flex-wrap gap-2">
                            <button
                              type="button"
                              onClick={() => setSection("consultant")}
                              className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-[#EA1D2C] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#C81422]"
                            >
                              <BagzinhoAvatar size="xs" />
                              Conversar com o Consultor Bagzinho
                            </button>
                          </div>
                        </div>
                      </div>
                      <div className="shrink-0 rounded-xl border border-black/10 bg-white px-4 py-3 text-left sm:text-right">
                        <p className="text-[11px] font-bold uppercase text-[#717171]">Aderência do Salão</p>
                        <p className="tabular-nums mt-0.5 font-display text-2xl font-extrabold text-[#EA1D2C]">
                          {Number(rest.score_fit ?? 0).toFixed(0)}/100
                        </p>
                      </div>
                    </div>

                    {eligibility.alertas_operacionais?.length > 0 && (
                      <div className="mt-4 space-y-2">
                        {eligibility.alertas_operacionais.map((alerta: any, idx: number) => (
                          <div
                            key={idx}
                            className="flex items-start gap-2.5 rounded-xl border border-black/10 bg-white px-4 py-3 text-xs font-medium text-[#1A1A1A]"
                          >
                            {alerta.severidade === "bloqueio" || alerta.severidade === "alta" ? (
                              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-[#EA1D2C]" />
                            ) : (
                              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                            )}
                            <span>{alerta.mensagem}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Métricas Operacionais da Loja */}
                  <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                    <div className="ifood-card p-5">
                      <p className="text-xs font-semibold text-[#717171]">Pedidos Delivery / mês</p>
                      <p className="tabular-nums mt-1.5 font-display text-2xl font-extrabold text-[#1A1A1A]">
                        {Number(rest.pedidos_delivery_mes).toLocaleString("pt-BR")}
                      </p>
                      <p className="mt-1 text-xs text-[#717171]">
                        Ticket médio R$ {Number(rest.ticket_medio_delivery).toFixed(0)}
                      </p>
                    </div>
                    <div className="ifood-card p-5">
                      <p className="text-xs font-semibold text-[#717171]">Estrutura Declarada</p>
                      <p className="tabular-nums mt-1.5 font-display text-2xl font-extrabold text-[#1A1A1A]">
                        {rest.capacidade_lugares} lug.
                      </p>
                      <p className="mt-1 text-xs text-[#717171]">
                        {OperacaoLabel[rest.tipo_operacao] || rest.tipo_operacao}
                      </p>
                    </div>
                    <div className="ifood-card p-5">
                      <p className="text-xs font-semibold text-[#717171]">Ociosidade em Horários Calmos</p>
                      <p className="tabular-nums mt-1.5 font-display text-2xl font-extrabold text-emerald-700">
                        {Number(rest.ociosidade_janela_vales_pct).toFixed(0)}%
                      </p>
                      <p className="mt-1 text-xs text-[#717171]">Potencial de ocupação fora do pico</p>
                    </div>
                    <div className="ifood-card p-5">
                      <p className="text-xs font-semibold text-[#717171]">Carga no Pico Noturno</p>
                      <p
                        className={`tabular-nums mt-1.5 font-display text-2xl font-extrabold ${
                          Number(rest.sobrecarga_pico_pct) >= 82 ? "text-[#EA1D2C]" : "text-[#1A1A1A]"
                        }`}
                      >
                        {Number(rest.sobrecarga_pico_pct).toFixed(0)}%
                      </p>
                      <p className="mt-1 text-xs text-[#717171]">
                        Nota iFood {Number(rest.nota_media_ifood).toFixed(2)}
                      </p>
                    </div>
                  </div>

                  {/* Atalhos de Ação */}
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <button
                      type="button"
                      onClick={() => setSection("capacity")}
                      className="ifood-card flex cursor-pointer items-center justify-between p-5 text-left transition hover:border-[#EA1D2C]"
                    >
                      <div>
                        <p className="font-display text-base font-bold text-[#1A1A1A]">
                          Planejar Capacidade & Proteger Pico
                        </p>
                        <p className="mt-1 text-xs text-[#717171]">
                          Defina quantas mesas liberar e projete o ganho mensal sem afetar entregas.
                        </p>
                      </div>
                      <Sliders className="h-5 w-5 shrink-0 text-[#EA1D2C]" />
                    </button>

                    <button
                      type="button"
                      onClick={() => setSection("plan")}
                      className="ifood-card flex cursor-pointer items-center justify-between p-5 text-left transition hover:border-[#EA1D2C]"
                    >
                      <div>
                        <p className="font-display text-base font-bold text-[#1A1A1A]">
                          Abrir Plano de Implantação ({Number(plano?.progresso_pct || 0).toFixed(0)}%)
                        </p>
                        <p className="mt-1 text-xs text-[#717171]">
                          Acompanhe as etapas práticas da unidade e marque ações concluídas.
                        </p>
                      </div>
                      <ClipboardCheck className="h-5 w-5 shrink-0 text-[#EA1D2C]" />
                    </button>
                  </div>
                </div>
              )}

              {/* SEÇÃO 2: CAPACIDADE & HORÁRIOS */}
              {section === "capacity" && (
                <div className="space-y-6">
                  <div className="ifood-card p-6">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <h2 className="font-display text-lg font-bold text-[#1A1A1A]">
                          Planejador de Capacidade Presencial
                        </h2>
                        <p className="text-xs text-[#717171]">
                          Ajuste a alocação do salão e proteja sua cozinha durante os picos de entrega.
                        </p>
                      </div>
                      <button
                        type="button"
                        disabled={savingPlan}
                        onClick={() => handleSavePlan()}
                        className="ifood-btn-primary"
                      >
                        {savingPlan ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                        Salvar Configuração
                      </button>
                    </div>

                    <div className="mt-5 grid grid-cols-1 gap-5 rounded-2xl border border-[#EBEBEB] bg-[#FAFAFA] p-5 sm:grid-cols-2">
                      <div>
                        <div className="flex items-center justify-between text-xs font-bold">
                          <label htmlFor="cap-slider" className="text-[#1A1A1A]">
                            Percentual do salão alocado ao Comer Fora
                          </label>
                          <span className="tabular-nums text-[#EA1D2C]">{capPct}%</span>
                        </div>
                        <input
                          id="cap-slider"
                          type="range"
                          min={10}
                          max={75}
                          step={5}
                          value={capPct}
                          onChange={(e) => {
                            const val = Number(e.target.value);
                            setCapPct(val);
                            runLiveSimulation(val, protegerPico, metaConv);
                          }}
                          className="mt-2.5 w-full accent-[#EA1D2C]"
                        />
                      </div>

                      <div>
                        <div className="flex items-center justify-between text-xs font-bold">
                          <label htmlFor="conv-slider" className="text-[#1A1A1A]">
                            Meta de conversão de clientes recorrentes
                          </label>
                          <span className="tabular-nums text-[#EA1D2C]">{metaConv}%</span>
                        </div>
                        <input
                          id="conv-slider"
                          type="range"
                          min={4}
                          max={30}
                          step={2}
                          value={metaConv}
                          onChange={(e) => {
                            const val = Number(e.target.value);
                            setMetaConv(val);
                            runLiveSimulation(capPct, protegerPico, val);
                          }}
                          className="mt-2.5 w-full accent-[#EA1D2C]"
                        />
                      </div>

                      <label className="sm:col-span-2 flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-[#EBEBEB] bg-white px-4 py-3 text-xs font-bold text-[#1A1A1A]">
                        <span className="flex items-center gap-2">
                          <ShieldCheck className={`h-4 w-4 ${protegerPico ? "text-emerald-600" : "text-[#EA1D2C]"}`} />
                          Proteger horário de pico do delivery (bloquear check-in presencial entre 19h e 21h30)
                        </span>
                        <input
                          type="checkbox"
                          checked={protegerPico}
                          onChange={(e) => {
                            const val = e.target.checked;
                            setProtegerPico(val);
                            runLiveSimulation(capPct, val, metaConv);
                          }}
                          className="h-4 w-4 accent-[#EA1D2C]"
                        />
                      </label>
                    </div>

                    {simResult && (
                      <div className="mt-5 space-y-4">
                        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                          <div className="rounded-xl border border-[#EBEBEB] bg-white p-4">
                            <p className="text-xs font-medium text-[#717171]">Faturamento adicional / mês</p>
                            <p className="tabular-nums mt-1 font-display text-xl font-extrabold text-[#EA1D2C]">
                              R$ {Number(simResult.receita_incremental_mensal_brl || 0).toLocaleString("pt-BR")}
                            </p>
                          </div>
                          <div className="rounded-xl border border-[#EBEBEB] bg-white p-4">
                            <p className="text-xs font-medium text-[#717171]">Visitas no salão / mês</p>
                            <p className="tabular-nums mt-1 font-display text-xl font-extrabold text-[#1A1A1A]">
                              {simResult.atendimentos_presenciais_mes}
                            </p>
                            <p className="text-[11px] text-[#717171]">{simResult.lugares_alocados} lugares reservados</p>
                          </div>
                          <div className="rounded-xl border border-[#EBEBEB] bg-white p-4">
                            <p className="text-xs font-medium text-[#717171]">Clientes do delivery no salão</p>
                            <p className="tabular-nums mt-1 font-display text-xl font-extrabold text-[#1A1A1A]">
                              {simResult.recorrentes_convertidos_mes}
                            </p>
                          </div>
                          <div className="rounded-xl border border-[#EBEBEB] bg-white p-4">
                            <p className="text-xs font-medium text-[#717171]">Saúde SLA Delivery</p>
                            <p
                              className={`tabular-nums mt-1 font-display text-xl font-extrabold ${
                                simResult.alerta_canibalizacao_critico ? "text-[#EA1D2C]" : "text-emerald-700"
                              }`}
                            >
                              {simResult.sla_delivery_projetado_pct}%
                            </p>
                            <p className="text-[11px] text-[#717171]">+{simResult.impacto_preparo_delivery_min} min no preparo</p>
                          </div>
                        </div>

                        <div
                          className={`flex items-center gap-3 rounded-xl border px-4 py-3 text-xs font-semibold ${
                            simResult.alerta_canibalizacao_critico
                              ? "border-red-200 bg-[#FEF2F2] text-[#C81422]"
                              : simResult.viavel_salao
                              ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                              : "border-[#EBEBEB] bg-neutral-100 text-[#3E3E3E]"
                          }`}
                        >
                          <BagzinhoAvatar size="md" showStatusDot />
                          <div>
                            <p className="text-[10px] font-extrabold uppercase tracking-wide opacity-75">
                              Recomendação do Bagzinho
                            </p>
                            <p className="mt-0.5">{simResult.veredito_viabilidade}</p>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Horários Recomendados */}
                  <div className="ifood-card p-6">
                    <h3 className="flex items-center gap-2 font-display text-base font-bold text-[#1A1A1A]">
                      <CalendarClock className="h-4 w-4 text-[#EA1D2C]" />
                      Janelas de Horário Recomendadas
                    </h3>
                    <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-3">
                      {(!eligibility.janelas_recomendadas || eligibility.janelas_recomendadas.length === 0) ? (
                        <p className="col-span-3 rounded-xl border border-dashed border-[#DCDCDC] p-6 text-center text-xs text-[#717171]">
                          Sem janelas presenciais recomendadas para este perfil operacional no momento.
                        </p>
                      ) : (
                        eligibility.janelas_recomendadas.map((j: any, i: number) => (
                          <div key={i} className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-4">
                            <div className="flex items-center justify-between gap-2">
                              <span className="tabular-nums text-xs font-extrabold text-[#1A1A1A]">{j.janela}</span>
                              <span className="rounded-md bg-white px-2 py-0.5 text-[11px] font-semibold text-[#3E3E3E] border border-[#EBEBEB]">
                                Risco {j.risco_pico}
                              </span>
                            </div>
                            <p className="mt-2 text-xs leading-relaxed text-[#3E3E3E]">{j.foco}</p>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* SEÇÃO 3: PLANO DE IMPLANTAÇÃO (PLAYBOOK VISUAL E GUIADO) */}
              {section === "plan" && (
                <PartnerImplementationPlanTab
                  restaurante={rest}
                  eligibility={eligibility}
                  plano={plano}
                  savingPlan={savingPlan}
                  onToggleStep={(stepId, done) => handleSavePlan({ [stepId]: done })}
                  onRegeneratePlan={() => handleSavePlan(undefined, true)}
                  onAskBagzinho={(question) => {
                    setBagzinhoContextQuestion(question);
                    setSection("consultant");
                  }}
                />
              )}

              {/* SEÇÃO 4: DIVULGAÇÃO NO SALÃO & GIFTBACK */}
              {section === "marketing" && (
                <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                  {/* Preview Display de Mesa */}
                  <div className="ifood-card p-6 lg:col-span-6">
                    <h2 className="font-display text-lg font-bold text-[#1A1A1A]">
                      Display de Mesa · Check-in Comer Fora
                    </h2>
                    <p className="mt-1 text-xs text-[#717171]">
                      Pré-visualização do material de salão para capturar clientes presenciais no programa de retorno.
                    </p>

                    <div className="mx-auto mt-6 max-w-xs overflow-hidden rounded-2xl border border-[#EBEBEB] bg-white shadow-md">
                      <div className="bg-[#EA1D2C] px-5 py-4 text-white">
                        <IfoodLogo variant="white" className="h-6 w-auto" />
                        <p className="mt-2 font-display text-sm font-bold">{rest.nome_fantasia}</p>
                      </div>
                      <div className="flex flex-col items-center p-6 text-center">
                        <MesaQrSvg />
                        <p className="mt-3 text-xs font-bold text-[#1A1A1A]">
                          Aponte a câmera e faça check-in pelo iFood
                        </p>
                        <p className="mt-1 text-[11px] text-[#717171]">
                          Avalie sua experiência e ganhe Giftback para voltar.
                        </p>
                      </div>
                    </div>
                  </div>

                  {/* Kit Texto & Giftback */}
                  <div className="space-y-4 lg:col-span-6">
                    <div className="ifood-card p-6">
                      <div className="flex items-center justify-between gap-2">
                        <h3 className="font-display text-base font-bold text-[#1A1A1A]">
                          Texto para Cardápio, Balcão ou Mesa
                        </h3>
                        {playbook?.copy_divulgacao_salao && (
                          <button
                            type="button"
                            onClick={() => handleCopyText(playbook.copy_divulgacao_salao)}
                            className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#DCDCDC] bg-white px-2.5 py-1 text-xs font-bold text-[#3E3E3E] hover:text-[#EA1D2C]"
                          >
                            {copiedCopy ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <ClipboardCopy className="h-3.5 w-3.5" />}
                            {copiedCopy ? "Copiado" : "Copiar texto"}
                          </button>
                        )}
                      </div>
                      <p className="mt-3 rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-4 text-sm leading-relaxed text-[#3E3E3E]">
                        {playbook?.copy_divulgacao_salao ||
                          `Agora o ${rest.nome_fantasia} também está no iFood Comer Fora! Faça check-in pelo QR Code e acumule Giftback para sua próxima visita.`}
                      </p>
                    </div>

                    <div className="ifood-card p-6">
                      <div className="flex items-center gap-2 text-[#EA1D2C]">
                        <Gift className="h-5 w-5" />
                        <h3 className="font-display text-base font-bold text-[#1A1A1A]">
                          Campanha Giftback Recomendada
                        </h3>
                      </div>
                      <p className="mt-2 text-sm leading-relaxed text-[#3E3E3E]">
                        {playbook?.oferta_giftback_sugerida ||
                          "Ofereça 10% de crédito de retorno válido de terça a quinta-feira para estimular visitas em dias de movimento moderado."}
                      </p>
                      <div className="mt-4 flex items-center gap-3 rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-3 text-xs text-[#3E3E3E]">
                        <BagzinhoAvatar size="md" showStatusDot />
                        <p>
                          <strong>Dica do Bagzinho:</strong> posicione o QR Code junto ao porta-guardanapo ou conta para capturar check-ins sem depender da equipe de salão.
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </>
          )}
          </div>
        </main>
      </div>

      <ToastBanner toast={toast} onDismiss={() => setToast(null)} />
    </div>
  );
};
