export interface FatorExplicativo {
  feature: string;
  label?: string;
  direcao: "positivo" | "negativo" | "bloqueio";
  impacto: number;
  valor_atual?: string;
  descricao: string;
}

export interface RestauranteResumo {
  restaurante_id: number;
  codigo_parceiro: string;
  nome_fantasia: string;
  cnpj_sintetico: string;
  praca_id: number;
  praca_codigo: string;
  cidade: string;
  uf: string;
  status_rollout: "ativa" | "em_expansao" | "planejada" | "nao_disponivel";
  bairro: string;
  categoria_culinaria: string;
  status_adesao: "adepto" | "nao_adepto";
  tipo_operacao: "salao_e_delivery" | "so_delivery_com_espaco" | "dark_kitchen" | "balcao_retirada";
  is_dark_kitchen: boolean;
  possui_espaco_fisico: boolean;
  capacidade_lugares: number;
  sinais_maps_status: string;
  cnpj_sede_bate_endereco: boolean;
  ticket_medio_delivery: number;
  pedidos_delivery_mes: number;
  nota_media_ifood: number;
  taxa_recorrencia_clientes: number;
  ociosidade_janela_vales_pct: number;
  sobrecarga_pico_pct: number;
  divulga_no_salao: boolean;
  modelo_versao: string | null;
  probabilidade_fit: number | null;
  score_fit: number | null;
  faixa_prioridade: "1a_leva" | "levas_seguintes" | "nao_priorizar_agora" | "ja_adepto" | null;
  elegivel_regra_negocio: boolean | null;
  motivo_bloqueio_regra: string | null;
  risco_canibalizacao: "baixo" | "moderado" | "alto" | null;
  fatores_explicativos: FatorExplicativo[] | null;
  ultimo_status_prospeccao: string | null;
  ultimo_canal_prospeccao: string | null;
  ultima_leva_campanha: string | null;
  ultimo_evento_em: string | null;
  status_elegibilidade: string | null;
  estagio_plano: string | null;
  progresso_pct: number | null;
}

export interface PracaKpi {
  praca_id: number;
  praca_codigo: string;
  cidade: string;
  uf: string;
  regiao: string;
  status_rollout: string;
  densidade_usuarios_comer_fora: number;
  meta_usuarios_2028: number;
  total_restaurantes: number;
  total_adeptos: number;
  taxa_adesao_pct: number;
  adeptos_divulgam_salao: number;
  taxa_divulgacao_salao_pct: number | null;
  total_dark_kitchens: number;
  pct_dark_kitchens: number;
  nao_adeptos_com_espaco: number;
  qualificados_1a_leva: number;
  score_medio_nao_adeptos: number | null;
}

export interface OverviewResponse {
  resumo: {
    total_restaurantes: number;
    total_adeptos: number;
    total_nao_adeptos: number;
    adeptos_divulgam_salao: number;
    taxa_divulgacao_salao_pct: number;
    total_dark_kitchens: number;
    qualificados_1a_leva: number;
    qualificados_levas_seguintes: number;
    nao_adeptos_risco_alto: number;
    score_medio_1a_leva: number;
    convites_enviados: number;
    diagnosticos_iniciados: number;
    simulacoes_concluidas: number;
    ativacoes_confirmadas: number;
    bloqueios_sem_fit: number;
    usuarios_ativos_atuais: number;
    usuarios_base_2025: number;
    meta_usuarios_2028: number;
    sla_delivery_preservado_pct: number;
  };
  por_praca: PracaKpi[];
  serie_historica: Array<{
    data_referencia: string;
    total_adeptos: number;
    adeptos_divulgam_salao: number;
    convites_enviados: number;
    simulacoes_concluidas: number;
    ativacoes_confirmadas: number;
    usuarios_ativos_comer_fora_proj: number;
    sla_delivery_preservado_pct: number;
  }>;
  distribuicao_faixas: Array<{ faixa_prioridade: string; qtd: number; score_medio: number }>;
  distribuicao_risco: Array<{ risco_canibalizacao: string; qtd: number }>;
  model_metrics: {
    cv_5fold?: Record<string, { roc_auc: number; average_precision: number; f1_at_0_5: number; brier_score: number }>;
    top_permutation_importances?: Array<{ feature: string; label: string; importance_mean: number; importance_std: number }>;
    config?: Record<string, unknown>;
  };
}

