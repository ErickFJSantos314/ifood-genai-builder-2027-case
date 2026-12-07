import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Flame,
  Lightbulb,
  ListChecks,
  MessageCircle,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Target,
} from "lucide-react";
import { BagzinhoAvatar } from "./BagzinhoAvatar";
import { ElegibilidadeLabel } from "./StatusBadges";

interface ChecklistItem {
  id: string;
  fase_ordem?: number;
  fase_nome?: string;
  prazo_dias?: number;
  prazo_foco?: string;
  titulo: string;
  descricao: string;
  por_que_importa?: string;
  criterio_pronto?: string;
  passo_a_passo?: string[];
  dica_ouro?: string;
  concluido?: boolean;
}

interface MacroPhase {
  ordem: number;
  id: string;
  titulo: string;
  foco_curto: string;
}

interface Props {
  restaurante: any;
  eligibility: any;
  plano: any;
  savingPlan: boolean;
  onToggleStep: (stepId: string, done: boolean) => void;
  onRegeneratePlan: () => void;
  onAskBagzinho: (question: string) => void;
}

const ESTAGIO_LABELS: Record<string, string> = {
  diagnostico: "Diagnóstico Inicial",
  preparacao_salao: "Preparação do Salão",
  piloto_janelas_ociosas: "Piloto em Horários Calmos",
  operacao_ativa: "Operação Presencial Ativa",
  otimizacao_recorrencia: "Otimização no Delivery",
};

