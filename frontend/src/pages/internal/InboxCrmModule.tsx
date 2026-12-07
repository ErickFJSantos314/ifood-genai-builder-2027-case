import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  Check,
  CheckCheck,
  ExternalLink,
  Inbox,
  Lock,
  MessageSquare,
  Plus,
  RefreshCw,
  Search,
  Send,
  Unlock,
  UserCheck,
  X,
  Zap,
} from "lucide-react";
import { api, CannedResponse, CrmLead, CrmMessage, CrmStage, CrmTemplate } from "../../api";
import { BagzinhoAvatar } from "../../components/BagzinhoAvatar";

interface Props {
  operatorName: string;
  initialRestauranteId?: number | null;
  onOpenDrawer: (restauranteId: number) => void;
  onNotify: (msg: string, type?: "success" | "error") => void;
  refreshSignal: number;
}

function formatShortTime(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "";
  const now = new Date();
  if (d.toDateString() === now.toDateString()) {
    return d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  }
  return d.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });
}

export const InboxCrmModule: React.FC<Props> = ({
  operatorName,
  initialRestauranteId,
  onOpenDrawer,
  onNotify,
  refreshSignal,
}) => {
  const [box, setBox] = useState<"general" | "mine">("general");
  const [unassignedOnly, setUnassignedOnly] = useState(false);
  const [ticketFilter, setTicketFilter] = useState("");
  const [search, setSearch] = useState("");

  const [leads, setLeads] = useState<CrmLead[]>([]);
  const [counts, setCounts] = useState({ total_geral: 0, total_sem_responsavel: 0, total_minha_caixa: 0 });
  const [loadingLeads, setLoadingLeads] = useState(false);

  const [stages, setStages] = useState<CrmStage[]>([]);
  const [templates, setTemplates] = useState<CrmTemplate[]>([]);
  const [canned, setCanned] = useState<CannedResponse[]>([]);
  const [operators, setOperators] = useState<string[]>([]);

  const [activeId, setActiveId] = useState<number | null>(initialRestauranteId || null);
  const [activeLead, setActiveLead] = useState<CrmLead | null>(null);
  const [messages, setMessages] = useState<CrmMessage[]>([]);
  const [inputText, setInputText] = useState("");
  const [selectedTemplate, setSelectedTemplate] = useState("comer_fora_reativacao_diagnostico");
  const [notesText, setNotesText] = useState("");
  const [tagInput, setTagInput] = useState("");
  const [showCannedModal, setShowCannedModal] = useState(false);
  const [cannedSearch, setCannedSearch] = useState("");
  const [sending, setSending] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (initialRestauranteId) {
      setActiveId(initialRestauranteId);
    }
  }, [initialRestauranteId]);

  useEffect(() => {
    api
      .crmMeta()
      .then((res) => {
        setStages(res.stages || []);
        setTemplates(res.templates || []);
        setCanned(res.canned_responses || []);
        setOperators(res.operators || []);
      })
      .catch(() => {});
  }, []);

  const loadLeads = async () => {
    setLoadingLeads(true);
    try {
      const res = await api.crmLeads({
        box,
        operator_name: operatorName,
        unassigned_only: box === "general" && unassignedOnly,
        ticket_status: ticketFilter || undefined,
        search: search || undefined,
      });
      setLeads(res.items);
      setCounts(res.counts);
      if (!activeId && res.items.length > 0 && window.innerWidth >= 768) {
        setActiveId(res.items[0].restaurante_id);
      }
    } catch (err: any) {
      onNotify(err.message || "Erro ao carregar Inbox.", "error");
    } finally {
      setLoadingLeads(false);
    }
  };

  useEffect(() => {
    const t = setTimeout(loadLeads, 150);
    return () => clearTimeout(t);
  }, [box, unassignedOnly, ticketFilter, search, operatorName, refreshSignal]);

  const loadMessages = async (rid: number) => {
    try {
      const res = await api.crmMessages(rid);
      setActiveLead(res.lead);
      setMessages(res.messages || []);
      setNotesText(res.lead.notes || "");
      setLeads((prev) =>
        prev.map((l) => (l.restaurante_id === rid ? { ...l, ...res.lead, unread_count: 0 } : l))
      );
    } catch (err: any) {
      onNotify(err.message || "Conversa não encontrada.", "error");
    }
  };

  useEffect(() => {
    if (activeId) {
      loadMessages(activeId);
    } else {
      setActiveLead(null);
      setMessages([]);
    }
  }, [activeId, refreshSignal]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  const handleSendText = async (overrideText?: string) => {
    if (!activeLead) return;
    const text = (overrideText ?? inputText).trim();
    if (!text) return;
    setSending(true);
    try {
      await api.crmSendText(activeLead.restaurante_id, text, operatorName);
      if (!overrideText) setInputText("");
      await loadMessages(activeLead.restaurante_id);
      await loadLeads();
      onNotify("Mensagem enviada pelo WhatsApp Business.");
    } catch (err: any) {
      onNotify(err.message || "Não foi possível enviar mensagem.", "error");
    } finally {
      setSending(false);
    }
  };

  const handleSendTemplate = async () => {
    if (!activeLead) return;
    setSending(true);
    try {
      const res = await api.crmSendTemplate(activeLead.restaurante_id, selectedTemplate, operatorName);
      if (res.sent) {
        await loadMessages(activeLead.restaurante_id);
        await loadLeads();
        onNotify("Template HSM enviado com sucesso.");
      } else {
        onNotify(res.motivo_bloqueio || "Envio bloqueado por regra de elegibilidade.", "error");
      }
    } catch (err: any) {
      onNotify(err.message || "Erro ao enviar template.", "error");
    } finally {
      setSending(false);
    }
  };

  const handlePatchLead = async (
    payload: {
      stage?: string;
      assigned_operator?: string | null;
      ticket_status?: string;
      tags?: string[];
      notes?: string;
    },
    successMsg?: string
  ) => {
    if (!activeLead) return;
    try {
      await api.crmUpdateLead(activeLead.restaurante_id, payload);
      await loadMessages(activeLead.restaurante_id);
      await loadLeads();
      if (successMsg) onNotify(successMsg);
    } catch (err: any) {
      onNotify(err.message || "Erro ao atualizar registro.", "error");
    }
  };

  const filteredCanned = canned.filter(
    (c) =>
      c.shortcut.toLowerCase().includes(cannedSearch.toLowerCase()) ||
      c.title.toLowerCase().includes(cannedSearch.toLowerCase()) ||
      c.content.toLowerCase().includes(cannedSearch.toLowerCase())
  );

  return (
    <div className="flex h-full w-full overflow-hidden bg-white">
      {/* COLUNA 1: Caixa Geral / Minha Caixa + Lista de Conversas */}
      <div
        className={`flex h-full w-full flex-col border-r border-[#EBEBEB] bg-white md:w-80 lg:w-96 shrink-0 ${
          activeId ? "hidden md:flex" : "flex"
        }`}
      >
        <div className="space-y-3 border-b border-[#EBEBEB] p-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 font-display text-sm font-extrabold text-[#1A1A1A]">
              <Inbox className="h-4 w-4 text-[#EA1D2C]" />
              WhatsApp Inbox
            </h2>
            <button
              type="button"
              onClick={loadLeads}
              title="Atualizar conversas"
              className="cursor-pointer rounded-lg p-1.5 text-[#717171] hover:bg-[#F7F7F7] hover:text-[#1A1A1A]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loadingLeads ? "animate-spin" : ""}`} />
            </button>
          </div>

          {/* Seletor Caixa Geral vs Minha Caixa */}
          <div className="grid grid-cols-2 gap-1 rounded-xl border border-[#EBEBEB] bg-[#F7F7F7] p-1">
            <button
              type="button"
              onClick={() => setBox("general")}
              className={`cursor-pointer rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
                box === "general"
                  ? "bg-white text-[#1A1A1A] shadow-xs"
                  : "text-[#717171] hover:text-[#1A1A1A]"
              }`}
            >
              Caixa Geral ({counts.total_geral})
            </button>
            <button
              type="button"
              onClick={() => setBox("mine")}
              className={`cursor-pointer rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
                box === "mine"
                  ? "bg-[#EA1D2C] text-white shadow-xs"
                  : "text-[#717171] hover:text-[#1A1A1A]"
              }`}
            >
              Minha Caixa ({counts.total_minha_caixa})
            </button>
          </div>

          {/* Busca + Filtro rápido */}
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-[#717171]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Buscar loja, código ou tag..."
              className="w-full rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] py-2 pl-8 pr-3 text-xs focus:border-[#1A1A1A] focus:bg-white focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
            {box === "general" ? (
              <label className="flex cursor-pointer items-center gap-1.5 font-semibold text-[#3E3E3E]">
                <input
                  type="checkbox"
                  checked={unassignedOnly}
                  onChange={(e) => setUnassignedOnly(e.target.checked)}
                  className="h-3.5 w-3.5 accent-[#EA1D2C]"
                />
                Sem responsável ({counts.total_sem_responsavel})
              </label>
            ) : (
              <span className="font-semibold text-[#717171]">Atendente: {operatorName}</span>
            )}
            <select
              aria-label="Status do ticket"
              value={ticketFilter}
              onChange={(e) => setTicketFilter(e.target.value)}
              className="rounded-lg border border-[#DCDCDC] bg-white px-2 py-1 text-[11px] font-semibold text-[#3E3E3E]"
            >
              <option value="">Todos</option>
              <option value="open">Em aberto</option>
              <option value="unassigned">Não atribuídos</option>
              <option value="resolved">Resolvidos</option>
            </select>
          </div>
        </div>

        {/* Lista de conversas */}
        <div className="flex-1 divide-y divide-[#F3F3F3] overflow-y-auto">
          {leads.length === 0 ? (
            <div className="p-8 text-center text-xs text-[#717171]">
              Nenhuma conversa nesta caixa com os filtros atuais.
            </div>
          ) : (
            leads.map((lead) => {
              const selected = lead.restaurante_id === activeId;
              return (
                <button
                  key={lead.restaurante_id}
                  type="button"
                  onClick={() => setActiveId(lead.restaurante_id)}
                  className={`flex w-full cursor-pointer items-start justify-between gap-2.5 p-3.5 text-left transition ${
                    selected ? "border-l-4 border-[#EA1D2C] bg-[#FEF2F2]/60" : "hover:bg-[#FAFAFA]"
                  }`}
                >
                  <div className="flex min-w-0 items-start gap-2.5">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#18181B] text-xs font-bold text-white">
                      {lead.nome_fantasia.slice(0, 2).toUpperCase()}
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-[#1A1A1A]">{lead.nome_fantasia}</p>
                      <p className="truncate text-[11px] text-[#717171]">
                        {lead.last_message || lead.codigo_parceiro}
                      </p>
                      <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[10px]">
                        <span className="rounded bg-[#F3F3F3] px-1.5 py-0.5 font-semibold text-[#3E3E3E]">
                          {lead.stage}
                        </span>
                        <span className="text-[#717171]">
                          {lead.assigned_operator ? lead.assigned_operator.split(" ")[0] : "Sem dono"}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="flex shrink-0 flex-col items-end gap-1">
                    <span className="tabular-nums text-[10px] text-[#717171]">
                      {formatShortTime(lead.last_message_at)}
                    </span>
                    {lead.unread_count > 0 && (
                      <span className="flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#EA1D2C] px-1 text-[10px] font-bold text-white">
                        {lead.unread_count}
                      </span>
                    )}
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* COLUNA 2: Área de Chat */}
      <div
        className={`flex h-full flex-1 flex-col bg-[#F5F5F5] min-w-0 ${
          activeId ? "flex" : "hidden md:flex"
        }`}
      >
        {activeLead ? (
          <>
            {/* Topbar do chat */}
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EBEBEB] bg-white px-4 py-3">
              <div className="flex min-w-0 items-center gap-2.5">
                <button
                  type="button"
                  onClick={() => setActiveId(null)}
                  aria-label="Voltar à lista"
                  className="cursor-pointer rounded-lg p-1.5 text-[#3E3E3E] hover:bg-[#F7F7F7] md:hidden"
                >
                  <ArrowLeft className="h-4 w-4" />
                </button>
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="truncate font-display text-sm font-extrabold text-[#1A1A1A]">
                      {activeLead.nome_fantasia}
                    </h3>
                    <span className="hidden text-xs text-[#717171] sm:inline">
                      +{activeLead.telefone_whatsapp}
                    </span>
                  </div>
                  <div className="mt-0.5 flex items-center gap-2 text-[11px]">
                    {activeLead.window_24h_open ? (
                      <span className="inline-flex items-center gap-1 font-semibold text-emerald-700">
                        <Unlock className="h-3 w-3" />
                        Janela 24h aberta (mensagens livres)
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 font-semibold text-amber-700">
                        <Lock className="h-3 w-3" />
                        Janela 24h encerrada (somente Template HSM)
                      </span>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2">
                {!activeLead.assigned_operator && (
                  <button
                    type="button"
                    onClick={() =>
                      handlePatchLead(
                        { assigned_operator: operatorName, ticket_status: "open" },
                        `Atendimento assumido por ${operatorName}.`
                      )
                    }
                    className="inline-flex cursor-pointer items-center gap-1 rounded-xl bg-[#FEF2F2] px-3 py-1.5 text-xs font-bold text-[#C81422] hover:bg-[#EA1D2C] hover:text-white"
                  >
                    <UserCheck className="h-3.5 w-3.5" />
                    Assumir
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => onOpenDrawer(activeLead.restaurante_id)}
                  className="inline-flex cursor-pointer items-center gap-1 rounded-xl border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#1A1A1A] hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
                >
                  Ficha do Parceiro
                  <ExternalLink className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>

            {/* Mensagens */}
            <div className="flex-1 space-y-3 overflow-y-auto p-4 sm:p-5">
              {messages.map((msg) => {
                const isIn = msg.direction === "inbound";
                return (
                  <div
                    key={msg.id}
                    className={`flex max-w-[82%] flex-col sm:max-w-[72%] ${
                      isIn ? "self-start" : "ml-auto items-end"
                    }`}
                  >
                    <div
                      className={`rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed shadow-2xs ${
                        isIn
                          ? "rounded-tl-none border border-[#EBEBEB] bg-white text-[#1A1A1A]"
                          : "rounded-tr-none bg-[#18181B] text-white"
                      }`}
                    >
                      {msg.message_type === "template" && (
                        <span className="mb-1 inline-block rounded bg-white/15 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wide text-zinc-200">
                          Template HSM · {msg.template_name}
                        </span>
                      )}
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                      {!isIn &&
                        (msg.template_name?.startsWith("comer_fora_") ||
                          msg.content.includes("/diagnostico") ||
                          msg.content.includes("/parceiro")) && (
                          <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-white/15 pt-2.5">
                            <a
                              href={`/diagnostico?loja=${activeLead.restaurante_id}`}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1.5 rounded-lg bg-[#EA1D2C] px-2.5 py-1.5 text-[11px] font-bold text-white transition hover:bg-[#C81422]"
                            >
                              <BagzinhoAvatar size="xs" />
                              Iniciar Diagnóstico com o Bagzinho
                              <ExternalLink className="h-3 w-3" />
                            </a>
                          </div>
                        )}
                      <div
                        className={`mt-1 flex items-center justify-end gap-1 text-[10px] ${
                          isIn ? "text-[#717171]" : "text-zinc-400"
                        }`}
                      >
                        <span className="tabular-nums">
                          {new Date(msg.created_at).toLocaleTimeString("pt-BR", {
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </span>
                        {!isIn && <CheckCheck className="h-3 w-3 text-emerald-400" />}
                      </div>
                    </div>
                    {!isIn && msg.operator_name && (
                      <span className="mt-0.5 text-[10px] text-[#717171]">
                        Enviado por {msg.operator_name}
                      </span>
                    )}
                  </div>
                );
              })}
              <div ref={messagesEndRef} />
            </div>

            {/* Barra de Envio respeitando Janela de 24h Meta */}
            <div className="border-t border-[#EBEBEB] bg-white p-3.5">
              {!activeLead.window_24h_open ? (
                <div className="space-y-2.5">
                  <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                    <AlertCircle className="h-4 w-4 shrink-0 text-amber-600" />
                    <span>
                      Janela de 24h encerrada pela regra do WhatsApp Business. Envie um <strong>Template HSM aprovado</strong> para reabrir o diálogo.
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      aria-label="Selecionar template HSM"
                      value={selectedTemplate}
                      onChange={(e) => setSelectedTemplate(e.target.value)}
                      className="flex-1 min-w-[200px] rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] px-3 py-2 text-xs font-semibold text-[#1A1A1A]"
                    >
                      {templates.map((t) => (
                        <option key={t.name} value={t.name}>
                          {t.label}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      disabled={sending}
                      onClick={handleSendTemplate}
                      className="ifood-btn-primary"
                    >
                      <Send className="h-3.5 w-3.5" />
                      Enviar Template HSM
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex items-end gap-2">
                  <button
                    type="button"
                    onClick={() => setShowCannedModal(true)}
                    title="Respostas rápidas (/atalhos)"
                    className="flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] text-[#EA1D2C] hover:bg-[#FEF2F2]"
                  >
                    <Zap className="h-4 w-4" />
                  </button>
                  <textarea
                    rows={1}
                    value={inputText}
                    onChange={(e) => setInputText(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        handleSendText();
                      }
                    }}
                    placeholder="Digite sua resposta... (Enter envia, Shift+Enter quebra linha)"
                    className="max-h-28 min-h-[40px] flex-1 resize-none rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] px-3.5 py-2.5 text-xs text-[#1A1A1A] focus:border-[#1A1A1A] focus:bg-white focus:outline-none"
                  />
                  <button
                    type="button"
                    disabled={sending || !inputText.trim()}
                    onClick={() => handleSendText()}
                    className="ifood-btn-primary h-10 min-h-[40px] px-4"
                  >
                    <Send className="h-3.5 w-3.5" />
                    Enviar
                  </button>
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="m-auto max-w-sm p-6 text-center">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#FEF2F2] text-[#EA1D2C]">
              <MessageSquare className="h-7 w-7" />
            </div>
            <h3 className="mt-3 font-display text-base font-bold text-[#1A1A1A]">
              Selecione um atendimento
            </h3>
            <p className="mt-1 text-xs text-[#717171]">
              Alterne entre Caixa Geral e Minha Caixa à esquerda para responder parceiros ou enviar templates.
            </p>
          </div>
        )}
      </div>

      {/* COLUNA 3: Controle CRM, Observações & Atalho Ficha */}
      {activeLead && (
        <div className="hidden xl:flex h-full w-80 shrink-0 flex-col space-y-5 overflow-y-auto border-l border-[#EBEBEB] bg-white p-5">
          <div className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-3">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-bold text-[#717171]">{activeLead.codigo_parceiro}</span>
              <span className="tabular-nums text-xs font-extrabold text-[#EA1D2C]">
                {Number(activeLead.score_fit ?? 0).toFixed(0)} pts
              </span>
            </div>
            <p className="mt-1 text-xs font-bold text-[#1A1A1A]">{activeLead.cidade}/{activeLead.uf}</p>
            <button
              type="button"
              onClick={() => onOpenDrawer(activeLead.restaurante_id)}
              className="mt-2 inline-flex cursor-pointer items-center gap-1 text-xs font-bold text-[#EA1D2C] hover:underline"
            >
              Abrir ficha e vistoria Maps/CNPJ
              <ExternalLink className="h-3 w-3" />
            </button>
          </div>

          {/* Responsável */}
          <div>
            <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wide text-[#717171]">
              Atendente Responsável
            </label>
            <select
              value={activeLead.assigned_operator || ""}
              onChange={(e) =>
                handlePatchLead(
                  { assigned_operator: e.target.value || null },
                  e.target.value ? `Atribuído para ${e.target.value}.` : "Devolvido para Caixa Geral."
                )
              }
              className="w-full rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] px-3 py-2 text-xs font-semibold text-[#1A1A1A]"
            >
              <option value="">Sem responsável (Caixa Geral)</option>
              {operators.map((op) => (
                <option key={op} value={op}>
                  {op}
                </option>
              ))}
            </select>
          </div>

          {/* Etapa Kanban */}
          <div>
            <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wide text-[#717171]">
              Etapa do Funil
            </label>
            <div className="space-y-1">
              {stages.map((st) => {
                const active = activeLead.stage === st.title;
                return (
                  <button
                    key={st.id}
                    type="button"
                    onClick={() => handlePatchLead({ stage: st.title }, `Movido para "${st.title}".`)}
                    className={`flex w-full cursor-pointer items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                      active
                        ? "bg-[#18181B] text-white"
                        : "border border-[#EBEBEB] bg-[#FAFAFA] text-[#3E3E3E] hover:bg-[#F0F0F0]"
                    }`}
                  >
                    <span>{st.title}</span>
                    {active && <Check className="h-3.5 w-3.5 text-[#EA1D2C]" />}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Status Ticket */}
          <div>
            <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wide text-[#717171]">
              Status do Atendimento
            </label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => handlePatchLead({ ticket_status: "open" }, "Ticket reaberto.")}
                className={`cursor-pointer rounded-lg py-1.5 text-xs font-bold ${
                  activeLead.ticket_status === "open"
                    ? "bg-[#EA1D2C] text-white"
                    : "bg-[#F3F3F3] text-[#3E3E3E]"
                }`}
              >
                Em Aberto
              </button>
              <button
                type="button"
                onClick={() => handlePatchLead({ ticket_status: "resolved" }, "Atendimento resolvido.")}
                className={`cursor-pointer rounded-lg py-1.5 text-xs font-bold ${
                  activeLead.ticket_status === "resolved"
                    ? "bg-emerald-600 text-white"
                    : "bg-[#F3F3F3] text-[#3E3E3E]"
                }`}
              >
                Resolvido
              </button>
            </div>
          </div>

          {/* Etiquetas */}
          <div>
            <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wide text-[#717171]">
              Etiquetas
            </label>
            <div className="flex flex-wrap gap-1">
              {(activeLead.tags || []).map((t) => (
                <span
                  key={t}
                  className="inline-flex items-center gap-1 rounded-md bg-[#F3F3F3] px-2 py-0.5 text-[11px] font-semibold text-[#1A1A1A]"
                >
                  {t}
                  <button
                    type="button"
                    onClick={() =>
                      handlePatchLead({ tags: (activeLead.tags || []).filter((x) => x !== t) })
                    }
                    className="cursor-pointer text-[#717171] hover:text-[#EA1D2C]"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </span>
              ))}
            </div>
            <div className="mt-2 flex gap-1.5">
              <input
                type="text"
                value={tagInput}
                onChange={(e) => setTagInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && tagInput.trim()) {
                    e.preventDefault();
                    const next = Array.from(new Set([...(activeLead.tags || []), tagInput.trim()]));
                    setTagInput("");
                    handlePatchLead({ tags: next });
                  }
                }}
                placeholder="Nova etiqueta..."
                className="flex-1 rounded-lg border border-[#DCDCDC] bg-[#FAFAFA] px-2.5 py-1.5 text-xs"
              />
              <button
                type="button"
                onClick={() => {
                  if (!tagInput.trim()) return;
                  const next = Array.from(new Set([...(activeLead.tags || []), tagInput.trim()]));
                  setTagInput("");
                  handlePatchLead({ tags: next });
                }}
                className="cursor-pointer rounded-lg bg-[#18181B] px-2.5 text-white"
                aria-label="Adicionar etiqueta"
              >
                <Plus className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>

          {/* Observações */}
          <div>
            <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wide text-[#717171]">
              Observações Internas
            </label>
            <textarea
              rows={4}
              value={notesText}
              onChange={(e) => setNotesText(e.target.value)}
              placeholder="Anote detalhes da negociação ou restrições de horário..."
              className="w-full resize-none rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] p-2.5 text-xs text-[#1A1A1A] focus:border-[#1A1A1A] focus:bg-white focus:outline-none"
            />
            <button
              type="button"
              onClick={() => handlePatchLead({ notes: notesText }, "Observações salvas com sucesso.")}
              className="mt-2 w-full cursor-pointer rounded-xl bg-[#18181B] py-2 text-xs font-bold text-white hover:bg-zinc-800"
            >
              Salvar Observações
            </button>
          </div>
        </div>
      )}

      {/* Modal de Respostas Rápidas */}
      {showCannedModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="flex max-h-[80vh] w-full max-w-lg flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#EBEBEB] px-5 py-3.5">
              <h3 className="flex items-center gap-2 font-display text-sm font-bold text-[#1A1A1A]">
                <Zap className="h-4 w-4 text-[#EA1D2C]" />
                Respostas Rápidas Comer Fora
              </h3>
              <button
                type="button"
                onClick={() => setShowCannedModal(false)}
                className="cursor-pointer rounded-lg p-1 text-[#717171] hover:bg-[#F7F7F7]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="border-b border-[#EBEBEB] p-3">
              <input
                type="text"
                value={cannedSearch}
                onChange={(e) => setCannedSearch(e.target.value)}
                placeholder="Buscar por atalho ou conteúdo..."
                className="ifood-input text-xs"
              />
            </div>
            <div className="flex-1 space-y-2 overflow-y-auto p-4">
              {filteredCanned.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    handleSendText(item.content);
                    setShowCannedModal(false);
                  }}
                  className="w-full cursor-pointer rounded-xl border border-[#EBEBEB] p-3 text-left transition hover:border-[#EA1D2C] hover:bg-[#FEF2F2]/50"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-[#1A1A1A]">{item.title}</span>
                    <span className="rounded bg-[#FEF2F2] px-2 py-0.5 text-[10px] font-bold text-[#C81422]">
                      {item.shortcut}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-[#3E3E3E]">{item.content}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
