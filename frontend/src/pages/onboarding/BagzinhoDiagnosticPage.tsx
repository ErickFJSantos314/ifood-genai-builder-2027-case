import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  CalendarClock,
  Camera,
  CheckCircle2,
  Circle,
  KeyRound,
  ListChecks,
  Loader2,
  Mic,
  Search,
  ShieldAlert,
  Sparkles,
  Store,
  X,
} from "lucide-react";
import { api, BagzinhoChatResponse, OnboardingResult } from "../../api";
import { BagzinhoAvatar } from "../../components/BagzinhoAvatar";
import { BagzinhoMultimodalChat } from "../../components/BagzinhoMultimodalChat";
import { IfoodLogo } from "../../components/IfoodLogo";
import { ElegibilidadeLabel } from "../../components/StatusBadges";
import { ToastBanner, ToastMessage } from "../../components/ToastBanner";

export const BagzinhoDiagnosticPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const lojaParam = searchParams.get("loja");

  const [storeId, setStoreId] = useState<number | null>(
    lojaParam ? Number(lojaParam) : null
  );
  const [restaurante, setRestaurante] = useState<any>(null);
  const [loadingStore, setLoadingStore] = useState(true);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);

  const [chatProgress, setChatProgress] = useState<BagzinhoChatResponse | null>(null);
  const [diagnosisResult, setDiagnosisResult] = useState<OnboardingResult | null>(null);
  const [mobilePanelOpen, setMobilePanelOpen] = useState(false);

  // Ativação de conta após concluir o diagnóstico
  const [accountEmail, setAccountEmail] = useState("");
  const [accountPassword, setAccountPassword] = useState("ComerFora@2027");
  const [creatingAccount, setCreatingAccount] = useState(false);
  const [toast, setToast] = useState<ToastMessage | null>(null);

  const notify = (text: string, type: "success" | "error" = "success") => {
    const id = Date.now();
    setToast({ id, text, type });
    setTimeout(() => setToast((c) => (c?.id === id ? null : c)), 4000);
  };

  useEffect(() => {
    if (lojaParam) {
      setStoreId(Number(lojaParam));
      return;
    }
    api
      .demoPresets()
      .then((res) => {
        if (res.presets.length > 0) {
          const firstId = res.presets[0].restaurante_id;
          setStoreId(firstId);
          setSearchParams({ loja: String(firstId) }, { replace: true });
        }
      })
      .catch(() => setLoadingStore(false));
  }, [lojaParam]);

  useEffect(() => {
    if (!storeId) return;
    setLoadingStore(true);
    setDiagnosisResult(null);
    setChatProgress(null);
    api
      .getRestaurante(storeId)
      .then((res) => {
        const r = res.restaurante;
        setRestaurante(r);
        const slug = String(r?.codigo_parceiro || "parceiro")
          .toLowerCase()
          .replace(/[^a-z0-9]/g, "");
        setAccountEmail(`gestao@${slug}.com.br`);
      })
      .catch((err) => notify(err.message || "Erro ao carregar estabelecimento.", "error"))
      .finally(() => setLoadingStore(false));
  }, [storeId]);

  useEffect(() => {
    if (!searchTerm.trim()) {
      setSearchResults([]);
      return;
    }
    const timer = setTimeout(() => {
      api
        .listRestaurantes({ search: searchTerm, page: 1, page_size: 5 })
        .then((res) => setSearchResults(res.items))
        .catch(() => {});
    }, 180);
    return () => clearTimeout(timer);
  }, [searchTerm]);

  const activateAndEnterPortal = () => {
    if (!storeId || !restaurante) return;
    const slug = String(restaurante?.codigo_parceiro || "parceiro")
      .toLowerCase()
      .replace(/[^a-z0-9]/g, "");
    const resolvedEmail = accountEmail.includes("@")
      ? accountEmail.trim()
      : `gestao@${slug}.com.br`;

    setCreatingAccount(true);
    localStorage.setItem(
      "ifood_partner_session",
      JSON.stringify({
        restauranteId: storeId,
        codigoParceiro: restaurante.codigo_parceiro,
        nomeFantasia: restaurante.nome_fantasia,
        cidade: restaurante.cidade,
        email: resolvedEmail,
        loggedAt: new Date().toISOString(),
      })
    );
    navigate(`/parceiro?loja=${storeId}`);
  };

  const handleActivateAccount = (e: React.FormEvent) => {
    e.preventDefault();
    if (!storeId || !restaurante) return;
    if (!accountEmail.includes("@") || !accountPassword.trim()) {
      notify("Informe um e-mail válido e defina sua senha de acesso.", "error");
      return;
    }
    activateAndEnterPortal();
  };

  const slots = chatProgress?.state?.slots || {};
  const checklistStatus = [
    {
      label: "Estrutura de atendimento (salão, balcão ou delivery)",
      done: Boolean(slots.formato_atendimento),
    },
    {
      label: "Capacidade total de lugares sentados",
      done: slots.capacidade_lugares !== undefined && slots.capacidade_lugares !== null,
    },
    {
      label: "Confirmação de endereço comercial e fachada",
      done:
        slots.endereco_e_fachada_confirmados !== undefined &&
        slots.endereco_e_fachada_confirmados !== null,
    },
    {
      label: "Ritmo da cozinha no pico noturno (19h–21h30)",
      done: Boolean(slots.movimento_pico_noturno),
    },
    {
      label: "Cota inicial dedicada ao iFood Comer Fora (%)",
      done:
        slots.capacidade_alocada_pct !== undefined &&
        slots.capacidade_alocada_pct !== null,
    },
  ];

  const completedCount = checklistStatus.filter((c) => c.done).length;

  const elegKey =
    diagnosisResult?.eligibility?.status_elegibilidade || "pronto_salao_completo";
  const elegMeta = ElegibilidadeLabel[elegKey] || {
    titulo: "Diagnóstico Concluído",
    desc: "",
    tone: "neutral" as const,
  };
  const isDarkKitchenBlocked = elegKey === "nao_elegivel_dark_kitchen";

  return (
    <div className="flex h-[100dvh] flex-col overflow-hidden bg-[#F7F7F7]">
      {/* Header Standalone Pré-Conta */}
      <header className="relative flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[#EBEBEB] bg-white px-4 py-2.5 lg:px-8 lg:py-3.5">
        <div className="flex items-center gap-2.5 sm:gap-3">
          <Link to="/" className="inline-flex items-center gap-2">
            <IfoodLogo variant="red" className="h-6 w-auto sm:h-7" />
          </Link>
          <span className="h-5 w-px bg-[#EBEBEB]" aria-hidden="true" />
          <div>
            <p className="font-display text-xs font-extrabold text-[#1A1A1A] sm:text-sm">
              Diagnóstico · Bagzinho iFood
            </p>
            <p className="hidden text-[11px] text-[#717171] sm:block">
              Etapa inicial via convite WhatsApp antes da ativação da conta no Portal do Parceiro
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5 sm:gap-3">
          {restaurante && (
            <div className="relative">
              <button
                type="button"
                onClick={() => setSearchOpen((v) => !v)}
                className="flex max-w-[190px] cursor-pointer items-center gap-1.5 rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] px-2.5 py-1.5 text-[11px] font-bold text-[#1A1A1A] hover:border-[#EA1D2C] sm:max-w-none sm:gap-2 sm:px-3 sm:text-xs"
              >
                <Store className="h-3.5 w-3.5 shrink-0 text-[#EA1D2C]" />
                <span className="truncate">{restaurante.nome_fantasia}</span>
                <span className="hidden text-[11px] font-medium text-[#717171] sm:inline">
                  ({restaurante.codigo_parceiro})
                </span>
              </button>

              {searchOpen && (
                <div className="absolute right-0 top-11 z-40 w-80 rounded-xl border border-[#EBEBEB] bg-white p-3 shadow-xl">
                  <div className="relative">
                    <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#717171]" />
                    <input
                      type="text"
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      placeholder="Trocar loja convidada..."
                      className="w-full rounded-lg border border-[#DCDCDC] py-1.5 pl-8 pr-2 text-xs focus:border-[#1A1A1A] focus:outline-none"
                    />
                  </div>
                  <div className="mt-2 max-h-48 space-y-1 overflow-y-auto">
                    {searchResults.map((item) => (
                      <button
                        key={item.restaurante_id}
                        type="button"
                        onClick={() => {
                          setSearchOpen(false);
                          setSearchTerm("");
                          setSearchParams({ loja: String(item.restaurante_id) });
                        }}
                        className="flex w-full cursor-pointer items-center justify-between rounded-lg px-2.5 py-2 text-left text-xs hover:bg-[#FEF2F2]"
                      >
                        <span className="truncate font-bold text-[#1A1A1A]">
                          {item.nome_fantasia}
                        </span>
                        <span className="text-[11px] text-[#717171]">
                          {item.codigo_parceiro}
                        </span>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          <Link
            to="/parceiro/login"
            className="whitespace-nowrap text-[11px] font-bold text-[#717171] transition hover:text-[#EA1D2C] sm:text-xs"
          >
            Já tenho conta →
          </Link>
        </div>
      </header>

      {/* Barra Compacta Mobile (mantém 100% da tela livre para o chat) */}
      <div className="flex shrink-0 items-center justify-between gap-3 border-b border-[#EBEBEB] bg-[#FEF2F2]/70 px-4 py-2 lg:hidden">
        <div className="flex min-w-0 items-center gap-2.5">
          <BagzinhoAvatar size="sm" showStatusDot />
          <div className="min-w-0">
            <p className="truncate text-xs font-extrabold text-[#1A1A1A]">
              {diagnosisResult
                ? elegMeta.titulo
                : `${completedCount}/5 confirmações concluídas`}
            </p>
            <div className="mt-1 h-1.5 w-32 overflow-hidden rounded-full bg-[#F8C5CC]/60">
              <div
                className="h-full rounded-full bg-[#EA1D2C] transition-all duration-300"
                style={{
                  width: `${diagnosisResult ? 100 : (completedCount / 5) * 100}%`,
                }}
              />
            </div>
          </div>
        </div>

        <button
          type="button"
          onClick={() => setMobilePanelOpen(true)}
          className="inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-xl border border-[#F8C5CC] bg-white px-3 py-1.5 text-xs font-bold text-[#EA1D2C] shadow-xs transition hover:bg-[#FEF2F2]"
        >
          <ListChecks className="h-3.5 w-3.5" />
          <span>{diagnosisResult ? "Ver resultado" : "Ver progresso"}</span>
        </button>
      </div>

      {/* Área Principal Full-Viewport */}
      <div className="flex flex-1 min-h-0 flex-col overflow-hidden lg:flex-row">
        {/* Esquerda: Conversa Multimodal com o Bagzinho */}
        <div className="flex-1 min-w-0 min-h-0 overflow-hidden">
          {loadingStore || !storeId ? (
            <div className="flex h-full items-center justify-center gap-2 text-sm text-[#717171]">
              <Loader2 className="h-5 w-5 animate-spin text-[#EA1D2C]" />
              Preparando atendimento com o Bagzinho...
            </div>
          ) : (
            <BagzinhoMultimodalChat
              restauranteId={storeId}
              mode="diagnostic"
              onStateChange={(res) => setChatProgress(res)}
              onCompleted={(res) => {
                setDiagnosisResult(res);
                setMobilePanelOpen(true);
                notify("Diagnóstico concluído e plano inicial gerado!");
              }}
              onGoToAccount={() => activateAndEnterPortal()}
              onNotify={notify}
            />
          )}
        </div>

        {/* Direita (Desktop fixa | Mobile modal/sheet sobreposto apenas sob demanda) */}
        <aside
          className={
            mobilePanelOpen
              ? "fixed inset-0 z-50 flex flex-col bg-white lg:static lg:z-auto lg:block lg:h-full lg:w-[420px] xl:w-[450px] lg:shrink-0 lg:overflow-y-auto lg:border-l lg:border-[#EBEBEB] lg:p-6"
              : "hidden lg:block lg:h-full lg:w-[420px] xl:w-[450px] lg:shrink-0 lg:overflow-y-auto lg:border-l lg:border-[#EBEBEB] lg:bg-white lg:p-6"
          }
        >
          {/* Cabeçalho Mobile do Painel Sobreposto */}
          <div className="flex shrink-0 items-center justify-between border-b border-[#EBEBEB] bg-white px-4 py-3 lg:hidden">
            <button
              type="button"
              onClick={() => setMobilePanelOpen(false)}
              className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-bold text-[#EA1D2C]"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Voltar para o chat</span>
            </button>
            <button
              type="button"
              onClick={() => setMobilePanelOpen(false)}
              aria-label="Fechar painel de progresso"
              className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-lg border border-[#EBEBEB] text-[#3E3E3E]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-5 lg:overflow-visible lg:p-0">
          {!diagnosisResult ? (
            <div className="space-y-5">
              <div className="flex items-center gap-3.5 rounded-2xl border border-[#F8C5CC] bg-[#FEF2F2]/60 p-4">
                <BagzinhoAvatar size="lg" showStatusDot />
                <div>
                  <span className="inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wide text-[#C81422]">
                    <Sparkles className="h-3 w-3" />
                    Passo 1 de 2 · Pré-Ativação
                  </span>
                  <h2 className="font-display text-base font-extrabold text-[#1A1A1A]">
                    Avaliação da sua unidade
                  </h2>
                  <p className="mt-0.5 text-xs text-[#3E3E3E]">
                    Conclua as 5 confirmações na conversa ao lado para liberarmos seu diagnóstico e criar seu acesso.
                  </p>
                </div>
              </div>

              <div className="space-y-2.5">
                <p className="text-xs font-extrabold uppercase tracking-wide text-[#717171]">
                  Itens analisados pelo Bagzinho
                </p>
                {checklistStatus.map((item, idx) => (
                  <div
                    key={idx}
                    className={`flex items-center gap-2.5 rounded-xl border p-3 text-xs transition ${
                      item.done
                        ? "border-emerald-200 bg-emerald-50/70 font-bold text-emerald-950"
                        : "border-[#EBEBEB] bg-[#FAFAFA] text-[#3E3E3E]"
                    }`}
                  >
                    {item.done ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                    ) : (
                      <Circle className="h-4 w-4 shrink-0 text-neutral-300" />
                    )}
                    <span>{item.label}</span>
                  </div>
                ))}
              </div>

              <div className="rounded-2xl border border-[#EBEBEB] bg-[#FAFAFA] p-4 space-y-2.5 text-xs">
                <p className="font-extrabold text-[#1A1A1A]">
                  Você pode responder como preferir:
                </p>
                <div className="flex items-start gap-2 text-[#3E3E3E]">
                  <Mic className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#EA1D2C]" />
                  <span>Grave um áudio rápido explicando quantas mesas tem e como funciona o pico da noite.</span>
                </div>
                <div className="flex items-start gap-2 text-[#3E3E3E]">
                  <Camera className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#EA1D2C]" />
                  <span>Envie uma foto do seu salão ou fachada para o Bagzinho validar visualmente.</span>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-5">
              {/* Veredito + Playbook Gerado */}
              <div className="overflow-hidden rounded-2xl border border-[#EBEBEB] bg-white">
                <div className="flex items-center gap-3.5 border-b border-[#EBEBEB] bg-[#FEF2F2]/70 p-4">
                  <BagzinhoAvatar size="lg" showStatusDot />
                  <div>
                    <span className="text-[11px] font-bold uppercase tracking-wide text-[#C81422]">
                      Diagnóstico & Playbook Gerados
                    </span>
                    <h2 className="font-display text-base font-extrabold text-[#1A1A1A]">
                      {elegMeta.titulo}
                    </h2>
                  </div>
                </div>

                <div className="p-4 space-y-3.5">
                  <p className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-3 text-xs leading-relaxed text-[#3E3E3E]">
                    {diagnosisResult.resumo_bagzinho}
                  </p>

                  <div className="grid grid-cols-3 gap-2">
                    <div className="rounded-xl border border-[#EBEBEB] bg-white p-2.5">
                      <p className="text-[10px] text-[#717171]">Aderência</p>
                      <p className="tabular-nums mt-0.5 font-display text-base font-extrabold text-[#EA1D2C]">
                        {Number(diagnosisResult.revalidacao?.score_fit ?? 0).toFixed(0)}/100
                      </p>
                    </div>
                    <div className="rounded-xl border border-[#EBEBEB] bg-white p-2.5">
                      <p className="text-[10px] text-[#717171]">Visitas/mês</p>
                      <p className="tabular-nums mt-0.5 font-display text-base font-extrabold text-[#1A1A1A]">
                        +{diagnosisResult.simulacao?.atendimentos_presenciais_mes ?? 0}
                      </p>
                    </div>
                    <div className="rounded-xl border border-[#EBEBEB] bg-white p-2.5">
                      <p className="text-[10px] text-[#717171]">Receita extra</p>
                      <p className="tabular-nums mt-0.5 font-display text-sm font-extrabold text-emerald-700">
                        R${" "}
                        {Number(
                          diagnosisResult.simulacao?.receita_incremental_mensal_brl ?? 0
                        ).toLocaleString("pt-BR")}
                      </p>
                    </div>
                  </div>

                  {diagnosisResult.eligibility?.janelas_recomendadas?.length > 0 && (
                    <div className="space-y-1.5">
                      <p className="flex items-center gap-1.5 text-xs font-bold text-[#1A1A1A]">
                        <CalendarClock className="h-3.5 w-3.5 text-[#EA1D2C]" />
                        Janelas definidas para sua loja
                      </p>
                      {diagnosisResult.eligibility.janelas_recomendadas
                        .slice(0, 2)
                        .map((j: any, i: number) => (
                          <div
                            key={i}
                            className="rounded-lg border border-[#EBEBEB] bg-[#FAFAFA] px-3 py-2 text-xs"
                          >
                            <span className="font-bold text-[#1A1A1A]">{j.janela}: </span>
                            <span className="text-[#3E3E3E]">{j.foco}</span>
                          </div>
                        ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Ativação de Conta no Portal do Parceiro */}
              {isDarkKitchenBlocked ? (
                <div className="rounded-2xl border border-red-200 bg-red-50/70 p-4 text-xs text-[#7F1D1D] space-y-2">
                  <div className="flex items-center gap-2 font-extrabold">
                    <ShieldAlert className="h-4 w-4 text-[#EA1D2C]" />
                    <span>Operação exclusiva delivery — sem conta de salão</span>
                  </div>
                  <p className="leading-relaxed">
                    Para proteger a avaliação da sua loja, o iFood Comer Fora presencial não é habilitado para cozinhas sem atendimento local. Caso passe a atender em salão físico no futuro, refaça este diagnóstico.
                  </p>
                </div>
              ) : (
                <form
                  onSubmit={handleActivateAccount}
                  className="rounded-2xl border border-[#F8C5CC] bg-[#FEF2F2]/50 p-5 space-y-3.5"
                >
                  <div className="flex items-center gap-2 text-[#C81422]">
                    <KeyRound className="h-4 w-4" />
                    <h3 className="font-display text-sm font-extrabold">
                      Passo 2 de 2 · Ativar Acesso ao Painel de Gestão
                    </h3>
                  </div>
                  <p className="text-xs text-[#3E3E3E]">
                    Seu diagnóstico e Plano de Implantação já foram salvos. Confirme seu acesso para gerenciar a loja no Portal do Parceiro:
                  </p>

                  <div>
                    <label className="mb-1 block text-[11px] font-bold text-[#3E3E3E]">
                      E-mail de acesso da loja
                    </label>
                    <input
                      type="email"
                      value={accountEmail}
                      onChange={(e) => setAccountEmail(e.target.value)}
                      className="ifood-input bg-white py-2 text-xs"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-[11px] font-bold text-[#3E3E3E]">
                      Defina sua senha
                    </label>
                    <input
                      type="password"
                      value={accountPassword}
                      onChange={(e) => setAccountPassword(e.target.value)}
                      className="ifood-input bg-white py-2 text-xs"
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={creatingAccount}
                    className="ifood-btn-primary w-full justify-center text-xs"
                  >
                    {creatingAccount ? "Ativando..." : "Criar Conta e Acessar Meu Painel"}
                    <ArrowRight className="h-4 w-4" />
                  </button>
                </form>
              )}
            </div>
          )}
          </div>
        </aside>
      </div>

      <ToastBanner toast={toast} onDismiss={() => setToast(null)} />
    </div>
  );
};
