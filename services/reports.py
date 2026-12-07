"""Exportação de relatórios da carteira em CSV e PDF executivo (fpdf2)."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Any

from fpdf import FPDF


FAIXA_LABELS = {
    "1a_leva": "1a Leva",
    "levas_seguintes": "Levas Seguintes",
    "ja_adepto": "Ativo",
    "nao_priorizar_agora": "Fora da Janela",
}

OPERACAO_LABELS = {
    "salao_e_delivery": "Salao + Delivery",
    "so_delivery_com_espaco": "Delivery c/ Salao",
    "dark_kitchen": "Exclusiva Delivery",
    "balcao_retirada": "Balcao/Retirada",
}

STATUS_LABELS = {
    "elegivel_fila": "Fila de abordagem",
    "convite_enviado": "Convite enviado",
    "convite_lido": "Convite visualizado",
    "diagnostico_iniciado": "Diagnostico aberto",
    "simulacao_concluida": "Projecao concluida",
    "ativado_comer_fora": "Ativo no Comer Fora",
    "recusado": "Sem interesse",
    "descartado_sem_fit": "Nao elegivel",
}


def _resolve_commercial_status(r: dict[str, Any]) -> str:
    if r.get("is_dark_kitchen"):
        return "Nao elegivel"
    raw = r.get("ultimo_status_prospeccao")
    if raw:
        return STATUS_LABELS.get(str(raw), str(raw))
    faixa = str(r.get("faixa_prioridade") or "")
    if faixa == "ja_adepto":
        return "Ativo no Comer Fora"
    if faixa == "nao_priorizar_agora":
        return "Fora da janela atual"
    return "Aguardando abordagem"


def _latin1_safe(value: Any) -> str:
    text = str(value if value is not None else "-")
    replacements = {
        "—": "-",
        "–": "-",
        "•": "|",
        "→": "->",
        "ª": "a",
        "º": "o",
        "“": '"',
        "”": '"',
        "’": "'",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def generate_portfolio_csv(items: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=",", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(
        [
            "Codigo",
            "Restaurante",
            "Cidade",
            "UF",
            "Bairro",
            "Categoria",
            "Estagio_Praca",
            "Formato_Operacao",
            "Lugares",
            "Pedidos_Mes",
            "Ticket_Medio_BRL",
            "Ociosidade_Vale_Pct",
            "Sobrecarga_Pico_Pct",
            "Indice_Aderencia",
            "Prioridade",
            "Risco_Pico",
            "Divulga_no_Salao",
            "Status_Comercial",
        ]
    )
    for r in items:
        writer.writerow(
            [
                r.get("codigo_parceiro", ""),
                r.get("nome_fantasia", ""),
                r.get("cidade", ""),
                r.get("uf", ""),
                r.get("bairro", ""),
                r.get("categoria_culinaria", ""),
                r.get("status_rollout", ""),
                r.get("tipo_operacao", ""),
                r.get("capacidade_lugares", 0),
                r.get("pedidos_delivery_mes", 0),
                f"{float(r.get('ticket_medio_delivery') or 0):.2f}",
                f"{float(r.get('ociosidade_janela_vales_pct') or 0):.1f}",
                f"{float(r.get('sobrecarga_pico_pct') or 0):.1f}",
                f"{float(r.get('score_fit') or 0):.1f}",
                FAIXA_LABELS.get(str(r.get("faixa_prioridade") or ""), "-"),
                r.get("risco_canibalizacao", ""),
                "Sim" if r.get("divulga_no_salao") else "Nao",
                _resolve_commercial_status(r),
            ]
        )
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


class _IfoodReportPDF(FPDF):
    def header(self) -> None:
        self.set_fill_color(234, 29, 44)  # #EA1D2C
        self.rect(0, 0, 297, 16, "F")
        self.set_xy(10, 4)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(255, 255, 255)
        self.cell(0, 8, "iFood Comer Fora  |  Relatorio Executivo de Carteira e Qualificacao", ln=False)
        self.set_xy(10, 4)
        self.set_font("Helvetica", "", 9)
        self.cell(277, 8, f"Emitido em {datetime.now().strftime('%d/%m/%Y %H:%M')}", align="R")
        self.ln(14)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(113, 113, 113)
        self.cell(0, 8, f"iFood Expansao Comer Fora  |  Pagina {self.page_no()}/{{nb}}", align="C")


def generate_portfolio_pdf(items: list[dict[str, Any]], filters_desc: str = "Base completa") -> bytes:
    pdf = _IfoodReportPDF(orientation="L", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Faixa de resumo
    total = len(items)
    qtd_1a = sum(1 for r in items if r.get("faixa_prioridade") == "1a_leva")
    qtd_ativos = sum(1 for r in items if r.get("status_adesao") == "adepto")
    avg_score = sum(float(r.get("score_fit") or 0) for r in items) / total if total else 0.0

    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(26, 26, 26)
    pdf.cell(0, 6, _latin1_safe(f"Filtros aplicados: {filters_desc}"), ln=True)

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(62, 62, 62)
    pdf.cell(
        0,
        6,
        _latin1_safe(
            f"Registros no relatorio: {total}   |   1a Leva Prioritaria: {qtd_1a}   |   "
            f"Ativos Comer Fora: {qtd_ativos}   |   Aderencia Media: {avg_score:.1f} pts"
        ),
        ln=True,
    )
    pdf.ln(3)

    # Cabeçalho da tabela (largura útil = 277mm)
    col_widths = [24, 62, 34, 34, 16, 22, 20, 28, 37]
    headers = [
        "Codigo",
        "Restaurante",
        "Praca",
        "Formato",
        "Lug.",
        "Pico (%)",
        "Score",
        "Prioridade",
        "Status Comercial",
    ]

    def _draw_table_header() -> None:
        pdf.set_fill_color(24, 24, 27)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8)
        for w, h in zip(col_widths, headers):
            pdf.cell(w, 7, h, border=0, fill=True, align="L")
        pdf.ln()

    _draw_table_header()

    pdf.set_font("Helvetica", "", 8)
    max_rows = items[:500]
    for idx, r in enumerate(max_rows):
        if pdf.get_y() > 186:
            pdf.add_page()
            _draw_table_header()
            pdf.set_font("Helvetica", "", 8)

        fill = idx % 2 == 1
        pdf.set_fill_color(247, 247, 247) if fill else pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(26, 26, 26)

        row_vals = [
            _latin1_safe(r.get("codigo_parceiro", ""))[:14],
            _latin1_safe(r.get("nome_fantasia", ""))[:34],
            _latin1_safe(f"{r.get('cidade', '')}/{r.get('uf', '')}")[:19],
            _latin1_safe(OPERACAO_LABELS.get(str(r.get("tipo_operacao") or ""), "-"))[:19],
            str(r.get("capacidade_lugares", 0)),
            f"{float(r.get('sobrecarga_pico_pct') or 0):.0f}%",
            f"{float(r.get('score_fit') or 0):.1f}",
            _latin1_safe(FAIXA_LABELS.get(str(r.get("faixa_prioridade") or ""), "-"))[:16],
            _latin1_safe(_resolve_commercial_status(r))[:21],
        ]
        for w, val in zip(col_widths, row_vals):
            pdf.cell(w, 6.2, val, border=0, fill=True, align="L")
        pdf.ln()

    if len(items) > 500:
        pdf.ln(3)
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(113, 113, 113)
        pdf.cell(0, 6, f"Exibidos os 500 primeiros registros de {len(items)}. Exporte em CSV para a lista completa.")

    return bytes(pdf.output())
