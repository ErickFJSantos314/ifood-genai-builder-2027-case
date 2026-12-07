import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BookOpen,
  Building2,
  Code2,
  ExternalLink,
  FileText,
  Presentation,
  Store,
  TrendingUp,
  X,
} from "lucide-react";
import { IfoodLogo } from "../../components/IfoodLogo";

interface DocLinkItem {
  title: string;
  description: string;
  badge: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
}

const DOCUMENTATION_LINKS: DocLinkItem[] = [
  {
    title: "Repositório GitHub (Código-Fonte)",
    description:
      "Código-fonte completo: frontend React, backend FastAPI, agente Bagzinho, pipeline ML e deploy.",
    badge: "GitHub",
    href: "https://github.com/ErickFJSantos314/ifood-genai-builder-2027-case",
    icon: Code2,
  },
  {
    title: "Prompts & Stack Utilizados (PDF)",
    description:
      "Detalhamento de engenharia de prompts, tool-calling, RAG e stack técnica adotada.",
    badge: "PDF",
    href: "/docs/PROMPTS_E_STACK_IFOOD_COMER_FORA.pdf",
    icon: FileText,
  },
  {
    title: "Slide / Pitch Deck do Processo (PDF)",
    description:
      "Apresentação executiva do case: problema, arquitetura de agentes, ML e jornada do parceiro.",
    badge: "PDF",
    href: "/docs/APRESENTACAO_CASE_IFOOD_GENAI_2027.pdf",
    icon: Presentation,
  },
  {
    title: "Precificação, FinOps & Escala 2028 (PDF)",
    description:
      "Análise de custos unitários, governança FinOps no GCP e projeções de escala até 2028.",
    badge: "PDF",
    href: "/docs/FINOPS_PRECIFICACAO_ESCALA_IFOOD_COMER_FORA.pdf",
    icon: TrendingUp,
  },
];

