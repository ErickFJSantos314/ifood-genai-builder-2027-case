import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  ExternalLink,
  FileCheck2,
  Loader2,
  MapPin,
  MessageSquare,
  RefreshCw,
  Send,
  ShieldAlert,
  TrendingDown,
  TrendingUp,
  X,
} from "lucide-react";
import { api, FatorExplicativo } from "../api";
import {
  FunnelStatusLabel,
  OperacaoLabel,
  PriorityBadge,
  RiscoText,
  RolloutBadge,
} from "./StatusBadges";

interface Props {
  restauranteId: number | null;
  onClose: () => void;
  onMutated: (message: string, type?: "success" | "error") => void;
  onOpenInbox?: (restauranteId: number) => void;
}

export const PartnerDrawer: React.FC<Props> = ({
  restauranteId,
  onClose,
  onMutated,
  onOpenInbox,
}) => {
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<any>(null);
  const [revalResult, setRevalResult] = useState<any>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [selectedFunnel, setSelectedFunnel] = useState("convite_lido");
  const [crmNotes, setCrmNotes] = useState("");
  const [crmStage, setCrmStage] = useState("Convite Enviado");
  const [crmOperator, setCrmOperator] = useState("");
  const [crmStagesList, setCrmStagesList] = useState<string[]>([]);
  const [crmOperatorsList, setCrmOperatorsList] = useState<string[]>([]);

  const loadDetail = async (id: number) => {
    setLoading(true);
    try {
      const [res, meta] = await Promise.all([api.getRestaurante(id), api.crmMeta()]);
      setData(res);
      setCrmStagesList((meta.stages || []).map((s) => s.title));
      setCrmOperatorsList(meta.operators || []);
      const lead = res.restaurante?.crm_lead;
      setCrmNotes(lead?.notes || "");
      setCrmStage(lead?.stage || "Convite Enviado");
      setCrmOperator(lead?.assigned_operator || "");
    } catch (err: any) {
      onMutated(err.message || "Erro ao carregar ficha comercial.", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setRevalResult(null);
    if (restauranteId) {
      loadDetail(restauranteId);
    } else {
      setData(null);
    }
  }, [restauranteId]);

  if (!restauranteId) return null;

  const rest = data?.restaurante;
  const enrichment = data?.enrichment;
  const fatores: FatorExplicativo[] = rest?.fatores_explicativos || [];

  const handleVistoria = async (mode: "atual" | "sem_salao" | "salao_confirmado") => {
    if (!rest) return;
    setBusyAction(mode);
    try {
      let override: Record<string, unknown> | null = null;
      if (mode === "sem_salao") {
        override = {
          sinais_maps_status: "sem_atendimento_local",
          maps_fotos_salao_detectadas: 0,
          is_dark_kitchen: true,
          possui_espaco_fisico: false,
          capacidade_lugares: 0,
        };
      } else if (mode === "salao_confirmado") {
        override = {
          sinais_maps_status: "confirmado_salao",
          maps_fotos_salao_detectadas: 18,
          is_dark_kitchen: false,
          possui_espaco_fisico: true,
          capacidade_lugares: Math.max(45, Number(rest.capacidade_lugares || 0)),
          cnpj_sede_bate_endereco: true,
        };
      }
      const res = await api.revalidate(rest.id, override, false);
      setRevalResult(res);
      onMutated(`Vistoria atualizada: aderência recalculada para ${res.depois.score_fit.toFixed(1)} pts.`);
    } catch (err: any) {
      onMutated(err.message || "Erro ao atualizar vistoria.", "error");
    } finally {
      setBusyAction(null);
    }
  };

  const handleProspect = async () => {
    if (!rest) return;
    setBusyAction("prospect");
    try {
      const res = await api.prospect(rest.id, true);
      await loadDetail(rest.id);
      if (res.disparado) {
        onMutated(`Convite de adesão enviado via WhatsApp Business para ${rest.nome_fantasia}.`);
      } else {
        onMutated(`Envio bloqueado: ${res.motivo_bloqueio}`, "error");
      }
    } catch (err: any) {
      onMutated(err.message || "Erro no envio do convite.", "error");
    } finally {
      setBusyAction(null);
    }
  };

  const handleAdvanceFunnel = async () => {
    if (!rest) return;
    setBusyAction("funnel");
    try {
      await api.advanceFunnel(rest.id, selectedFunnel, "Atualização comercial no console interno");
      await loadDetail(rest.id);
      onMutated(`Etapa comercial atualizada para "${FunnelStatusLabel[selectedFunnel] || selectedFunnel}".`);
    } catch (err: any) {
      onMutated(err.message || "Erro ao atualizar etapa comercial.", "error");
    } finally {
      setBusyAction(null);
    }
  };

  const scoreVal = Number(rest?.score_fit ?? 0);

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/45 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
      aria-label="Ficha Comercial do Restaurante"
    >
      <div className="relative flex h-full w-full max-w-3xl flex-col overflow-hidden bg-[#F7F7F7] shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-4 border-b border-[#EBEBEB] bg-white px-6 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="tabular-nums text-xs font-bold text-[#717171]">
                {rest?.codigo_parceiro || `#${restauranteId}`}
              </span>
              {rest && <RolloutBadge status={rest.status_rollout} />}
              {rest && <PriorityBadge faixa={rest.faixa_prioridade} />}
            </div>
            <h2 className="mt-1 truncate font-display text-xl font-extrabold text-[#1A1A1A]">
              {rest ? rest.nome_fantasia : "Carregando estabelecimento..."}
            </h2>
            {rest && (
              <p className="mt-0.5 text-xs text-[#717171]">
                {rest.categoria_culinaria} · {rest.bairro}, {rest.cidade}/{rest.uf} · CNPJ {rest.cnpj_sintetico}
              </p>
            )}
          </div>

          <div className="flex shrink-0 items-center gap-2">
            {rest && (
              <a
                href={`/parceiro?loja=${rest.id}`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#DCDCDC] bg-white px-3 py-2 text-xs font-bold text-[#1A1A1A] transition hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
              >
                Ver como Parceiro
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Fechar ficha comercial"
              className="cursor-pointer rounded-xl border border-[#EBEBEB] bg-white p-2 text-[#717171] hover:bg-[#F7F7F7] hover:text-[#1A1A1A]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Corpo */}
        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {loading || !rest ? (
            <div className="flex h-64 items-center justify-center gap-2 text-sm text-[#717171]">
              <Loader2 className="h-5 w-5 animate-spin text-[#EA1D2C]" />
              Carregando informações comerciais...
            </div>
          ) : (
            <>
              {/* Score & Métricas da Unidade */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                <div className="ifood-card flex items-center gap-4 p-4">
                  <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full border-4 border-[#FEF2F2] bg-white">
                    <span className="tabular-nums font-display text-xl font-extrabold text-[#EA1D2C]">
                      {scoreVal.toFixed(0)}
                    </span>
                  </div>
                  <div>
                    <p className="text-xs font-semibold text-[#717171]">Índice de Aderência</p>
                    <p className="mt-0.5 text-sm font-bold text-[#1A1A1A]">
                      {scoreVal >= 70 ? "Alta aderência" : scoreVal >= 45 ? "Aderência moderada" : "Baixa aderência"}
                    </p>
                    <div className="mt-0.5">
                      <RiscoText risco={rest.risco_canibalizacao} />
                    </div>
                  </div>
                </div>

                <div className="ifood-card col-span-2 grid grid-cols-2 gap-3 p-4 sm:grid-cols-4">
                  <div>
                    <p className="text-[11px] font-medium text-[#717171]">Pedidos / mês</p>
                    <p className="tabular-nums mt-0.5 font-display text-base font-bold text-[#1A1A1A]">
                      {Number(rest.pedidos_delivery_mes).toLocaleString("pt-BR")}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] font-medium text-[#717171]">Ticket Médio</p>
                    <p className="tabular-nums mt-0.5 font-display text-base font-bold text-[#1A1A1A]">
                      R$ {Number(rest.ticket_medio_delivery).toFixed(0)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] font-medium text-[#717171]">Ociosidade Vale</p>
                    <p className="tabular-nums mt-0.5 font-display text-base font-bold text-emerald-700">
                      {Number(rest.ociosidade_janela_vales_pct).toFixed(0)}%
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] font-medium text-[#717171]">Carga Pico</p>
                    <p
                      className={`tabular-nums mt-0.5 font-display text-base font-bold ${
                        Number(rest.sobrecarga_pico_pct) >= 82 ? "text-[#EA1D2C]" : "text-[#1A1A1A]"
                      }`}
                    >
                      {Number(rest.sobrecarga_pico_pct).toFixed(0)}%
                    </p>
                  </div>
                  <div className="col-span-2 sm:col-span-4 border-t border-[#F0F0F0] pt-2 text-xs text-[#717171]">
                    {OperacaoLabel[rest.tipo_operacao] || rest.tipo_operacao} · {rest.capacidade_lugares} lugares · Nota iFood{" "}
                    <strong className="text-[#1A1A1A]">{Number(rest.nota_media_ifood).toFixed(2)}</strong>
                    {rest.status_adesao === "adepto" && (
                      <>
                        {" · "}
                        <strong className={rest.divulga_no_salao ? "text-emerald-700" : "text-amber-700"}>
                          {rest.divulga_no_salao ? "Divulga no salão" : "Sem divulgação no salão"}
                        </strong>
                      </>
                    )}
                  </div>
                </div>
              </div>

              {/* Fatores Determinantes */}
              <div className="ifood-card p-5">
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <h3 className="font-display text-sm font-bold text-[#1A1A1A]">
                      Fatores Determinantes da Qualificação
                    </h3>
                    <p className="text-xs text-[#717171]">
                      Principais sinais operacionais e físicos que compõem o índice deste parceiro
                    </p>
                  </div>
                  {rest.motivo_bloqueio_regra && (
                    <span className="inline-flex items-center gap-1 rounded-lg bg-[#FEF2F2] px-2.5 py-1 text-xs font-bold text-[#C81422]">
                      <ShieldAlert className="h-3.5 w-3.5" />
                      Bloqueio Operacional
                    </span>
                  )}
                </div>

                <div className="mt-4 space-y-2">
                  {fatores.map((f, i) => {
                    const isBlock = f.direcao === "bloqueio";
                    const isPos = f.direcao === "positivo";
                    const widthPct = Math.min(100, Math.max(8, Math.abs(f.impacto) * 4));
                    return (
                      <div key={`${f.feature}-${i}`} className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-2.5">
                        <div className="flex items-center justify-between gap-2 text-xs">
                          <span className="flex items-center gap-1.5 font-semibold text-[#1A1A1A]">
                            {isBlock ? (
                              <ShieldAlert className="h-3.5 w-3.5 text-[#EA1D2C]" />
                            ) : isPos ? (
                              <TrendingUp className="h-3.5 w-3.5 text-emerald-600" />
                            ) : (
                              <TrendingDown className="h-3.5 w-3.5 text-[#EA1D2C]" />
                            )}
                            {f.descricao}
                          </span>
                          <span
                            className={`tabular-nums font-bold ${
                              isBlock || !isPos ? "text-[#C81422]" : "text-emerald-700"
                            }`}
                          >
                            {isBlock ? "Inelegível" : `${f.impacto > 0 ? "+" : ""}${f.impacto.toFixed(1)} pts`}
                          </span>
                        </div>
                        <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-neutral-200">
                          <div
                            className={`h-full rounded-full ${
                              isBlock || !isPos ? "bg-[#EA1D2C]" : "bg-emerald-500"
                            }`}
                            style={{ width: `${widthPct}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Verificação Cadastral e Física (Maps + Receita) */}
              <div className="ifood-card p-5">
                <h3 className="font-display text-sm font-bold text-[#1A1A1A]">
                  Verificação Cadastral e Física (Google Maps & Receita Federal)
                </h3>
                <p className="mt-0.5 text-xs text-[#717171]">
                  Conferência pré-abordagem para confirmar atendimento presencial e consistência de endereço
                </p>

                {enrichment && (
                  <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-3.5 text-xs">
                      <p className="flex items-center gap-1.5 font-bold text-[#1A1A1A]">
                        <MapPin className="h-3.5 w-3.5 text-[#EA1D2C]" />
                        Sinais de Atendimento Local (Maps)
                      </p>
                      <dl className="mt-2 space-y-1 text-[#3E3E3E]">
                        <div className="flex justify-between">
                          <dt className="text-[#717171]">Situação:</dt>
                          <dd className="font-semibold">{enrichment.google_maps.sinais_maps_status}</dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-[#717171]">Atendimento no local:</dt>
                          <dd className="font-semibold">{enrichment.google_maps.dine_in ? "Confirmado" : "Ausente"}</dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-[#717171]">Fotos de salão:</dt>
                          <dd className="tabular-nums font-semibold">{enrichment.google_maps.maps_fotos_salao_detectadas}</dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-[#717171]">Avaliações:</dt>
                          <dd className="tabular-nums font-semibold">
                            {enrichment.google_maps.maps_nota} ({enrichment.google_maps.maps_total_avaliacoes})
                          </dd>
                        </div>
                      </dl>
                    </div>

                    <div className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-3.5 text-xs">
                      <p className="flex items-center gap-1.5 font-bold text-[#1A1A1A]">
                        <Building2 className="h-3.5 w-3.5 text-[#EA1D2C]" />
                        Validação Cadastral (CNPJ)
                      </p>
                      <dl className="mt-2 space-y-1 text-[#3E3E3E]">
                        <div className="flex justify-between">
                          <dt className="text-[#717171]">CNAE Principal:</dt>
                          <dd className="tabular-nums font-semibold">{enrichment.cnpj_receita.cnae_principal}</dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-[#717171]">Sede bate com endereço:</dt>
                          <dd
                            className={`font-semibold ${
                              enrichment.cnpj_receita.cnpj_sede_bate_endereco ? "text-emerald-700" : "text-amber-700"
                            }`}
                          >
                            {enrichment.cnpj_receita.cnpj_sede_bate_endereco ? "Confirmado" : "Divergente"}
                          </dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-[#717171]">Aderência de endereço:</dt>
                          <dd className="tabular-nums font-semibold">
                            {enrichment.cnpj_receita.similaridade_endereco_pct}%
                          </dd>
                        </div>
                        <div className="truncate pt-1 text-[11px] text-[#717171]" title={enrichment.cnpj_receita.endereco_ifood}>
                          {enrichment.cnpj_receita.endereco_ifood}
                        </div>
                      </dl>
                    </div>
                  </div>
                )}

                <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-[#F0F0F0] pt-3">
                  <span className="text-[11px] font-bold text-[#717171]">Atualizar vistoria:</span>
                  <button
                    type="button"
                    disabled={busyAction !== null}
                    onClick={() => handleVistoria("atual")}
                    className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-semibold text-[#1A1A1A] hover:bg-[#F7F7F7]"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${busyAction === "atual" ? "animate-spin" : ""}`} />
                    Revalidar Ficha
                  </button>
                  <button
                    type="button"
                    disabled={busyAction !== null}
                    onClick={() => handleVistoria("sem_salao")}
                    className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-red-200 bg-[#FEF2F2] px-3 py-1.5 text-xs font-semibold text-[#C81422] hover:bg-red-100"
                  >
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Marcar sem Salão
                  </button>
                  <button
                    type="button"
                    disabled={busyAction !== null}
                    onClick={() => handleVistoria("salao_confirmado")}
                    className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
                  >
                    <FileCheck2 className="h-3.5 w-3.5" />
                    Confirmar Salão + CNPJ
                  </button>
                </div>

                {revalResult && (
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#F8C5CC] bg-[#FEF2F2] p-3 text-xs">
                    <span className="font-bold text-[#1A1A1A]">Recálculo após vistoria:</span>
                    <div className="flex items-center gap-2 tabular-nums">
                      <span className="text-[#717171]">
                        Antes: <strong>{revalResult.antes?.score_fit?.toFixed(1)}</strong>
                      </span>
                      <ArrowRight className="h-3.5 w-3.5 text-[#EA1D2C]" />
                      <span className="font-bold text-[#EA1D2C]">
                        Depois: {revalResult.depois.score_fit.toFixed(1)} ({revalResult.depois.faixa_prioridade})
                      </span>
                    </div>
                  </div>
                )}
              </div>

              {/* Acompanhamento CRM & Observações Internas */}
              <div className="ifood-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-display text-sm font-bold text-[#1A1A1A]">
                      Acompanhamento CRM & Observações
                    </h3>
                    <p className="text-xs text-[#717171]">
                      Atribuição de atendimento, etapa no Kanban e notas internas sincronizadas
                    </p>
                  </div>
                  {onOpenInbox && rest.crm_lead && (
                    <button
                      type="button"
                      onClick={() => {
                        onClose();
                        onOpenInbox(rest.id);
                      }}
                      className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-[#FEF2F2] px-3 py-1.5 text-xs font-bold text-[#C81422] hover:bg-[#EA1D2C] hover:text-white"
                    >
                      <MessageSquare className="h-3.5 w-3.5" />
                      Abrir no Inbox
                    </button>
                  )}
                </div>

                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-[11px] font-bold text-[#717171]">
                      Atendente Responsável
                    </label>
                    <select
                      value={crmOperator}
                      onChange={(e) => setCrmOperator(e.target.value)}
                      className="ifood-input text-xs font-semibold"
                    >
                      <option value="">Sem responsável (Caixa Geral)</option>
                      {crmOperatorsList.map((op) => (
                        <option key={op} value={op}>
                          {op}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-[11px] font-bold text-[#717171]">
                      Etapa no Funil Kanban
                    </label>
                    <select
                      value={crmStage}
                      onChange={(e) => setCrmStage(e.target.value)}
                      className="ifood-input text-xs font-semibold"
                    >
                      {(crmStagesList.length ? crmStagesList : ["Convite Enviado", "Em Diagnóstico", "Proposta & Termos", "Ativo no Comer Fora", "Convite Recusado"]).map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="mt-3">
                  <label className="mb-1 block text-[11px] font-bold text-[#717171]">
                    Observações do Analista
                  </label>
                  <textarea
                    rows={3}
                    value={crmNotes}
                    onChange={(e) => setCrmNotes(e.target.value)}
                    placeholder="Registre observações comerciais, horário ideal de contato ou detalhes do salão..."
                    className="w-full resize-none rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] p-3 text-xs text-[#1A1A1A] focus:border-[#1A1A1A] focus:bg-white focus:outline-none"
                  />
                  <div className="mt-2 flex justify-end">
                    <button
                      type="button"
                      disabled={busyAction !== null}
                      onClick={async () => {
                        setBusyAction("crm_save");
                        try {
                          await api.crmUpdateLead(rest.id, {
                            stage: crmStage,
                            assigned_operator: crmOperator || null,
                            notes: crmNotes,
                          });
                          await loadDetail(rest.id);
                          onMutated("Observações e etapa CRM salvas com sucesso.");
                        } catch (err: any) {
                          onMutated(err.message || "Erro ao salvar CRM.", "error");
                        } finally {
                          setBusyAction(null);
                        }
                      }}
                      className="cursor-pointer rounded-xl bg-[#18181B] px-4 py-2 text-xs font-bold text-white hover:bg-zinc-800 disabled:opacity-50"
                    >
                      Salvar Observações & CRM
                    </button>
                  </div>
                </div>
              </div>

              {/* Abordagem Comercial & Histórico */}
              <div className="ifood-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="font-display text-sm font-bold text-[#1A1A1A]">
                      Abordagem Comercial (WhatsApp Business)
                    </h3>
                    <p className="text-xs text-[#717171]">
                      Dispara convite de diagnóstico personalizado para o parceiro elegível
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={busyAction !== null}
                    onClick={handleProspect}
                    className="ifood-btn-primary"
                  >
                    {busyAction === "prospect" ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Send className="h-4 w-4" />
                    )}
                    Enviar Convite de Adesão
                  </button>
                </div>

                <div className="mt-4 flex flex-wrap items-center gap-2 rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-3">
                  <span className="text-xs font-semibold text-[#3E3E3E]">Atualizar etapa do funil:</span>
                  <select
                    aria-label="Nova etapa do funil"
                    value={selectedFunnel}
                    onChange={(e) => setSelectedFunnel(e.target.value)}
                    className="rounded-lg border border-[#DCDCDC] bg-white px-2.5 py-1.5 text-xs font-medium text-[#1A1A1A]"
                  >
                    <option value="convite_lido">Convite visualizado</option>
                    <option value="diagnostico_iniciado">Diagnóstico aberto</option>
                    <option value="simulacao_concluida">Projeção concluída</option>
                    <option value="ativado_comer_fora">Ativo no Comer Fora</option>
                    <option value="recusado">Sem interesse no momento</option>
                  </select>
                  <button
                    type="button"
                    disabled={busyAction !== null}
                    onClick={handleAdvanceFunnel}
                    className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#1A1A1A] hover:bg-[#F0F0F0]"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                    Salvar Etapa
                  </button>
                </div>

                <div className="mt-4 space-y-2">
                  <p className="text-xs font-bold text-[#3E3E3E]">
                    Linha do tempo ({rest.eventos_prospeccao?.length || 0} registros)
                  </p>
                  {(!rest.eventos_prospeccao || rest.eventos_prospeccao.length === 0) ? (
                    <p className="rounded-xl border border-dashed border-[#DCDCDC] p-4 text-center text-xs text-[#717171]">
                      Nenhuma abordagem registrada ainda para esta loja.
                    </p>
                  ) : (
                    rest.eventos_prospeccao.slice(0, 6).map((ev: any) => (
                      <div key={ev.id} className="rounded-xl border border-[#EBEBEB] bg-white p-3 text-xs">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="flex items-center gap-1.5 font-bold text-[#1A1A1A]">
                            <MessageSquare className="h-3.5 w-3.5 text-[#EA1D2C]" />
                            {FunnelStatusLabel[ev.status_funil] || ev.status_funil}
                          </span>
                          <span className="tabular-nums text-[11px] text-[#717171]">
                            {new Date(ev.criado_em).toLocaleString("pt-BR")}
                          </span>
                        </div>
                        {ev.mensagem_enviada && (
                          <p className="mt-1.5 rounded-lg bg-[#F7F7F7] p-2.5 text-[#3E3E3E]">
                            “{ev.mensagem_enviada}”
                          </p>
                        )}
                        {ev.resposta_parceiro && (
                          <p className="mt-1 text-[#717171]">Observação: {ev.resposta_parceiro}</p>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