export const PartnerImplementationPlanTab: React.FC<Props> = ({
  restaurante,
  eligibility,
  plano,
  savingPlan,
  onToggleStep,
  onRegeneratePlan,
  onAskBagzinho,
}) => {
  const playbook = plano?.playbook_ativo || null;
  const checklist: ChecklistItem[] = Array.isArray(playbook?.checklist)
    ? playbook.checklist
    : [];

  const statusEleg = String(
    eligibility?.status_elegibilidade || plano?.status_elegibilidade || "pronto_salao_completo"
  );
  const elegMeta = ElegibilidadeLabel[statusEleg] || {
    titulo: "Diagnóstico da Unidade",
    desc: "",
    tone: "neutral" as const,
  };

  const defaultPhases: MacroPhase[] =
    statusEleg === "nao_elegivel_dark_kitchen"
      ? [
          { ordem: 1, id: "fase_1", titulo: "Blindagem 100% Delivery", foco_curto: "Sem salão presencial" },
          { ordem: 2, id: "fase_2", titulo: "Janelas Calmas no App", foco_curto: "Demanda intermediária" },
          { ordem: 3, id: "fase_3", titulo: "Padrão de Expedição & SLA", foco_curto: "Qualidade no pico" },
          { ordem: 4, id: "fase_4", titulo: "Recompra Delivery", foco_curto: "Fidelização no app" },
        ]
      : statusEleg === "aguardando_praca"
        ? [
            { ordem: 1, id: "fase_1", titulo: "Pré-Cadastro Regional", foco_curto: "Reserva na fila local" },
            { ordem: 2, id: "fase_2", titulo: "Estabilidade de Preparo & SLA", foco_curto: "Meta operacional" },
            { ordem: 3, id: "fase_3", titulo: "Estrutura Física & Fachada", foco_curto: "Sinais de atendimento" },
            { ordem: 4, id: "fase_4", titulo: "Prontidão para Abertura", foco_curto: "Ativação na onda" },
          ]
        : [
            { ordem: 1, id: "fase_1", titulo: "Base & Proteção da Cozinha", foco_curto: "Regras & SLA do delivery" },
            { ordem: 2, id: "fase_2", titulo: "Janelas Calmas & Piloto", foco_curto: "Mesas em horário ocioso" },
            { ordem: 3, id: "fase_3", titulo: "Ativação no Salão & QR", foco_curto: "Display e equipe alinhada" },
            { ordem: 4, id: "fase_4", titulo: "Escala & Giftback", foco_curto: "Retorno e auditoria" },
          ];

  const fases: MacroPhase[] =
    Array.isArray(playbook?.fases_macro) && playbook.fases_macro.length >= 4
      ? playbook.fases_macro
      : defaultPhases;

  const totalEtapas = checklist.length;
  const concluidasCount = checklist.filter((i) => Boolean(i.concluido)).length;
  const progressPct =
    totalEtapas > 0
      ? Math.round((concluidasCount / totalEtapas) * 100)
      : Math.round(Number(plano?.progresso_pct || 0));

  const firstPending = checklist.find((i) => !i.concluido) || null;
  const currentPhaseOrder = firstPending
    ? Number(firstPending.fase_ordem || checklist.indexOf(firstPending) + 1)
    : fases.length;
  const activePhaseObj =
    fases.find((f) => f.ordem === currentPhaseOrder) || fases[fases.length - 1];

  const [focusedPhase, setFocusedPhase] = useState<number | null>(null);
  const [expandedSteps, setExpandedSteps] = useState<Record<string, boolean>>({});

  useEffect(() => {
    if (!checklist.length) return;
    setExpandedSteps((prev) => {
      if (Object.keys(prev).length > 0) return prev;
      const target = checklist.find((i) => !i.concluido) || checklist[0];
      return target ? { [target.id]: true } : {};
    });
  }, [restaurante?.id, checklist.length]);

  const toggleExpand = (id: string) => {
    setExpandedSteps((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleSelectPhase = (ordem: number) => {
    setFocusedPhase((prev) => (prev === ordem ? null : ordem));
    const matching = checklist.filter(
      (item, idx) => Number(item.fase_ordem || idx + 1) === ordem
    );
    if (matching.length > 0) {
      setExpandedSteps((prev) => ({ ...prev, [matching[0].id]: true }));
      const el = document.getElementById(`plan-step-${matching[0].id}`);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  };

  const isDarkKitchen = statusEleg === "nao_elegivel_dark_kitchen";
  const isWaitingPlaza = statusEleg === "aguardando_praca";
  const isHighPeak =
    statusEleg === "pronto_gradual_vales" || Number(restaurante?.sobrecarga_pico_pct || 0) >= 82;

  const isAiGenerated = playbook?.fonte_geracao === "gemini_ai";

  return (
    <div className="space-y-6">
      {/* 2.1 Cabeçalho & Ações Rápidas */}
      <div className="ifood-card p-6 space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1 space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                  elegMeta.tone === "success"
                    ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                    : elegMeta.tone === "warning"
                      ? "bg-amber-50 text-amber-800 border border-amber-200"
                      : elegMeta.tone === "danger"
                        ? "bg-red-50 text-[#C81422] border border-red-200"
                        : "bg-neutral-100 text-[#3E3E3E] border border-[#EBEBEB]"
                }`}
              >
                {elegMeta.titulo}
              </span>
              {plano?.estagio_plano && (
                <span className="rounded-full border border-[#EBEBEB] bg-[#FAFAFA] px-2.5 py-0.5 text-[11px] font-semibold text-[#3E3E3E]">
                  {ESTAGIO_LABELS[plano.estagio_plano] || plano.estagio_plano}
                </span>
              )}
              {playbook && (
                <span className="inline-flex items-center gap-1 rounded-full border border-[#F8C5CC] bg-[#FEF2F2]/70 px-2.5 py-0.5 text-[11px] font-semibold text-[#C81422]">
                  <Sparkles className="h-3 w-3" />
                  {isAiGenerated ? "Roteiro personalizado por IA" : "Roteiro operacional estruturado"}
                </span>
              )}
            </div>

            <h2 className="font-display text-xl font-extrabold text-[#1A1A1A]">
              {playbook?.titulo || "Plano de Implantação Comer Fora"}
            </h2>
            <p className="max-w-3xl text-sm leading-relaxed text-[#717171]">
              {playbook?.objetivo ||
                "Ative o roteiro guiado da sua loja para acompanhar as etapas por fase sem comprometer o delivery."}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() =>
                onAskBagzinho(
                  `Estou na fase "${activePhaseObj?.titulo || "atual"}" do meu plano de implantação. Como devo executar o próximo passo protegendo meu delivery?`
                )
              }
              className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-[#F8C5CC] bg-[#FEF2F2] px-3.5 py-2 text-xs font-bold text-[#C81422] transition hover:bg-[#EA1D2C] hover:text-white"
            >
              <BagzinhoAvatar size="xs" showStatusDot />
              Tirar dúvida com o Bagzinho
            </button>
            <button
              type="button"
              disabled={savingPlan}
              onClick={onRegeneratePlan}
              className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-[#DCDCDC] bg-white px-3.5 py-2 text-xs font-bold text-[#1A1A1A] transition hover:border-[#EA1D2C] hover:text-[#EA1D2C] disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${savingPlan ? "animate-spin" : ""}`} />
              {plano ? "Atualizar Roteiro" : "Gerar Plano da Loja"}
            </button>
          </div>
        </div>

        {/* Barra de Progresso Viva */}
        <div className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold">
            <span className="flex items-center gap-2 text-[#1A1A1A]">
              <ListChecks className="h-4 w-4 text-[#EA1D2C]" />
              {totalEtapas > 0
                ? `${concluidasCount} de ${totalEtapas} etapas concluídas`
                : "Aguardando geração do roteiro da unidade"}
            </span>
            <span className="tabular-nums text-sm font-extrabold text-[#EA1D2C]">
              {progressPct}%
            </span>
          </div>
          <div className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full bg-neutral-200">
            <div
              className={`h-full rounded-full transition-all duration-300 ${
                progressPct === 100 ? "bg-emerald-600" : "bg-[#EA1D2C]"
              }`}
              style={{ width: `${Math.min(100, progressPct)}%` }}
            />
          </div>
        </div>
      </div>

      {/* 2.2 Faixa "Acompanhamento Ativo pelo Bagzinho" + Regra de Proteção da Cozinha */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="flex flex-col justify-between gap-3 rounded-2xl border border-[#F8C5CC] bg-[#FEF2F2]/60 p-4 sm:flex-row sm:items-center lg:col-span-6">
          <div className="flex items-start gap-3">
            <BagzinhoAvatar size="md" showStatusDot className="mt-0.5" />
            <div className="text-xs">
              <p className="font-extrabold text-[#1A1A1A]">
                Acompanhamento ativo pelo Bagzinho
              </p>
              {firstPending ? (
                <p className="mt-1 leading-relaxed text-[#3E3E3E]">
                  Você está na <strong>Fase {currentPhaseOrder}: {activePhaseObj?.titulo}</strong>.{" "}
                  Próximo passo recomendado: <strong>{firstPending.titulo}</strong>.
                </p>
              ) : totalEtapas > 0 ? (
                <p className="mt-1 leading-relaxed text-emerald-900 font-semibold">
                  Parabéns! Todas as {totalEtapas} etapas do roteiro foram concluídas com segurança operacional.
                </p>
              ) : (
                <p className="mt-1 leading-relaxed text-[#3E3E3E]">
                  Clique em <strong>Gerar Plano da Loja</strong> para montar as etapas personalizadas da sua operação.
                </p>
              )}
            </div>
          </div>
          <span className="tabular-nums self-start sm:self-center shrink-0 rounded-lg border border-[#F8C5CC] bg-white px-3 py-1.5 text-xs font-extrabold text-[#C81422]">
            {progressPct}% concluído
          </span>
        </div>

        <div
          className={`flex items-start gap-3 rounded-2xl border p-4 text-xs lg:col-span-6 ${
            isDarkKitchen
              ? "border-red-200 bg-red-50/80 text-[#7F1D1D]"
              : isHighPeak
                ? "border-amber-200 bg-amber-50/80 text-amber-950"
                : isWaitingPlaza
                  ? "border-sky-200 bg-sky-50/80 text-sky-950"
                  : "border-emerald-200 bg-emerald-50/70 text-emerald-950"
          }`}
        >
          {isDarkKitchen ? (
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#EA1D2C]" />
          ) : isHighPeak ? (
            <Flame className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          ) : isWaitingPlaza ? (
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-sky-600" />
          ) : (
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
          )}
          <div>
            <p className="font-extrabold uppercase tracking-wide text-[11px]">
              Regra de Proteção da Cozinha
            </p>
            <p className="mt-1 leading-relaxed font-medium">
              {playbook?.diretriz_anti_canibalizacao ||
                (isDarkKitchen
                  ? "Cozinha exclusiva para delivery sem estrutura física de salão: reservas presenciais permanecem bloqueadas para evitar atrito com clientes."
                  : isHighPeak
                    ? "Pico noturno elevado: travar check-ins entre 19h e 21h30 e operar somente em janelas ociosas até estabilização do SLA."
                    : isWaitingPlaza
                      ? `Praça ${restaurante?.cidade || ""} ainda fora da janela ativa de rollout: mantenha SLA estável e cadastro atualizado para entrar na próxima onda.`
                      : "Limitar capacidade inicial no salão e priorizar horários calmos para preservar 100% do SLA de entrega.")}
            </p>
          </div>
        </div>
      </div>

      {/* 2.3 Fluxo Visual de Fases (Stepper / Pipeline Horizontal) */}
      <div className="ifood-card p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-display text-sm font-extrabold text-[#1A1A1A]">
              Jornada de Implantação por Fases
            </h3>
            <p className="text-xs text-[#717171]">
              Clique em qualquer fase para ir direto ao card correspondente e abrir o passo a passo
            </p>
          </div>
          {focusedPhase !== null && (
            <button
              type="button"
              onClick={() => setFocusedPhase(null)}
              className="cursor-pointer text-xs font-bold text-[#EA1D2C] hover:underline"
            >
              Mostrar todas as fases
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {fases.map((fase, idx) => {
            const phaseSteps = checklist.filter(
              (item, sIdx) => Number(item.fase_ordem || sIdx + 1) === fase.ordem
            );
            const phaseDone = phaseSteps.filter((s) => Boolean(s.concluido)).length;
            const phaseTotal = phaseSteps.length;

            let phaseStatus: "Concluída" | "Em andamento" | "Próxima" = "Próxima";
            if (phaseTotal > 0 && phaseDone === phaseTotal) {
              phaseStatus = "Concluída";
            } else if (fase.ordem === currentPhaseOrder || phaseDone > 0) {
              phaseStatus = "Em andamento";
            }

            const isSelected = focusedPhase === fase.ordem;

            return (
              <button
                key={fase.id}
                type="button"
                onClick={() => handleSelectPhase(fase.ordem)}
                className={`relative flex cursor-pointer flex-col justify-between rounded-xl border p-3.5 text-left transition ${
                  isSelected
                    ? "border-[#EA1D2C] bg-[#FEF2F2]/70 ring-1 ring-[#EA1D2C]"
                    : phaseStatus === "Concluída"
                      ? "border-emerald-200 bg-emerald-50/50 hover:border-emerald-300"
                      : phaseStatus === "Em andamento"
                        ? "border-[#F8C5CC] bg-white hover:border-[#EA1D2C]"
                        : "border-[#EBEBEB] bg-[#FAFAFA] hover:border-[#DCDCDC]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-extrabold ${
                      phaseStatus === "Concluída"
                        ? "bg-emerald-600 text-white"
                        : phaseStatus === "Em andamento"
                          ? "bg-[#EA1D2C] text-white"
                          : "bg-neutral-200 text-[#3E3E3E]"
                    }`}
                  >
                    {phaseStatus === "Concluída" ? <Check className="h-3.5 w-3.5" /> : idx + 1}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                      phaseStatus === "Concluída"
                        ? "bg-emerald-100 text-emerald-800"
                        : phaseStatus === "Em andamento"
                          ? "bg-[#FEF2F2] text-[#C81422]"
                          : "bg-neutral-200/80 text-[#717171]"
                    }`}
                  >
                    {phaseStatus}
                  </span>
                </div>

                <div className="mt-2.5">
                  <p className="text-xs font-extrabold text-[#1A1A1A]">{fase.titulo}</p>
                  <p className="mt-0.5 text-[11px] text-[#717171]">{fase.foco_curto}</p>
                </div>

                <div className="mt-2.5 flex items-center justify-between border-t border-black/5 pt-2 text-[11px]">
                  <span className="tabular-nums font-bold text-[#3E3E3E]">
                    {phaseTotal > 0 ? `${phaseDone}/${phaseTotal} concluídas` : "A iniciar"}
                  </span>
                  <span className="font-semibold text-[#EA1D2C]">Ver etapa</span>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* 2.4 Cards de Etapas com Descrição Elaborada e "Como fazer (Step-by-Step)" */}
      {plano && checklist.length > 0 ? (
        <div className="space-y-4">
          {checklist
            .filter(
              (item, idx) =>
                focusedPhase === null || Number(item.fase_ordem || idx + 1) === focusedPhase
            )
            .map((item, idx) => {
              const done = Boolean(item.concluido);
              const phaseNum = Number(item.fase_ordem || idx + 1);
              const phaseTitle =
                item.fase_nome ||
                fases.find((f) => f.ordem === phaseNum)?.titulo ||
                `Fase ${phaseNum}`;
              const isOpen = Boolean(expandedSteps[item.id]);
              const stepsList = Array.isArray(item.passo_a_passo) ? item.passo_a_passo : [];

              return (
                <div
                  key={item.id}
                  id={`plan-step-${item.id}`}
                  className={`ifood-card overflow-hidden transition ${
                    done
                      ? "border-emerald-200 bg-emerald-50/20"
                      : phaseNum === currentPhaseOrder
                        ? "border-[#F8C5CC] shadow-xs"
                        : "border-[#EBEBEB]"
                  }`}
                >
                  <div className="p-5 space-y-4">
                    {/* Linha superior: Checkbox + Título + Tags */}
                    <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                      <label className="flex flex-1 cursor-pointer items-start gap-3.5">
                        <input
                          type="checkbox"
                          checked={done}
                          disabled={savingPlan}
                          onChange={(e) => onToggleStep(item.id, e.target.checked)}
                          aria-label={`Marcar etapa ${item.titulo}`}
                          className="mt-1 h-4.5 w-4.5 shrink-0 accent-[#EA1D2C]"
                        />
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="rounded-md bg-[#18181B] px-2 py-0.5 text-[10px] font-bold text-white">
                              Fase {phaseNum} · {phaseTitle}
                            </span>
                            {(item.prazo_foco || item.prazo_dias) && (
                              <span className="tabular-nums inline-flex items-center gap-1 rounded-md bg-[#F7F7F7] px-2 py-0.5 text-[11px] font-bold text-[#3E3E3E]">
                                <Clock className="h-3 w-3 text-[#717171]" />
                                {item.prazo_foco || `Dia ${item.prazo_dias}`}
                              </span>
                            )}
                            {done && (
                              <span className="inline-flex items-center gap-1 rounded-md bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-800">
                                <CheckCircle2 className="h-3 w-3" />
                                Concluída
                              </span>
                            )}
                          </div>

                          <h4
                            className={`mt-2 font-display text-base font-extrabold ${
                              done ? "text-emerald-900 line-through" : "text-[#1A1A1A]"
                            }`}
                          >
                            {item.titulo}
                          </h4>
                          <p className="mt-1 text-xs leading-relaxed text-[#3E3E3E]">
                            {item.descricao}
                          </p>
                        </div>
                      </label>
                    </div>

                    {/* Blocos elaborados: Por que importa + Critério de pronto */}
                    {(item.por_que_importa || item.criterio_pronto) && (
                      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                        {item.por_que_importa && (
                          <div className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-3.5 text-xs">
                            <p className="font-extrabold text-[#1A1A1A]">
                              O que é e por que importa
                            </p>
                            <p className="mt-1 leading-relaxed text-[#3E3E3E]">
                              {item.por_que_importa}
                            </p>
                          </div>
                        )}
                        {item.criterio_pronto && (
                          <div className="rounded-xl border border-[#EBEBEB] bg-white p-3.5 text-xs">
                            <p className="flex items-center gap-1.5 font-extrabold text-[#1A1A1A]">
                              <Target className="h-3.5 w-3.5 text-[#EA1D2C]" />
                              Critério de pronto
                            </p>
                            <p className="mt-1 leading-relaxed text-[#3E3E3E]">
                              {item.criterio_pronto}
                            </p>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Botão Colapsável Step-by-Step + Atalho Bagzinho */}
                    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#F0F0F0] pt-3">
                      <button
                        type="button"
                        onClick={() => toggleExpand(item.id)}
                        className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#1A1A1A] transition hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
                      >
                        {isOpen ? (
                          <ChevronUp className="h-3.5 w-3.5" />
                        ) : (
                          <ChevronDown className="h-3.5 w-3.5" />
                        )}
                        {isOpen
                          ? "Ocultar como fazer (Step-by-Step)"
                          : `Como fazer no dia a dia (${stepsList.length || 3} passos)`}
                      </button>

                      <button
                        type="button"
                        onClick={() =>
                          onAskBagzinho(
                            `Na etapa "${item.titulo}", como posso executar na prática sem atrasar os pedidos do delivery?`
                          )
                        }
                        className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-bold text-[#717171] hover:text-[#EA1D2C]"
                      >
                        <MessageCircle className="h-3.5 w-3.5" />
                        Perguntar ao Bagzinho sobre esta etapa
                      </button>
                    </div>

                    {/* Bloco Expandido Step-by-Step + Dica de Ouro */}
                    {isOpen && (stepsList.length > 0 || item.dica_ouro) && (
                      <div className="space-y-3 rounded-xl border border-[#EBEBEB] bg-[#F9F9FA] p-4">
                        {stepsList.length > 0 && (
                          <div>
                            <p className="text-xs font-extrabold uppercase tracking-wide text-[#717171]">
                              Passo a passo prático de execução
                            </p>
                            <ol className="mt-2.5 space-y-2">
                              {stepsList.map((passo, pIdx) => (
                                <li
                                  key={pIdx}
                                  className="flex items-start gap-2.5 text-xs leading-relaxed text-[#1A1A1A]"
                                >
                                  <span className="tabular-nums mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#18181B] text-[10px] font-extrabold text-white">
                                    {pIdx + 1}
                                  </span>
                                  <span>{passo}</span>
                                </li>
                              ))}
                            </ol>
                          </div>
                        )}

                        {item.dica_ouro && (
                          <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 p-3 text-xs text-amber-950">
                            <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                            <div>
                              <span className="font-extrabold">Dica de ouro operacional: </span>
                              <span>{item.dica_ouro}</span>
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
        </div>
      ) : (
        <div className="ifood-card border-dashed p-8 text-center">
          <p className="text-sm font-semibold text-[#3E3E3E]">
            Sua loja ainda não iniciou o plano guiado de implantação.
          </p>
          <p className="mt-1 text-xs text-[#717171]">
            Gere agora o roteiro completo por fases adaptado à capacidade e ao horário da sua cozinha.
          </p>
          <button
            type="button"
            disabled={savingPlan}
            onClick={onRegeneratePlan}
            className="ifood-btn-primary mt-4 text-xs"
          >
            {savingPlan ? "Gerando roteiro..." : "Gerar Plano da Loja Agora"}
          </button>
        </div>
      )}
    </div>
  );
};
