import React, { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowUpRight,
  BarChart3,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  Download,
  FileText,
  Kanban,
  LogOut,
  Menu,
  MessageSquare,
  Search,
  Send,
  SlidersHorizontal,
  X,
} from "lucide-react";
import { api, OverviewResponse, RestauranteResumo } from "../../api";
import { BatchWhatsAppModal } from "../../components/BatchWhatsAppModal";
import { IfoodLogo } from "../../components/IfoodLogo";
import { PartnerDrawer } from "../../components/PartnerDrawer";
import {
  FunnelStatusLabel,
  OperacaoLabel,
  PriorityBadge,
  RiscoText,
  RolloutBadge,
} from "../../components/StatusBadges";
import { ToastBanner, ToastMessage } from "../../components/ToastBanner";
import { InboxCrmModule } from "./InboxCrmModule";
import { KanbanCrmModule } from "./KanbanCrmModule";

type ModuleKey = "executive" | "portfolio" | "inbox" | "kanban" | "waves";

export const InternalBackofficeLayout: React.FC = () => {
  const navigate = useNavigate();
  const sessionRaw = localStorage.getItem("ifood_internal_session");
  const session = sessionRaw ? JSON.parse(sessionRaw) : null;

  const [activeModule, setActiveModule] = useState<ModuleKey>("executive");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [loadingOverview, setLoadingOverview] = useState(true);
  const [drawerId, setDrawerId] = useState<number | null>(null);
  const [inboxFocusId, setInboxFocusId] = useState<number | null>(null);
  const [selectedMap, setSelectedMap] = useState<Record<number, RestauranteResumo>>({});
  const [batchModalOpen, setBatchModalOpen] = useState(false);
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [toast, setToast] = useState<ToastMessage | null>(null);

  // Calibragem de levas
  const [whatIfThreshold, setWhatIfThreshold] = useState(70);
  const [whatIfExpansao, setWhatIfExpansao] = useState(false);
  const [whatIfData, setWhatIfData] = useState<any>(null);

  // Carteira & Filtros
  const [search, setSearch] = useState("");
  const [praca, setPraca] = useState("");
  const [rollout, setRollout] = useState("");
  const [faixa, setFaixa] = useState("");
  const [tipoOp, setTipoOp] = useState("");
  const [risco, setRisco] = useState("");
  const [semDivulgacao, setSemDivulgacao] = useState(false);
  const [page, setPage] = useState(1);
  const [tableData, setTableData] = useState<{
    items: RestauranteResumo[];
    total: number;
    page: number;
    total_pages: number;
    pracas: Array<{ codigo: string; cidade: string; uf: string; status_rollout: string }>;
  } | null>(null);
  const [loadingTable, setLoadingTable] = useState(false);

  const notify = (text: string, type: "success" | "error" = "success") => {
    const id = Date.now();
    setToast({ id, text, type });
    setTimeout(() => setToast((c) => (c?.id === id ? null : c)), 4000);
  };

  useEffect(() => {
    setLoadingOverview(true);
    api
      .overview()
      .then(setOverview)
      .catch((err) => notify(err.message, "error"))
      .finally(() => setLoadingOverview(false));
  }, [refreshSignal]);

  useEffect(() => {
    api
      .whatIf(whatIfThreshold, whatIfExpansao)
      .then(setWhatIfData)
      .catch(() => {});
  }, [whatIfThreshold, whatIfExpansao, refreshSignal]);

  useEffect(() => {
    setLoadingTable(true);
    const timer = setTimeout(() => {
      api
        .listRestaurantes({
          search,
          praca_codigo: praca,
          status_rollout: rollout,
          faixa_prioridade: faixa,
          tipo_operacao: tipoOp,
          risco_canibalizacao: risco,
          apenas_sem_divulgacao: semDivulgacao,
          page,
          page_size: 15,
        })
        .then(setTableData)
        .catch((err) => notify(err.message, "error"))
        .finally(() => setLoadingTable(false));
    }, 180);
    return () => clearTimeout(timer);
  }, [search, praca, rollout, faixa, tipoOp, risco, semDivulgacao, page, refreshSignal]);

  if (!session) {
    return <Navigate to="/interno/login" replace />;
  }

  const handleLogout = () => {
    localStorage.removeItem("ifood_internal_session");
    navigate("/interno/login");
  };

  const resumo = overview?.resumo;
  const hgbMetrics = overview?.model_metrics?.cv_5fold?.HistGradientBoostingClassifier;
  const topImp = (overview?.model_metrics?.top_permutation_importances || []).slice(0, 6);
  const metaPct = resumo
    ? Math.min(
        100,
        Math.max(
          0,
          Math.round((resumo.usuarios_ativos_atuais / resumo.meta_usuarios_2028) * 100)
        )
      )
    : 65;

  const navItems: Array<{ key: ModuleKey; label: string; icon: React.ReactNode }> = [
    { key: "executive", label: "Visão Executiva & Praças", icon: <BarChart3 className="h-4 w-4" /> },
    { key: "portfolio", label: "Carteira & Prospecção", icon: <Briefcase className="h-4 w-4" /> },
    { key: "inbox", label: "WhatsApp Inbox", icon: <MessageSquare className="h-4 w-4" /> },
    { key: "kanban", label: "Funil Kanban", icon: <Kanban className="h-4 w-4" /> },
    { key: "waves", label: "Planejamento de Levas", icon: <SlidersHorizontal className="h-4 w-4" /> },
  ];

  const activeFilterParams = {
    search,
    praca_codigo: praca,
    status_rollout: rollout,
    faixa_prioridade: faixa,
    tipo_operacao: tipoOp,
    risco_canibalizacao: risco,
    apenas_sem_divulgacao: semDivulgacao,
  };

  const selectedItems = Object.values(selectedMap);
  const pageItems = tableData?.items || [];
  const selectablePageItems = pageItems.filter((i) => !i.is_dark_kitchen);
  const allPageSelected =
    selectablePageItems.length > 0 &&
    selectablePageItems.every((i) => Boolean(selectedMap[i.restaurante_id]));

  const toggleSelectPage = () => {
    setSelectedMap((prev) => {
      const next = { ...prev };
      if (allPageSelected) {
        selectablePageItems.forEach((i) => delete next[i.restaurante_id]);
      } else {
        selectablePageItems.forEach((i) => {
          next[i.restaurante_id] = i;
        });
      }
      return next;
    });
  };

  const toggleSelectItem = (item: RestauranteResumo) => {
    if (item.is_dark_kitchen) return;
    setSelectedMap((prev) => {
      const next = { ...prev };
      if (next[item.restaurante_id]) {
        delete next[item.restaurante_id];
      } else {
        next[item.restaurante_id] = item;
      }
      return next;
    });
  };

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between bg-[#18181B] text-white">
      <div>
        <div className="flex items-center justify-between border-b border-zinc-800 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <IfoodLogo variant="white" className="h-7 w-auto" />
            <span className="rounded-md bg-zinc-800 px-2 py-0.5 text-[11px] font-bold text-zinc-200">
              Expansão
            </span>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="cursor-pointer rounded-lg p-1 text-zinc-400 lg:hidden"
            aria-label="Fechar menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="space-y-1 p-3" aria-label="Menu do Console Corporativo">
          {navItems.map((item) => {
            const active = activeModule === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => {
                  setActiveModule(item.key);
                  setMobileMenuOpen(false);
                }}
                className={`relative flex w-full cursor-pointer items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition ${
                  active
                    ? "bg-zinc-800 text-white"
                    : "text-zinc-400 hover:bg-zinc-800/60 hover:text-zinc-100"
                }`}
              >
                {active && (
                  <span
                    className="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-[#EA1D2C]"
                    aria-hidden="true"
                  />
                )}
                {item.icon}
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-zinc-800 p-4">
        <div className="mb-3 rounded-xl bg-zinc-900 px-3 py-2.5">
          <p className="text-xs font-bold text-white">{session.nome}</p>
          <p className="truncate text-[11px] text-zinc-400">{session.email}</p>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full cursor-pointer items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-zinc-400 transition hover:bg-zinc-800 hover:text-white"
        >
          <LogOut className="h-4 w-4" />
          Encerrar sessão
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

      {/* Sidebar Mobile */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-72 max-w-[85vw]">{SidebarContent}</div>
          <div className="flex-1 bg-black/50" onClick={() => setMobileMenuOpen(false)} />
        </div>
      )}

      {/* Conteúdo Principal */}
      <div className="flex flex-1 min-w-0 flex-col lg:h-screen lg:overflow-hidden">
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
              <h1 className="font-display text-lg font-extrabold text-[#1A1A1A]">
                {navItems.find((n) => n.key === activeModule)?.label}
              </h1>
              <p className="text-xs text-[#717171]">iFood Comer Fora · Gestão Territorial e Comercial</p>
            </div>
          </div>

          <a
            href="/parceiro/login"
            target="_blank"
            rel="noreferrer"
            className="hidden sm:inline-flex items-center gap-1.5 rounded-xl border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#3E3E3E] hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
          >
            Portal do Parceiro
            <ArrowUpRight className="h-3.5 w-3.5" />
          </a>
        </header>

        <main
          className={
            activeModule === "inbox"
              ? "h-[calc(100vh-68px)] w-full overflow-hidden p-0 lg:h-auto lg:flex-1 lg:min-h-0"
              : activeModule === "kanban"
                ? "h-[calc(100vh-68px)] w-full overflow-hidden p-3 lg:h-auto lg:flex-1 lg:min-h-0 lg:p-5"
                : "flex-1 overflow-y-auto"
          }
        >
          <div
            className={
              activeModule === "inbox" || activeModule === "kanban"
                ? "h-full w-full"
                : "mx-auto max-w-7xl space-y-6 p-5 lg:p-8"
            }
          >
          {/* MÓDULO 1: VISÃO EXECUTIVA & PRAÇAS */}
          {activeModule === "executive" && (
            <>
              {/* Barra Meta 2028 */}
              <div className="ifood-card overflow-hidden">
                <div className="flex flex-col justify-between gap-4 border-b border-[#EBEBEB] bg-[#18181B] px-6 py-5 text-white md:flex-row md:items-center">
                  <div>
                    <p className="text-xs font-bold uppercase tracking-wide text-[#FF6B76]">
                      Objetivo Estratégico · Horizonte 2028
                    </p>
                    <h2 className="mt-1 font-display text-lg font-bold sm:text-xl">
                      Expansão da base ativa Comer Fora de 2,5M para 5,0M de usuários
                    </h2>
                  </div>
                  <div className="min-w-[240px] rounded-xl bg-zinc-900/90 px-4 py-3 border border-zinc-800">
                    <div className="flex items-center justify-between text-xs text-zinc-300">
                      <span>Base ativa projetada</span>
                      <span className="tabular-nums font-bold text-white">
                        {((resumo?.usuarios_ativos_atuais || 3225000) / 1_000_000).toFixed(2).replace(".", ",")}M / 5,00M
                      </span>
                    </div>
                    <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-zinc-700">
                      <div className="h-full rounded-full bg-[#EA1D2C]" style={{ width: `${metaPct}%` }} />
                    </div>
                  </div>
                </div>

                {/* 4 KPI Cards limpos */}
                <div className="grid grid-cols-2 gap-px bg-[#EBEBEB] lg:grid-cols-4">
                  <div className="bg-white p-5">
                    <p className="text-xs font-semibold text-[#717171]">Base Mapeada</p>
                    <p className="tabular-nums mt-1.5 font-display text-2xl font-extrabold text-[#1A1A1A]">
                      {resumo?.total_restaurantes?.toLocaleString("pt-BR") ?? "—"}
                    </p>
                    <p className="mt-1 text-xs text-[#717171]">
                      {resumo?.total_adeptos ?? 0} ativos · {resumo?.total_nao_adeptos ?? 0} prospectáveis
                    </p>
                  </div>

                  <div className="bg-white p-5">
                    <p className="text-xs font-semibold text-[#717171]">1ª Leva Prioritária</p>
                    <p className="tabular-nums mt-1.5 font-display text-2xl font-extrabold text-[#EA1D2C]">
                      {resumo?.qualificados_1a_leva ?? "—"}
                    </p>
                    <p className="mt-1 text-xs text-[#717171]">
                      Score médio {resumo?.score_medio_1a_leva ?? 0} · +{resumo?.qualificados_levas_seguintes ?? 0} próximas ondas
                    </p>
                  </div>

                  <div className="bg-white p-5">
                    <p className="text-xs font-semibold text-[#717171]">Divulgação no Salão</p>
                    <p className="tabular-nums mt-1.5 font-display text-2xl font-extrabold text-[#1A1A1A]">
                      {resumo?.taxa_divulgacao_salao_pct ?? "—"}%
                    </p>
                    <button
                      type="button"
                      onClick={() => {
                        setSemDivulgacao(true);
                        setFaixa("ja_adepto");
                        setPage(1);
                        setActiveModule("portfolio");
                      }}
                      className="mt-1 inline-flex cursor-pointer items-center gap-1 text-xs font-bold text-[#EA1D2C] hover:underline"
                    >
                      Filtrar ativos sem QR no salão
                      <ArrowUpRight className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  <div className="bg-white p-5">
                    <p className="text-xs font-semibold text-[#717171]">SLA Delivery Preservado</p>
                    <p className="tabular-nums mt-1.5 font-display text-2xl font-extrabold text-emerald-700">
                      {resumo?.sla_delivery_preservado_pct ?? "—"}%
                    </p>
                    <p className="mt-1 text-xs text-[#717171]">
                      {resumo?.total_dark_kitchens ?? 0} cozinhas exclusivas filtradas
                    </p>
                  </div>
                </div>
              </div>

              {/* Gráficos em Paleta Editorial iFood */}
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
                <div className="ifood-card p-5 lg:col-span-7">
                  <h3 className="font-display text-sm font-bold text-[#1A1A1A]">
                    Adesão e Potencial por Praça (Recorte Regional)
                  </h3>
                  <p className="text-xs text-[#717171]">
                    Concentração em praças ativas frente às regiões em expansão e planejadas
                  </p>
                  <div className="mt-4 h-72 w-full">
                    {loadingOverview ? (
                      <div className="flex h-full items-center justify-center text-xs text-[#717171]">Carregando...</div>
                    ) : (
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={overview?.por_praca || []} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#F0F0F0" />
                          <XAxis dataKey="praca_codigo" tick={{ fontSize: 12, fill: "#3E3E3E" }} />
                          <YAxis tick={{ fontSize: 11, fill: "#717171" }} />
                          <Tooltip contentStyle={{ borderRadius: 12, borderColor: "#EBEBEB", fontSize: 12 }} />
                          <Legend wrapperStyle={{ fontSize: 12 }} />
                          <Bar dataKey="total_adeptos" name="Ativos Comer Fora" fill="#1E1E1E" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="qualificados_1a_leva" name="1ª Leva Qualificada" fill="#EA1D2C" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="total_dark_kitchens" name="Cozinhas Delivery" fill="#D4D4D8" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    )}
                  </div>
                </div>

                <div className="ifood-card p-5 lg:col-span-5">
                  <h3 className="font-display text-sm font-bold text-[#1A1A1A]">
                    Evolução do Funil de Conversão
                  </h3>
                  <p className="text-xs text-[#717171]">
                    Convites disparados, projeções concluídas e ativações mensais
                  </p>
                  <div className="mt-4 h-72 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={(overview?.serie_historica || []).map((s) => ({
                          ...s,
                          mes: s.data_referencia.slice(0, 7),
                        }))}
                        margin={{ top: 8, right: 12, left: -12, bottom: 0 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#F0F0F0" />
                        <XAxis dataKey="mes" tick={{ fontSize: 11, fill: "#3E3E3E" }} />
                        <YAxis tick={{ fontSize: 11, fill: "#717171" }} />
                        <Tooltip contentStyle={{ borderRadius: 12, borderColor: "#EBEBEB", fontSize: 12 }} />
                        <Legend wrapperStyle={{ fontSize: 12 }} />
                        <Line type="monotone" dataKey="convites_enviados" name="Convites" stroke="#EA1D2C" strokeWidth={2.5} dot={{ r: 3 }} />
                        <Line type="monotone" dataKey="simulacoes_concluidas" name="Diagnósticos" stroke="#FB7185" strokeWidth={2.5} dot={{ r: 3 }} />
                        <Line type="monotone" dataKey="ativacoes_confirmadas" name="Ativações" stroke="#1E1E1E" strokeWidth={2.5} dot={{ r: 3 }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {/* Tabela Executiva por Praça */}
              <div className="ifood-card overflow-hidden">
                <div className="border-b border-[#EBEBEB] px-5 py-4">
                  <h3 className="font-display text-sm font-bold text-[#1A1A1A]">
                    Desempenho por Praça
                  </h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#EBEBEB] bg-[#FAFAFA] text-[11px] font-bold uppercase tracking-wide text-[#717171]">
                        <th className="px-4 py-3">Praça</th>
                        <th className="px-3 py-3">Estágio</th>
                        <th className="px-3 py-3">Total Lojas</th>
                        <th className="px-3 py-3">Ativos (%)</th>
                        <th className="px-3 py-3">Divulgação Salão</th>
                        <th className="px-3 py-3">Cozinhas Delivery</th>
                        <th className="px-4 py-3 text-right">1ª Leva Pronta</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#F2F2F2]">
                      {(overview?.por_praca || []).map((p) => (
                        <tr key={p.praca_codigo} className="hover:bg-[#FAFAFA]">
                          <td className="px-4 py-3 font-bold text-[#1A1A1A]">
                            {p.cidade} ({p.uf})
                          </td>
                          <td className="px-3 py-3">
                            <RolloutBadge status={p.status_rollout} />
                          </td>
                          <td className="tabular-nums px-3 py-3 text-[#3E3E3E]">{p.total_restaurantes}</td>
                          <td className="tabular-nums px-3 py-3 font-semibold text-[#1A1A1A]">
                            {p.total_adeptos} ({p.taxa_adesao_pct}%)
                          </td>
                          <td className="tabular-nums px-3 py-3 text-[#3E3E3E]">
                            {p.taxa_divulgacao_salao_pct !== null ? `${p.taxa_divulgacao_salao_pct}%` : "—"}
                          </td>
                          <td className="tabular-nums px-3 py-3 text-[#717171]">{p.pct_dark_kitchens}%</td>
                          <td className="tabular-nums px-4 py-3 text-right font-bold text-[#EA1D2C]">
                            {p.qualificados_1a_leva}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}

          {/* MÓDULO 2: CARTEIRA & PROSPECÇÃO */}
          {activeModule === "portfolio" && (
            <div className="space-y-4">
              <div className="ifood-card p-4">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
                  <div className="relative lg:col-span-2">
                    <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#717171]" />
                    <input
                      type="text"
                      value={search}
                      onChange={(e) => {
                        setSearch(e.target.value);
                        setPage(1);
                      }}
                      placeholder="Buscar por nome, código IFD, bairro ou culinária..."
                      className="w-full rounded-xl border border-[#DCDCDC] bg-white py-2 pl-9 pr-3 text-xs text-[#1A1A1A] focus:border-[#1A1A1A] focus:outline-none"
                    />
                  </div>

                  <select
                    aria-label="Filtrar por praça"
                    value={praca}
                    onChange={(e) => {
                      setPraca(e.target.value);
                      setPage(1);
                    }}
                    className="rounded-xl border border-[#DCDCDC] bg-white px-3 py-2 text-xs font-medium text-[#1A1A1A]"
                  >
                    <option value="">Todas as praças</option>
                    {(tableData?.pracas || []).map((p) => (
                      <option key={p.codigo} value={p.codigo}>
                        {p.codigo} · {p.cidade}
                      </option>
                    ))}
                  </select>

                  <select
                    aria-label="Filtrar por prioridade"
                    value={faixa}
                    onChange={(e) => {
                      setFaixa(e.target.value);
                      setPage(1);
                    }}
                    className="rounded-xl border border-[#DCDCDC] bg-white px-3 py-2 text-xs font-medium text-[#1A1A1A]"
                  >
                    <option value="">Todas as prioridades</option>
                    <option value="1a_leva">1ª Leva Prioritária</option>
                    <option value="levas_seguintes">Levas Seguintes</option>
                    <option value="ja_adepto">Ativos no Comer Fora</option>
                    <option value="nao_priorizar_agora">Fora da Janela</option>
                  </select>

                  <select
                    aria-label="Filtrar por formato"
                    value={tipoOp}
                    onChange={(e) => {
                      setTipoOp(e.target.value);
                      setPage(1);
                    }}
                    className="rounded-xl border border-[#DCDCDC] bg-white px-3 py-2 text-xs font-medium text-[#1A1A1A]"
                  >
                    <option value="">Todos formatos</option>
                    <option value="salao_e_delivery">Salão + Delivery</option>
                    <option value="so_delivery_com_espaco">Delivery com Salão</option>
                    <option value="dark_kitchen">Cozinha Exclusiva Delivery</option>
                    <option value="balcao_retirada">Balcão e Retirada</option>
                  </select>

                  <select
                    aria-label="Filtrar por risco"
                    value={risco}
                    onChange={(e) => {
                      setRisco(e.target.value);
                      setPage(1);
                    }}
                    className="rounded-xl border border-[#DCDCDC] bg-white px-3 py-2 text-xs font-medium text-[#1A1A1A]"
                  >
                    <option value="">Todos perfis de pico</option>
                    <option value="baixo">Operação estável</option>
                    <option value="moderado">Pico moderado</option>
                    <option value="alto">Pico elevado</option>
                  </select>
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-[#F0F0F0] pt-3">
                  <div className="flex flex-wrap items-center gap-4">
                    <select
                      aria-label="Filtrar por estágio regional"
                      value={rollout}
                      onChange={(e) => {
                        setRollout(e.target.value);
                        setPage(1);
                      }}
                      className="rounded-lg border border-[#DCDCDC] bg-white px-2.5 py-1 text-xs text-[#3E3E3E]"
                    >
                      <option value="">Todos os estágios regionais</option>
                      <option value="ativa">Praça Ativa</option>
                      <option value="em_expansao">Em Expansão</option>
                      <option value="planejada">Planejada</option>
                      <option value="nao_disponivel">Indisponível</option>
                    </select>

                    <label className="flex cursor-pointer items-center gap-2 text-xs font-semibold text-[#3E3E3E]">
                      <input
                        type="checkbox"
                        checked={semDivulgacao}
                        onChange={(e) => {
                          setSemDivulgacao(e.target.checked);
                          setPage(1);
                        }}
                        className="h-3.5 w-3.5 accent-[#EA1D2C]"
                      />
                      Ativos sem divulgação no salão
                    </label>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <a
                      href={api.exportUrl("csv", activeFilterParams)}
                      download
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#1A1A1A] hover:border-[#1A1A1A]"
                    >
                      <Download className="h-3.5 w-3.5" />
                      Exportar CSV
                    </a>
                    <a
                      href={api.exportUrl("pdf", activeFilterParams)}
                      download
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#EA1D2C] hover:border-[#EA1D2C] hover:bg-[#FEF2F2]"
                    >
                      <FileText className="h-3.5 w-3.5" />
                      Exportar PDF
                    </a>
                    <button
                      type="button"
                      onClick={() => {
                        setSearch("");
                        setPraca("");
                        setRollout("");
                        setFaixa("");
                        setTipoOp("");
                        setRisco("");
                        setSemDivulgacao(false);
                        setPage(1);
                      }}
                      className="cursor-pointer px-2 text-xs font-bold text-[#717171] hover:text-[#EA1D2C]"
                    >
                      Limpar filtros
                    </button>
                  </div>
                </div>
              </div>

              {/* Barra contextual de Disparo em Lote */}
              {selectedItems.length > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#F8C5CC] bg-[#FEF2F2] px-4 py-3">
                  <div className="flex items-center gap-3 text-xs">
                    <span className="tabular-nums rounded-full bg-[#EA1D2C] px-2.5 py-0.5 font-bold text-white">
                      {selectedItems.length}
                    </span>
                    <span className="font-bold text-[#1A1A1A]">
                      estabelecimento(s) selecionado(s) para ação em lote
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedMap({})}
                      className="cursor-pointer rounded-xl border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#3E3E3E]"
                    >
                      Limpar seleção
                    </button>
                    <button
                      type="button"
                      onClick={() => setBatchModalOpen(true)}
                      className="ifood-btn-primary min-h-[36px] py-1.5 text-xs"
                    >
                      <Send className="h-3.5 w-3.5" />
                      Disparar WhatsApp em Lote
                    </button>
                  </div>
                </div>
              )}

              <div className="ifood-card overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#EBEBEB] bg-[#FAFAFA] text-[11px] font-bold uppercase tracking-wide text-[#717171]">
                        <th className="w-10 px-4 py-3">
                          <input
                            type="checkbox"
                            aria-label="Selecionar todos da página"
                            checked={allPageSelected}
                            onChange={toggleSelectPage}
                            className="h-4 w-4 accent-[#EA1D2C]"
                          />
                        </th>
                        <th className="px-3 py-3">Estabelecimento</th>
                        <th className="px-3 py-3">Praça & Formato</th>
                        <th className="px-3 py-3">Aderência</th>
                        <th className="px-3 py-3">Prioridade</th>
                        <th className="px-3 py-3">Status Comercial</th>
                        <th className="px-4 py-3 text-right">Ação</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#F2F2F2]">
                      {loadingTable ? (
                        <tr>
                          <td colSpan={7} className="px-4 py-10 text-center text-[#717171]">
                            Carregando carteira...
                          </td>
                        </tr>
                      ) : !tableData?.items.length ? (
                        <tr>
                          <td colSpan={7} className="px-4 py-10 text-center text-[#717171]">
                            Nenhum restaurante encontrado com os filtros aplicados.
                          </td>
                        </tr>
                      ) : (
                        tableData.items.map((item) => {
                          const score = Number(item.score_fit ?? 0);
                          const checked = Boolean(selectedMap[item.restaurante_id]);
                          return (
                            <tr
                              key={item.restaurante_id}
                              className={`hover:bg-[#FAFAFA] ${checked ? "bg-[#FEF2F2]/40" : ""}`}
                            >
                              <td className="px-4 py-3.5">
                                <input
                                  type="checkbox"
                                  aria-label={`Selecionar ${item.nome_fantasia}`}
                                  checked={checked}
                                  disabled={item.is_dark_kitchen}
                                  title={
                                    item.is_dark_kitchen
                                      ? "Cozinha exclusiva para delivery — não elegível para abordagem"
                                      : "Selecionar para disparo em lote"
                                  }
                                  onChange={() => toggleSelectItem(item)}
                                  className="h-4 w-4 accent-[#EA1D2C] disabled:cursor-not-allowed disabled:opacity-40"
                                />
                              </td>
                              <td className="px-3 py-3.5">
                                <p className="font-bold text-[#1A1A1A]">{item.nome_fantasia}</p>
                                <p className="mt-0.5 text-[11px] text-[#717171]">
                                  {item.codigo_parceiro} · {item.categoria_culinaria} · {item.bairro}
                                </p>
                              </td>
                              <td className="px-3 py-3.5">
                                <p className="font-semibold text-[#1A1A1A]">
                                  {item.cidade}/{item.uf}
                                </p>
                                <p className="mt-0.5 text-[11px] text-[#717171]">
                                  {OperacaoLabel[item.tipo_operacao] || item.tipo_operacao} · {item.capacidade_lugares} lug.
                                </p>
                              </td>
                              <td className="px-3 py-3.5">
                                <div className="w-24">
                                  <span className="tabular-nums font-bold text-[#1A1A1A]">{score.toFixed(1)}</span>
                                  <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-neutral-200">
                                    <div
                                      className={`h-full rounded-full ${
                                        score >= 70 ? "bg-[#EA1D2C]" : score >= 45 ? "bg-amber-500" : "bg-neutral-400"
                                      }`}
                                      style={{ width: `${Math.min(100, score)}%` }}
                                    />
                                  </div>
                                </div>
                              </td>
                              <td className="px-3 py-3.5">
                                <div className="flex flex-col items-start gap-1">
                                  <PriorityBadge faixa={item.faixa_prioridade} />
                                  <RiscoText risco={item.risco_canibalizacao} />
                                </div>
                              </td>
                              <td className="px-3 py-3.5">
                                <p
                                  className={`font-semibold ${
                                    item.is_dark_kitchen
                                      ? "text-[#717171]"
                                      : item.faixa_prioridade === "nao_priorizar_agora" && !item.ultimo_status_prospeccao
                                        ? "text-[#717171]"
                                        : "text-[#1A1A1A]"
                                  }`}
                                >
                                  {item.is_dark_kitchen
                                    ? "Não elegível"
                                    : item.ultimo_status_prospeccao
                                      ? FunnelStatusLabel[item.ultimo_status_prospeccao] || item.ultimo_status_prospeccao
                                      : item.faixa_prioridade === "ja_adepto"
                                        ? "Ativo no Comer Fora"
                                        : item.faixa_prioridade === "nao_priorizar_agora"
                                          ? "Fora da janela atual"
                                          : "Aguardando abordagem"}
                                </p>
                                <p className="mt-0.5 text-[11px] text-[#717171]">
                                  {item.is_dark_kitchen
                                    ? "Sem salão físico para atendimento"
                                    : item.progresso_pct
                                      ? `Implantação ${item.progresso_pct}%`
                                      : item.faixa_prioridade === "nao_priorizar_agora"
                                        ? "Baixa aderência para esta onda"
                                        : "Sem plano iniciado"}
                                </p>
                              </td>
                              <td className="px-4 py-3.5 text-right">
                                <button
                                  type="button"
                                  onClick={() => setDrawerId(item.restaurante_id)}
                                  className="cursor-pointer rounded-xl border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#1A1A1A] transition hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
                                >
                                  Abrir Ficha
                                </button>
                              </td>
                            </tr>
                          );
                        })
                      )}
                    </tbody>
                  </table>
                </div>

                {tableData && (
                  <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#EBEBEB] bg-[#FAFAFA] px-4 py-3 text-xs text-[#717171]">
                    <span className="tabular-nums">
                      Página <strong className="text-[#1A1A1A]">{tableData.page}</strong> de{" "}
                      <strong className="text-[#1A1A1A]">{tableData.total_pages}</strong> ·{" "}
                      <strong className="text-[#1A1A1A]">{tableData.total.toLocaleString("pt-BR")}</strong> estabelecimentos
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={page <= 1}
                        onClick={() => setPage((p) => Math.max(1, p - 1))}
                        className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-[#DCDCDC] bg-white px-2.5 py-1.5 font-bold text-[#1A1A1A] disabled:opacity-40"
                      >
                        <ChevronLeft className="h-3.5 w-3.5" />
                        Anterior
                      </button>
                      <button
                        type="button"
                        disabled={page >= tableData.total_pages}
                        onClick={() => setPage((p) => p + 1)}
                        className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-[#DCDCDC] bg-white px-2.5 py-1.5 font-bold text-[#1A1A1A] disabled:opacity-40"
                      >
                        Próxima
                        <ChevronRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* MÓDULO: WHATSAPP INBOX */}
          {activeModule === "inbox" && (
            <InboxCrmModule
              operatorName={session.nome || "Marina Silva"}
              initialRestauranteId={inboxFocusId}
              onOpenDrawer={(id) => setDrawerId(id)}
              onNotify={notify}
              refreshSignal={refreshSignal}
            />
          )}

          {/* MÓDULO: FUNIL KANBAN */}
          {activeModule === "kanban" && (
            <KanbanCrmModule
              operatorName={session.nome || "Marina Silva"}
              onOpenChat={(id) => {
                setInboxFocusId(id);
                setActiveModule("inbox");
              }}
              onOpenDrawer={(id) => setDrawerId(id)}
              onNotify={notify}
              refreshSignal={refreshSignal}
            />
          )}

          {/* MÓDULO 3: PLANEJAMENTO DE LEVAS */}
          {activeModule === "waves" && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              <div className="ifood-card p-6 lg:col-span-6">
                <h2 className="font-display text-base font-bold text-[#1A1A1A]">
                  Calibragem de Levas Comerciais
                </h2>
                <p className="mt-1 text-xs text-[#717171]">
                  Ajuste o corte mínimo de aderência ou habilite praças em expansão para dimensionar a capacidade do time comercial.
                </p>

                <div className="mt-5 space-y-4 rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-4">
                  <div>
                    <div className="flex items-center justify-between text-xs font-bold">
                      <label htmlFor="wave-threshold" className="text-[#1A1A1A]">
                        Corte mínimo de aderência (1ª Leva)
                      </label>
                      <span className="tabular-nums text-[#EA1D2C]">{whatIfThreshold} pts</span>
                    </div>
                    <input
                      id="wave-threshold"
                      type="range"
                      min={50}
                      max={85}
                      step={1}
                      value={whatIfThreshold}
                      onChange={(e) => setWhatIfThreshold(Number(e.target.value))}
                      className="mt-2 w-full accent-[#EA1D2C]"
                    />
                  </div>

                  <label className="flex cursor-pointer items-center justify-between gap-3 text-xs font-semibold text-[#1A1A1A]">
                    <span>Incluir praças em expansão (RJ, POA, REC)</span>
                    <input
                      type="checkbox"
                      checked={whatIfExpansao}
                      onChange={(e) => setWhatIfExpansao(e.target.checked)}
                      className="h-4 w-4 accent-[#EA1D2C]"
                    />
                  </label>
                </div>

                {whatIfData && (
                  <div className="mt-5 space-y-3">
                    <div className="flex items-center justify-between rounded-xl border border-[#F8C5CC] bg-[#FEF2F2] px-4 py-3.5">
                      <div>
                        <p className="text-xs font-semibold text-[#717171]">Volume selecionado para abordagem</p>
                        <p className="tabular-nums font-display text-2xl font-extrabold text-[#EA1D2C]">
                          {whatIfData.total_1a_leva}{" "}
                          <span className="text-xs font-semibold text-[#3E3E3E]">restaurantes elegíveis</span>
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-xs text-[#717171]">Aderência média</p>
                        <p className="tabular-nums font-display text-lg font-bold text-[#1A1A1A]">
                          {whatIfData.score_medio}
                        </p>
                      </div>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      {whatIfData.por_praca.map((p: any) => (
                        <span
                          key={p.praca_codigo}
                          className="tabular-nums rounded-lg border border-[#EBEBEB] bg-white px-3 py-1.5 text-xs text-[#3E3E3E]"
                        >
                          <strong>{p.praca_codigo}</strong>: {p.elegiveis_1a_leva}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="ifood-card p-6 lg:col-span-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="font-display text-base font-bold text-[#1A1A1A]">
                      Pesos do Motor de Qualificação
                    </h2>
                    <p className="text-xs text-[#717171]">
                      Atributos com maior poder de separação de estabelecimentos aptos ao salão
                    </p>
                  </div>
                  {hgbMetrics && (
                    <span className="tabular-nums rounded-lg bg-[#FEF2F2] px-2.5 py-1 text-xs font-bold text-[#C81422]">
                      Precisão ROC-AUC {(hgbMetrics.roc_auc * 100).toFixed(1)}%
                    </span>
                  )}
                </div>

                <div className="mt-4 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={topImp}
                      layout="vertical"
                      margin={{ top: 4, right: 16, left: 20, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#F0F0F0" horizontal={false} />
                      <XAxis type="number" tick={{ fontSize: 11, fill: "#717171" }} />
                      <YAxis
                        type="category"
                        dataKey="label"
                        width={170}
                        tick={{ fontSize: 11, fill: "#1A1A1A" }}
                      />
                      <Tooltip contentStyle={{ borderRadius: 12, borderColor: "#EBEBEB", fontSize: 12 }} />
                      <Bar dataKey="importance_mean" name="Relevância" radius={[0, 6, 6, 0]}>
                        {topImp.map((_, idx) => (
                          <Cell key={idx} fill={idx === 0 ? "#EA1D2C" : idx < 3 ? "#FB7185" : "#52525B"} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}
          </div>
        </main>
      </div>

      <PartnerDrawer
        restauranteId={drawerId}
        onClose={() => setDrawerId(null)}
        onOpenInbox={(id) => {
          setInboxFocusId(id);
          setActiveModule("inbox");
        }}
        onMutated={(msg, type) => {
          notify(msg, type);
          setRefreshSignal((s) => s + 1);
        }}
      />

      <BatchWhatsAppModal
        open={batchModalOpen}
        selectedItems={selectedItems}
        operatorName={session.nome || "Marina Silva"}
        onClose={() => setBatchModalOpen(false)}
        onDispatched={(msg, openInbox) => {
          notify(msg);
          setRefreshSignal((s) => s + 1);
          if (openInbox) {
            setBatchModalOpen(false);
            setSelectedMap({});
            setActiveModule("inbox");
          }
        }}
      />

      <ToastBanner toast={toast} onDismiss={() => setToast(null)} />
    </div>
  );
};
