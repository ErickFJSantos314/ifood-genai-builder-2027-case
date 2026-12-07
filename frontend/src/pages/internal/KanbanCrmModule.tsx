import React, { useEffect, useState } from "react";
import { ExternalLink, MessageSquare, RefreshCw, Search, StickyNote } from "lucide-react";
import { api, CrmLead, CrmStage } from "../../api";

interface Props {
  operatorName: string;
  onOpenChat: (restauranteId: number) => void;
  onOpenDrawer: (restauranteId: number) => void;
  onNotify: (msg: string, type?: "success" | "error") => void;
  refreshSignal: number;
}

export const KanbanCrmModule: React.FC<Props> = ({
  operatorName,
  onOpenChat,
  onOpenDrawer,
  onNotify,
  refreshSignal,
}) => {
  const [box, setBox] = useState<"general" | "mine">("general");
  const [search, setSearch] = useState("");
  const [stages, setStages] = useState<CrmStage[]>([]);
  const [leads, setLeads] = useState<CrmLead[]>([]);
  const [counts, setCounts] = useState({ total_geral: 0, total_sem_responsavel: 0, total_minha_caixa: 0 });
  const [loading, setLoading] = useState(false);

  const [draggedId, setDraggedId] = useState<number | null>(null);
  const [dragOverStage, setDragOverStage] = useState<string | null>(null);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [metaRes, leadsRes] = await Promise.all([
        api.crmMeta(),
        api.crmLeads({
          box,
          operator_name: operatorName,
          search: search || undefined,
        }),
      ]);
      setStages(metaRes.stages || []);
      setLeads(leadsRes.items || []);
      setCounts(leadsRes.counts);
    } catch (err: any) {
      onNotify(err.message || "Erro ao carregar funil Kanban.", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const t = setTimeout(loadAll, 150);
    return () => clearTimeout(t);
  }, [box, search, operatorName, refreshSignal]);

  const handleMoveStage = async (restauranteId: number, newStage: string) => {
    const target = leads.find((l) => l.restaurante_id === restauranteId);
    if (!target || target.stage === newStage) return;

    setLeads((prev) =>
      prev.map((l) => (l.restaurante_id === restauranteId ? { ...l, stage: newStage } : l))
    );
    try {
      await api.crmUpdateLead(restauranteId, { stage: newStage });
      onNotify(`"${target.nome_fantasia}" movido para ${newStage}.`);
    } catch (err: any) {
      onNotify(err.message || "Erro ao mover etapa.", "error");
      loadAll();
    }
  };

  return (
    <div className="flex h-full w-full flex-col gap-3 overflow-hidden">
      {/* Barra superior */}
      <div className="ifood-card flex flex-wrap items-center justify-between gap-3 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="grid grid-cols-2 gap-1 rounded-xl border border-[#EBEBEB] bg-[#F7F7F7] p-1">
            <button
              type="button"
              onClick={() => setBox("general")}
              className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                box === "general" ? "bg-white text-[#1A1A1A] shadow-xs" : "text-[#717171]"
              }`}
            >
              Caixa Geral ({counts.total_geral})
            </button>
            <button
              type="button"
              onClick={() => setBox("mine")}
              className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                box === "mine" ? "bg-[#EA1D2C] text-white shadow-xs" : "text-[#717171]"
              }`}
            >
              Minha Caixa ({counts.total_minha_caixa})
            </button>
          </div>
          <span className="text-xs text-[#717171]">
            Arraste os cartões entre colunas para atualizar a etapa no funil
          </span>
        </div>

        <div className="flex items-center gap-2">
          <div className="relative w-64">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-[#717171]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filtrar por loja, cidade ou tag..."
              className="w-full rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] py-2 pl-8 pr-3 text-xs focus:border-[#1A1A1A] focus:bg-white focus:outline-none"
            />
          </div>
          <button
            type="button"
            onClick={loadAll}
            title="Atualizar Kanban"
            className="cursor-pointer rounded-xl border border-[#EBEBEB] bg-white p-2 text-[#717171] hover:text-[#1A1A1A]"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          </button>
        </div>
      </div>

      {/* Colunas Kanban */}
      <div className="flex-1 overflow-x-auto overflow-y-hidden pb-2">
        <div className="flex h-full min-w-[1260px] items-stretch gap-3.5">
          {stages.map((stage) => {
            const stageLeads = leads.filter((l) => l.stage === stage.title);
            const isOver = dragOverStage === stage.title;
            return (
              <div
                key={stage.id}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragOverStage(stage.title);
                }}
                onDragLeave={() => {
                  if (dragOverStage === stage.title) setDragOverStage(null);
                }}
                onDrop={(e) => {
                  e.preventDefault();
                  const rid = Number(e.dataTransfer.getData("text/plain") || draggedId);
                  if (rid) handleMoveStage(rid, stage.title);
                  setDraggedId(null);
                  setDragOverStage(null);
                }}
                className={`flex w-72 shrink-0 flex-col overflow-hidden rounded-2xl border transition ${
                  isOver
                    ? "border-2 border-dashed border-[#EA1D2C] bg-[#FEF2F2]/60"
                    : "border-[#EBEBEB] bg-[#F2F2F3]"
                }`}
              >
                {/* Header coluna */}
                <div className="flex items-center justify-between border-b border-[#E5E5E5] bg-white px-3.5 py-3">
                  <div className="flex items-center gap-2 min-w-0">
                    <span
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: stage.color_hex }}
                    />
                    <span className="truncate font-display text-xs font-extrabold text-[#1A1A1A]">
                      {stage.title}
                    </span>
                  </div>
                  <span className="tabular-nums rounded-full bg-[#F3F3F3] px-2 py-0.5 text-[11px] font-bold text-[#3E3E3E]">
                    {stageLeads.length}
                  </span>
                </div>

                {/* Cards */}
                <div className="flex-1 space-y-2.5 overflow-y-auto p-2.5">
                  {stageLeads.length === 0 ? (
                    <div className="flex h-32 items-center justify-center rounded-xl border border-dashed border-[#D4D4D8] text-[11px] text-[#717171]">
                      Arraste um parceiro aqui
                    </div>
                  ) : (
                    stageLeads.map((lead) => (
                      <div
                        key={lead.restaurante_id}
                        draggable
                        onDragStart={(e) => {
                          e.dataTransfer.setData("text/plain", String(lead.restaurante_id));
                          setDraggedId(lead.restaurante_id);
                        }}
                        onDragEnd={() => {
                          setDraggedId(null);
                          setDragOverStage(null);
                        }}
                        className={`cursor-grab rounded-xl border border-[#EBEBEB] bg-white p-3.5 shadow-2xs transition hover:border-[#DCDCDC] hover:shadow-sm active:cursor-grabbing ${
                          draggedId === lead.restaurante_id ? "opacity-40" : ""
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <p className="text-xs font-bold leading-snug text-[#1A1A1A]">
                            {lead.nome_fantasia}
                          </p>
                          <span className="tabular-nums shrink-0 rounded bg-[#FEF2F2] px-1.5 py-0.5 text-[10px] font-extrabold text-[#C81422]">
                            {Number(lead.score_fit ?? 0).toFixed(0)}
                          </span>
                        </div>
                        <p className="mt-0.5 text-[11px] text-[#717171]">
                          {lead.cidade}/{lead.uf} · {lead.codigo_parceiro}
                        </p>

                        {lead.tags?.length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1">
                            {lead.tags.slice(0, 3).map((tag) => (
                              <span
                                key={tag}
                                className="rounded bg-[#F5F5F5] px-1.5 py-0.5 text-[10px] font-semibold text-[#3E3E3E]"
                              >
                                {tag}
                              </span>
                            ))}
                          </div>
                        )}

                        {lead.notes && (
                          <p className="mt-2 flex items-start gap-1 rounded-lg bg-[#FAFAFA] p-2 text-[11px] text-[#3E3E3E] line-clamp-2">
                            <StickyNote className="mt-0.5 h-3 w-3 shrink-0 text-[#717171]" />
                            <span className="line-clamp-2">{lead.notes}</span>
                          </p>
                        )}

                        <div className="mt-3 flex items-center justify-between border-t border-[#F2F2F2] pt-2.5 text-[11px]">
                          <span className="font-semibold text-[#717171]">
                            {lead.assigned_operator ? lead.assigned_operator.split(" ")[0] : "Caixa Geral"}
                          </span>
                          <div className="flex items-center gap-1.5">
                            <button
                              type="button"
                              onClick={() => onOpenChat(lead.restaurante_id)}
                              className="inline-flex cursor-pointer items-center gap-1 rounded-lg bg-[#FEF2F2] px-2 py-1 text-[11px] font-bold text-[#C81422] hover:bg-[#EA1D2C] hover:text-white"
                            >
                              <MessageSquare className="h-3 w-3" />
                              Chat
                            </button>
                            <button
                              type="button"
                              onClick={() => onOpenDrawer(lead.restaurante_id)}
                              className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-[#DCDCDC] bg-white px-2 py-1 text-[11px] font-bold text-[#1A1A1A] hover:border-[#EA1D2C]"
                            >
                              Ficha
                              <ExternalLink className="h-2.5 w-2.5" />
                            </button>
                          </div>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