export interface DemoPreset {
  preset_key: string;
  preset_label: string;
  preset_desc: string;
  restaurante_id: number;
  codigo_parceiro: string;
  nome_fantasia: string;
  cidade: string;
  praca_codigo: string;
  score_fit: number;
  faixa_prioridade: string;
}

export interface CrmStage {
  id: number;
  slug: string;
  title: string;
  color_hex: string;
  stage_order: number;
}

export interface CrmTemplate {
  name: string;
  label: string;
  category: string;
  allow_active: boolean;
  body: string;
}

export interface CannedResponse {
  id: number;
  shortcut: string;
  title: string;
  content: string;
  category: string;
}

export interface CrmLead {
  lead_id: number;
  restaurante_id: number;
  telefone_whatsapp: string;
  stage: string;
  assigned_operator: string | null;
  ticket_status: "unassigned" | "open" | "resolved";
  unread_count: number;
  tags: string[];
  notes: string;
  last_message: string | null;
  last_message_at: string | null;
  last_inbound_at: string | null;
  window_24h_open: boolean;
  codigo_parceiro: string;
  nome_fantasia: string;
  bairro: string;
  categoria_culinaria: string;
  tipo_operacao: string;
  status_adesao: string;
  divulga_no_salao: boolean;
  praca_codigo: string;
  cidade: string;
  uf: string;
  score_fit: number | null;
  faixa_prioridade: string | null;
  risco_canibalizacao: string | null;
}

export interface CrmMessage {
  id: number;
  restaurante_id: number;
  direction: "inbound" | "outbound";
  message_type: "text" | "template";
  template_name: string | null;
  content: string;
  status: string;
  operator_name: string | null;
  created_at: string;
}

export interface OnboardingAnswersPayload {
  formato_atendimento: "salao_e_delivery" | "so_delivery_com_espaco" | "balcao_retirada" | "dark_kitchen";
  capacidade_lugares: number;
  endereco_e_fachada_confirmados: boolean;
  movimento_pico_noturno: "tranquilo" | "moderado" | "intenso";
  proteger_pico_delivery: boolean;
  capacidade_alocada_pct: number;
  persist_changes?: boolean;
}

export interface OnboardingResult {
  restaurante_id: number;
  canal_origem: string;
  answers_aplicadas: OnboardingAnswersPayload;
  eligibility: any;
  simulacao: any;
  revalidacao: any;
  plano_operacao: any;
  resumo_bagzinho: string;
}

export interface BagzinhoChatState {
  slots: Partial<OnboardingAnswersPayload>;
  expected_slot: string | null;
  completed: boolean;
  history?: Array<{ role: string; content: string }>;
}

export interface BagzinhoChatResponse {
  reply: string;
  state: BagzinhoChatState;
  progress: { answered: number; total: number };
  quick_replies: string[];
  completed: boolean;
  diagnosis_result: OnboardingResult | null;
  ai_powered?: boolean;
  rag_citations?: Array<{ id: string; titulo: string; score_relevancia?: number }>;
  guardrail_triggered?: boolean;
  human_escalated?: boolean;
  media_understanding?: string | null;
}

