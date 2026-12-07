import React from "react";

export const PriorityBadge: React.FC<{ faixa: string | null | undefined }> = ({ faixa }) => {
  switch (faixa) {
    case "1a_leva":
      return (
        <span className="inline-flex items-center rounded-full bg-[#FEF2F2] px-2.5 py-0.5 text-xs font-bold text-[#C81422]">
          1ª Leva Prioritária
        </span>
      );
    case "levas_seguintes":
      return (
        <span className="inline-flex items-center rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
          Levas Seguintes
        </span>
      );
    case "ja_adepto":
      return (
        <span className="inline-flex items-center rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
          Ativo no Comer Fora
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center rounded-full bg-neutral-100 px-2.5 py-0.5 text-xs font-medium text-[#717171]">
          Fora da Janela
        </span>
      );
  }
};

export const RolloutBadge: React.FC<{ status: string }> = ({ status }) => {
  const map: Record<string, { label: string; cls: string }> = {
    ativa: { label: "Praça Ativa", cls: "bg-emerald-50 text-emerald-800" },
    em_expansao: { label: "Em Expansão", cls: "bg-sky-50 text-sky-800" },
    planejada: { label: "Planejada", cls: "bg-amber-50 text-amber-800" },
    nao_disponivel: { label: "Indisponível", cls: "bg-neutral-100 text-[#717171]" },
  };
  const cfg = map[status] || { label: status, cls: "bg-neutral-100 text-[#717171]" };
  return (
    <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-semibold ${cfg.cls}`}>
      {cfg.label}
    </span>
  );
};

export const RiscoText: React.FC<{ risco: string | null | undefined }> = ({ risco }) => {
  if (risco === "alto") {
    return <span className="text-xs font-semibold text-[#C81422]">Pico elevado</span>;
  }
  if (risco === "moderado") {
    return <span className="text-xs font-semibold text-amber-700">Pico moderado</span>;
  }
  return <span className="text-xs font-medium text-emerald-700">Operação estável</span>;
};

export const OperacaoLabel: Record<string, string> = {
  salao_e_delivery: "Salão + Delivery",
  so_delivery_com_espaco: "Delivery com Salão",
  dark_kitchen: "Cozinha Exclusiva Delivery",
  balcao_retirada: "Balcão e Retirada",
};

export const FunnelStatusLabel: Record<string, string> = {
  elegivel_fila: "Fila de abordagem",
  convite_enviado: "Convite enviado",
  convite_lido: "Convite visualizado",
  diagnostico_iniciado: "Diagnóstico aberto",
  simulacao_concluida: "Projeção concluída",
  ativado_comer_fora: "Ativo no Comer Fora",
  recusado: "Sem interesse no momento",
  descartado_sem_fit: "Não elegível",
};

export const ElegibilidadeLabel: Record<
  string,
  { titulo: string; desc: string; tone: "success" | "warning" | "danger" | "neutral" }
> = {
  pronto_salao_completo: {
    titulo: "Elegível para Salão Completo",
    desc: "Sua unidade possui espaço físico validado, praça ativa e capacidade disponível para receber reservas, fila digital e Giftback.",
    tone: "success",
  },
  pronto_gradual_vales: {
    titulo: "Elegível com Ativação Gradual",
    desc: "Sua loja tem ótimo potencial de salão, mas opera com alta demanda no delivery à noite. Recomendamos iniciar pelos horários de menor movimento.",
    tone: "warning",
  },
  somente_fidelizacao_retirada: {
    titulo: "Confirmação Cadastral Pendente",
    desc: "Antes de liberar reservas de mesas, confirme as fotos do salão e o endereço comercial da unidade no seu cadastro.",
    tone: "warning",
  },
  nao_elegivel_dark_kitchen: {
    titulo: "Unidade Exclusiva para Delivery",
    desc: "Esta operação não conta com salão para atendimento presencial. Mantemos o foco total em performance e retenção no delivery.",
    tone: "danger",
  },
  aguardando_praca: {
    titulo: "Praça em Fase de Abertura",
    desc: "O iFood Comer Fora ainda está sendo preparado para a sua região. Seu pré-cadastro garante prioridade na abertura.",
    tone: "neutral",
  },
};
