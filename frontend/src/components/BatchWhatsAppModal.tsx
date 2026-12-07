import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  MessageSquare,
  Send,
  ShieldAlert,
  X,
  XCircle,
} from "lucide-react";
import { api, CrmTemplate, RestauranteResumo } from "../api";
import { BagzinhoAvatar } from "./BagzinhoAvatar";

interface Props {
  open: boolean;
  selectedItems: RestauranteResumo[];
  operatorName: string;
  onClose: () => void;
  onDispatched: (msg: string, openInbox?: boolean) => void;
}

export const BatchWhatsAppModal: React.FC<Props> = ({
  open,
  selectedItems,
  operatorName,
  onClose,
  onDispatched,
}) => {
  const [templates, setTemplates] = useState<CrmTemplate[]>([]);
  const [templateName, setTemplateName] = useState("comer_fora_convite_1a_leva");
  const [delaySeconds, setDelaySeconds] = useState(1.5);
  const [assignTo, setAssignTo] = useState<"general" | "mine">("mine");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    if (open) {
      setResult(null);
      api
        .crmMeta()
        .then((res) => setTemplates(res.templates || []))
        .catch(() => {});
    }
  }, [open]);

  if (!open) return null;

  const activeTemplate = templates.find((t) => t.name === templateName);
  const ineligibleCount = selectedItems.filter(
    (r) =>
      r.is_dark_kitchen ||
      !r.possui_espaco_fisico ||
      r.status_rollout === "planejada" ||
      r.status_rollout === "nao_disponivel"
  ).length;

  const handleDispatch = async () => {
    setSubmitting(true);
    try {
      const res = await api.crmBatchDispatch({
        restaurante_ids: selectedItems.map((i) => i.restaurante_id),
        template_name: templateName,
        delay_seconds: delaySeconds,
        assign_to: assignTo,
        operator_name: operatorName,
      });
      setResult(res);
      onDispatched(
        `Lote concluído: ${res.sent_count} convites enviados, ${res.blocked_count} bloqueados por elegibilidade.`,
        false
      );
    } catch (err: any) {
      onDispatched(err.message || "Falha ao processar lote.", false);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
      aria-label="Disparo em Lote WhatsApp Business"
    >
      <div className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[#EBEBEB] px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#FEF2F2] text-[#EA1D2C]">
              <Send className="h-4 w-4" />
            </div>
            <div>
              <h2 className="font-display text-base font-extrabold text-[#1A1A1A]">
                Disparo em Lote · WhatsApp Business (HSM)
              </h2>
              <p className="text-xs text-[#717171]">
                {selectedItems.length} estabelecimentos selecionados (limite máximo 200 por lote)
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar janela"
            className="cursor-pointer rounded-lg p-1.5 text-[#717171] hover:bg-[#F7F7F7]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {!result ? (
            <>
              {ineligibleCount > 0 && (
                <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs font-medium text-amber-900">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                  <span>
                    <strong>{ineligibleCount}</strong> estabelecimento(s) da seleção são cozinhas exclusivas delivery ou estão fora de praça ativa e serão bloqueados automaticamente na validação pré-envio.
                  </span>
                </div>
              )}

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1.5 block text-xs font-bold text-[#3E3E3E]">
                    Template HSM aprovado (Meta)
                  </label>
                  <select
                    value={templateName}
                    onChange={(e) => setTemplateName(e.target.value)}
                    className="ifood-input text-xs font-semibold"
                  >
                    {templates.map((t) => (
                      <option key={t.name} value={t.name}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1.5 flex items-center gap-1 text-xs font-bold text-[#3E3E3E]">
                    <Clock className="h-3.5 w-3.5 text-[#717171]" />
                    Intervalo entre envios (seg)
                  </label>
                  <input
                    type="number"
                    min={0.5}
                    max={10}
                    step={0.5}
                    value={delaySeconds}
                    onChange={(e) => setDelaySeconds(Number(e.target.value) || 1.5)}
                    className="ifood-input text-xs font-semibold"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-bold text-[#3E3E3E]">
                  Destinar conversas abertas para:
                </label>
                <div className="grid grid-cols-2 gap-3">
                  <button
                    type="button"
                    onClick={() => setAssignTo("mine")}
                    className={`cursor-pointer rounded-xl border p-3 text-left text-xs transition ${
                      assignTo === "mine"
                        ? "border-[#EA1D2C] bg-[#FEF2F2] font-bold text-[#C81422]"
                        : "border-[#EBEBEB] bg-[#FAFAFA] text-[#3E3E3E]"
                    }`}
                  >
                    Minha Caixa ({operatorName})
                  </button>
                  <button
                    type="button"
                    onClick={() => setAssignTo("general")}
                    className={`cursor-pointer rounded-xl border p-3 text-left text-xs transition ${
                      assignTo === "general"
                        ? "border-[#EA1D2C] bg-[#FEF2F2] font-bold text-[#C81422]"
                        : "border-[#EBEBEB] bg-[#FAFAFA] text-[#3E3E3E]"
                    }`}
                  >
                    Caixa Geral (sem responsável)
                  </button>
                </div>
              </div>

              {activeTemplate && (
                <div className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-4">
                  <p className="text-[11px] font-bold uppercase tracking-wide text-[#717171]">
                    Prévia da mensagem ({activeTemplate.category})
                  </p>
                  <p className="mt-1.5 whitespace-pre-wrap text-xs leading-relaxed text-[#1A1A1A]">
                    {activeTemplate.body}
                  </p>
                  <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-[#EBEBEB] pt-2.5">
                    <span className="text-[11px] font-semibold text-[#717171]">Botão de ação no WhatsApp:</span>
                    <span className="inline-flex items-center gap-1.5 rounded-lg border border-[#F8C5CC] bg-[#FEF2F2] px-2.5 py-1 text-[11px] font-bold text-[#C81422]">
                      <BagzinhoAvatar size="xs" />
                      Iniciar Diagnóstico com o Bagzinho
                    </span>
                  </div>
                </div>
              )}

              {/* Prévia da lista selecionada */}
              <div className="max-h-44 overflow-y-auto rounded-xl border border-[#EBEBEB]">
                <table className="w-full text-left text-xs">
                  <thead className="sticky top-0 bg-[#FAFAFA] text-[11px] font-bold text-[#717171] border-b border-[#EBEBEB]">
                    <tr>
                      <th className="px-3 py-2">Código</th>
                      <th className="px-3 py-2">Restaurante</th>
                      <th className="px-3 py-2">Praça</th>
                      <th className="px-3 py-2 text-right">Aderência</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F2F2F2]">
                    {selectedItems.map((item) => (
                      <tr key={item.restaurante_id}>
                        <td className="px-3 py-2 font-semibold text-[#717171]">{item.codigo_parceiro}</td>
                        <td className="px-3 py-2 font-bold text-[#1A1A1A]">{item.nome_fantasia}</td>
                        <td className="px-3 py-2 text-[#3E3E3E]">{item.cidade}</td>
                        <td className="tabular-nums px-3 py-2 text-right font-bold text-[#EA1D2C]">
                          {Number(item.score_fit ?? 0).toFixed(1)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            /* Resultado do Lote */
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3">
                <div className="rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-4">
                  <p className="text-xs text-[#717171]">Total no Lote</p>
                  <p className="tabular-nums mt-1 font-display text-2xl font-extrabold text-[#1A1A1A]">
                    {result.total}
                  </p>
                </div>
                <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4">
                  <p className="text-xs font-semibold text-emerald-800">Enviados ao Inbox</p>
                  <p className="tabular-nums mt-1 font-display text-2xl font-extrabold text-emerald-700">
                    {result.sent_count}
                  </p>
                </div>
                <div className="rounded-xl border border-red-200 bg-[#FEF2F2] p-4">
                  <p className="text-xs font-semibold text-[#C81422]">Barrados por Regra</p>
                  <p className="tabular-nums mt-1 font-display text-2xl font-extrabold text-[#EA1D2C]">
                    {result.blocked_count}
                  </p>
                </div>
              </div>

              <div className="max-h-60 space-y-2 overflow-y-auto">
                {result.results.map((r: any) => (
                  <div
                    key={r.restaurante_id}
                    className="flex items-start justify-between gap-3 rounded-xl border border-[#EBEBEB] p-3 text-xs"
                  >
                    <div className="flex items-start gap-2">
                      {r.sent ? (
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                      ) : (
                        <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#EA1D2C]" />
                      )}
                      <div>
                        <p className="font-bold text-[#1A1A1A]">
                          {r.nome_fantasia} <span className="font-normal text-[#717171]">({r.codigo_parceiro})</span>
                        </p>
                        <p className="mt-0.5 text-[#717171]">
                          {r.sent ? `HSM enfileirado · Protocolo ${r.wamid}` : r.motivo_bloqueio}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 border-t border-[#EBEBEB] bg-[#FAFAFA] px-6 py-4">
          {!result ? (
            <>
              <button
                type="button"
                onClick={onClose}
                className="cursor-pointer rounded-xl border border-[#DCDCDC] bg-white px-4 py-2.5 text-xs font-bold text-[#3E3E3E]"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={handleDispatch}
                className="ifood-btn-primary"
              >
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                Iniciar Disparo ({selectedItems.length})
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                onClick={onClose}
                className="cursor-pointer rounded-xl border border-[#DCDCDC] bg-white px-4 py-2.5 text-xs font-bold text-[#3E3E3E]"
              >
                Fechar
              </button>
              <button
                type="button"
                onClick={() => onDispatched("Abrindo WhatsApp Inbox...", true)}
                className="ifood-btn-primary"
              >
                <MessageSquare className="h-4 w-4" />
                Abrir no WhatsApp Inbox
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