export const EntryGateway: React.FC = () => {
  const [isDocsOpen, setIsDocsOpen] = useState(false);

  useEffect(() => {
    if (!isDocsOpen) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setIsDocsOpen(false);
      }
    };

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", handleKeyDown);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isDocsOpen]);

  return (
    <div className="min-h-screen bg-[#F7F7F7] flex flex-col">
      <header className="border-b border-[#EBEBEB] bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <IfoodLogo variant="red" className="h-8 w-auto" />
            <span className="h-5 w-px bg-[#EBEBEB]" aria-hidden="true" />
            <span className="font-display text-base font-bold text-[#1A1A1A]">
              Comer Fora
            </span>
          </div>
          <div className="flex items-center gap-4 text-sm font-semibold">
            <Link
              to="/parceiro/login"
              className="text-[#3E3E3E] transition hover:text-[#EA1D2C]"
            >
              Portal do Parceiro
            </Link>
            <Link
              to="/interno/login"
              className="rounded-xl border border-[#DCDCDC] bg-white px-4 py-2 text-[#1A1A1A] transition hover:border-[#1A1A1A]"
            >
              Acesso Corporativo
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center px-6 py-14">
        <div className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
          <div className="max-w-2xl">
            <span className="inline-block rounded-full bg-[#FEF2F2] px-3 py-1 text-xs font-bold text-[#C81422]">
              Plataforma iFood Comer Fora
            </span>
            <h1 className="mt-4 font-display text-3xl font-extrabold text-[#1A1A1A] sm:text-4xl">
              Conectando restaurantes e clientes além do delivery.
            </h1>
            <p className="mt-3 text-base leading-relaxed text-[#3E3E3E]">
              Selecione o ambiente de acesso conforme o seu perfil de operação no ecossistema iFood.
            </p>
          </div>

          <div className="shrink-0">
            <button
              type="button"
              onClick={() => setIsDocsOpen(true)}
              className="inline-flex min-h-[44px] cursor-pointer items-center gap-2.5 rounded-xl bg-[#EA1D2C] px-5 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-[#D01523] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#EA1D2C] focus-visible:ring-offset-2"
            >
              <BookOpen className="h-4 w-4 shrink-0" />
              <span>Acompanhe a nossa documentação</span>
            </button>
          </div>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-2">
          {/* Card 1: Portal do Parceiro */}
          <div className="ifood-card flex flex-col justify-between p-8 transition hover:border-[#EA1D2C] hover:shadow-md">
            <div>
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FEF2F2] text-[#EA1D2C]">
                <Store className="h-6 w-6" />
              </div>
              <h2 className="mt-6 font-display text-xl font-bold text-[#1A1A1A]">
                Portal do Parceiro · Comer Fora
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-[#717171]">
                Para donos e gerentes de restaurantes. Confira elegibilidade do salão, planeje horários sem afetar o delivery, acompanhe seu plano e gere material de mesa.
              </p>
            </div>
            <div className="mt-8 flex flex-col gap-2.5">
              <Link
                to="/parceiro/login"
                className="inline-flex items-center gap-2 text-sm font-bold text-[#EA1D2C] hover:underline"
              >
                Entrar como Restaurante Parceiro
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/diagnostico"
                className="text-xs font-semibold text-[#717171] hover:text-[#1A1A1A]"
              >
                Recebeu convite no WhatsApp? Iniciar diagnóstico com o Bagzinho →
              </Link>
            </div>
          </div>

          {/* Card 2: Backoffice Corporativo */}
          <Link
            to="/interno/login"
            className="ifood-card group flex flex-col justify-between border-[#E5E5E5] bg-[#18181B] p-8 text-white transition hover:border-[#EA1D2C] hover:shadow-md"
          >
            <div>
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/10 text-white">
                <Building2 className="h-6 w-6" />
              </div>
              <h2 className="mt-6 font-display text-xl font-bold text-white">
                Console Corporativo · Expansão iFood
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-zinc-400">
                Para times internos de Expansão, Comercial e Operações. Gerencie indicadores por praça, priorize levas de prospecção, valide estrutura física e acompanhe conversões.
              </p>
            </div>
            <div className="mt-8 inline-flex items-center gap-2 text-sm font-bold text-[#FF6B76] group-hover:translate-x-1 transition-transform">
              Entrar com SSO Corporativo
              <ArrowRight className="h-4 w-4" />
            </div>
          </Link>
        </div>
      </main>

      {isDocsOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs"
          onClick={(event) => {
            if (event.target === event.currentTarget) {
              setIsDocsOpen(false);
            }
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="docs-modal-title"
            className="relative w-full max-w-3xl overflow-hidden rounded-2xl border border-[#EBEBEB] bg-white shadow-2xl"
          >
            <div className="flex items-start justify-between gap-4 border-b border-[#EBEBEB] bg-[#F7F7F7] px-6 py-5">
              <div>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FEF2F2] px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-[#C81422]">
                  <BookOpen className="h-3.5 w-3.5" />
                  Documentação Técnica & Executiva
                </span>
                <h2
                  id="docs-modal-title"
                  className="mt-2 font-display text-xl font-extrabold text-[#1A1A1A] sm:text-2xl"
                >
                  Acompanhe a nossa documentação
                </h2>
                <p className="mt-1 text-sm text-[#717171]">
                  Acesse o repositório oficial, engenharia de prompts, pitch deck e modelagem FinOps.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsDocsOpen(false)}
                aria-label="Fechar modal de documentação"
                className="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-xl border border-[#DCDCDC] bg-white text-[#3E3E3E] transition hover:border-[#18181B] hover:text-[#18181B] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#EA1D2C]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 gap-4 p-6 sm:grid-cols-2">
              {DOCUMENTATION_LINKS.map((item) => {
                const Icon = item.icon;
                return (
                  <a
                    key={item.href}
                    href={item.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="group flex flex-col justify-between rounded-2xl border border-[#EBEBEB] bg-white p-5 transition hover:border-[#EA1D2C] hover:bg-[#FEF2F2]/30 hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#EA1D2C]"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#FEF2F2] text-[#EA1D2C] transition group-hover:bg-[#EA1D2C] group-hover:text-white">
                          <Icon className="h-5 w-5" />
                        </div>
                        <span className="inline-flex items-center gap-1 rounded-full border border-[#EBEBEB] bg-[#F7F7F7] px-2.5 py-0.5 text-[11px] font-bold text-[#3E3E3E]">
                          {item.badge}
                          <ExternalLink className="h-3 w-3 text-[#717171]" />
                        </span>
                      </div>
                      <h3 className="mt-4 font-display text-base font-bold text-[#1A1A1A] group-hover:text-[#EA1D2C]">
                        {item.title}
                      </h3>
                      <p className="mt-1.5 text-xs leading-relaxed text-[#717171]">
                        {item.description}
                      </p>
                    </div>
                    <div className="mt-4 inline-flex items-center gap-1.5 text-xs font-bold text-[#EA1D2C]">
                      <span>Abrir documento</span>
                      <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
                    </div>
                  </a>
                );
              })}
            </div>

            <div className="flex items-center justify-between border-t border-[#EBEBEB] bg-[#F7F7F7] px-6 py-3.5 text-xs text-[#717171]">
              <span>iFood GenAI Builder 2027 · Comer Fora</span>
              <span>Todos os links abrem em uma nova aba</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