const API_BASE = ((import.meta as any).env?.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    let msg = `Erro HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) msg = String(body.detail);
    } catch {
      // ignore parse error
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; database: string; ml_model_ready: boolean; data_mode: string }>("/api/health"),
  overview: () => request<OverviewResponse>("/api/kpis/overview"),
  demoPresets: () => request<{ presets: DemoPreset[] }>("/api/demo-presets"),
  whatIf: (threshold: number, incluirExpansao: boolean) =>
    request<{
      threshold_1a_leva: number;
      incluir_expansao: boolean;
      total_1a_leva: number;
      score_medio: number;
      por_praca: Array<{ praca_codigo: string; cidade: string; status_rollout: string; elegiveis_1a_leva: number; score_medio: number }>;
    }>(`/api/ml/what-if?threshold_1a_leva=${threshold}&incluir_expansao=${incluirExpansao}`),
  listRestaurantes: (params: Record<string, string | number | boolean | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== false) sp.set(k, String(v));
    });
    return request<{
      items: RestauranteResumo[];
      total: number;
      page: number;
      page_size: number;
      total_pages: number;
      pracas: Array<{ codigo: string; cidade: string; uf: string; status_rollout: string }>;
    }>(`/api/restaurantes?${sp.toString()}`);
  },
  getRestaurante: (id: number) =>
    request<{
      restaurante: any;
      eligibility: any;
      enrichment: any;
      simulacao_padrao: any;
    }>(`/api/restaurantes/${id}`),
  revalidate: (id: number, override: Record<string, unknown> | null, persistChanges: boolean) =>
    request<any>(`/api/restaurantes/${id}/revalidate`, {
      method: "POST",
      body: JSON.stringify({ override, persist_changes: persistChanges }),
    }),
  prospect: (id: number, useAi = true) =>
    request<any>(`/api/restaurantes/${id}/prospect`, {
      method: "POST",
      body: JSON.stringify({ leva_campanha: "Leva_1_2026_Q4", canal: "whatsapp_api", use_ai: useAi }),
    }),
  advanceFunnel: (id: number, novoStatus: string, respostaParceiro?: string) =>
    request<any>(`/api/restaurantes/${id}/funnel`, {
      method: "POST",
      body: JSON.stringify({ novo_status: novoStatus, resposta_parceiro: respostaParceiro }),
    }),
  simulate: (id: number, payload: { capacidade_alocada_pct: number; proteger_pico_delivery: boolean; meta_conversao_recorrentes_pct: number }) =>
    request<any>(`/api/restaurantes/${id}/simulate`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  savePlan: (
    id: number,
    payload: {
      capacidade_alocada_pct?: number;
      proteger_pico_delivery?: boolean;
      meta_conversao_recorrentes_pct?: number;
      checklist_updates?: Record<string, boolean>;
      use_ai?: boolean;
    }
  ) =>
    request<any>(`/api/restaurantes/${id}/plan`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  exportUrl: (format: "csv" | "pdf", params: Record<string, string | number | boolean | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== false) sp.set(k, String(v));
    });
    return `${API_BASE}/api/restaurantes/export.${format}?${sp.toString()}`;
  },
  crmMeta: () =>
    request<{
      stages: CrmStage[];
      canned_responses: CannedResponse[];
      templates: CrmTemplate[];
      operators: string[];
    }>("/api/crm/meta"),
  crmLeads: (params: Record<string, string | boolean | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== false) sp.set(k, String(v));
    });
    return request<{
      items: CrmLead[];
      counts: { total_geral: number; total_sem_responsavel: number; total_minha_caixa: number };
    }>(`/api/crm/leads?${sp.toString()}`);
  },
  crmMessages: (restauranteId: number) =>
    request<{ lead: CrmLead; messages: CrmMessage[] }>(`/api/crm/leads/${restauranteId}/messages`),
  crmSendText: (restauranteId: number, text: string, operatorName: string) =>
    request<CrmMessage>(`/api/crm/leads/${restauranteId}/send-text`, {
      method: "POST",
      body: JSON.stringify({ text, operator_name: operatorName }),
    }),
  crmSendTemplate: (restauranteId: number, templateName: string, operatorName: string) =>
    request<any>(`/api/crm/leads/${restauranteId}/send-template`, {
      method: "POST",
      body: JSON.stringify({ template_name: templateName, operator_name: operatorName }),
    }),
  crmUpdateLead: (
    restauranteId: number,
    payload: {
      stage?: string;
      assigned_operator?: string | null;
      ticket_status?: string;
      tags?: string[];
      notes?: string;
    }
  ) =>
    request<any>(`/api/crm/leads/${restauranteId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  crmBatchDispatch: (payload: {
    restaurante_ids: number[];
    template_name: string;
    delay_seconds: number;
    assign_to: "general" | "mine";
    operator_name: string;
  }) =>
    request<{
      total: number;
      sent_count: number;
      blocked_count: number;
      template_name: string;
      delay_seconds: number;
      assign_to: string;
      results: Array<{
        sent: boolean;
        restaurante_id: number;
        nome_fantasia: string;
        codigo_parceiro: string;
        wamid?: string;
        motivo_bloqueio?: string;
      }>;
    }>("/api/crm/batch-dispatch", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  submitOnboardingForm: (id: number, payload: OnboardingAnswersPayload) =>
    request<OnboardingResult>(`/api/restaurantes/${id}/onboarding/form`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  bagzinhoChat: (
    id: number,
    payload: {
      message?: string | null;
      state?: BagzinhoChatState | null;
      persist_on_complete?: boolean;
      mode?: "diagnostic" | "consultant";
      attachment_base64?: string | null;
      attachment_mime_type?: string | null;
    }
  ) =>
    request<BagzinhoChatResponse>(`/api/restaurantes/${id}/bagzinho/chat`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
