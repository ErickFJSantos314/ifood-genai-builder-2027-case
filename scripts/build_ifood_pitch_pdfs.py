"""Gera os PDFs vetoriais 16:9 (Apresentação 12 slides + 2 Diagramas Técnicos) com identidade iFood genAI, gráficos, logos, screenshots reais e setas corrigidas."""

from __future__ import annotations

import base64
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
ASSETS_DIR = DOCS_DIR / "assets_pdf"
PUBLIC_DOCS_DIR = ROOT_DIR / "frontend" / "public" / "docs"
BAGZINHO_PATH = ROOT_DIR / "frontend" / "public" / "bagzinho.jpg"

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def _find_browser() -> Path:
    for candidate in CHROME_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("Chrome ou Edge não encontrado para geração de PDF.")


def _data_uri(path: Path, mime: str) -> str:
    raw = path.read_bytes()
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def _ifood_logo_svg(height: int = 32, fill: str = "#FFFFFF") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1004 530.58" '
        f'style="height:{height}px;width:auto;display:block;" role="img" aria-label="iFood">'
        f'<path d="M-4,529.31H72.41l42.46-211.2H38.45ZM42.66,292.92h76.73L132,229.73H55.3Zm59.47,295.82h76.42l46.69-228.18h57.31L291,318.11H234.79l2.13-9.55c3.18-18,9.55-38.21,38.2-38.21,17,0,32.91,1.06,48.82,8.49l8.5-44.57a167.8,167.8,0,0,0-55.19-9.56c-61.56,0-104,36.09-119.93,93.4H130.79l-8.49,42.45h26.53Z" '
        f'transform="translate(4 -224.71)" fill="{fill}"/>'
        f'<path d="M344.11,533.56c90.21,0,152.83-81.73,152.83-148.59,0-49.88-45.64-71.11-90.21-71.11C308,313.86,253.9,402,253.9,462.45c0,49.88,46.7,71.11,90.21,71.11m242,0c90.21,0,152.83-81.73,152.83-148.59,0-49.88-46.7-71.11-91.28-71.11-98.7,0-152.82,88.09-152.82,148.59,0,49.88,47.76,71.11,91.27,71.11m277-4.25h75.35L1000,229H923.59l-18.05,89.15-31.84-3.18c-74.29,0-142.21,95.51-142.21,163.44,0,27.59,18,55.19,48.82,55.19,43.51,0,74.29-21.23,87-42.46h4.24ZM627.48,687.45a295,295,0,0,1-212.26,66.86c-100.83-6.37-173-83.85-185.73-165.57h4.24c23.35,51,79.6,98.71,148.59,106.13,70,8.49,153.89-23.34,199.52-66.86L530.9,588.74H684.79l-34,163.45-22.29-63.68Z" '
        f'transform="translate(4 -224.71)" fill="{fill}"/>'
        f"</svg>"
    )


def _brand_lockup(scale: float = 1.0) -> str:
    logo_h = round(28 * scale)
    font_sz = round(34 * scale)
    ai_w = round(50 * scale)
    ai_h = round(38 * scale)
    gap = round(10 * scale)
    return (
        f'<div class="brand-lockup" style="gap:{gap}px;">'
        f"{_ifood_logo_svg(logo_h, '#FFFFFF')}"
        f'<div class="genai-word" style="font-size:{font_sz}px;">'
        f'<span class="genai-gen">gen</span>'
        f'<svg width="{ai_w}" height="{ai_h}" viewBox="0 0 60 42" style="overflow:visible;display:inline-block;vertical-align:-4px;">'
        f'<defs><filter id="aiGlow" x="-40%" y="-40%" width="180%" height="180%">'
        f'<feDropShadow dx="0" dy="0" stdDeviation="4" flood-color="#FF0938" flood-opacity="0.65"/></filter></defs>'
        f'<text x="2" y="34" font-family="Plus Jakarta Sans, Segoe UI, Arial, sans-serif" '
        f'font-size="37" font-weight="800" font-style="italic" fill="none" '
        f'stroke="#C6B5BC" stroke-width="1.5" filter="url(#aiGlow)">AI</text>'
        f"</svg></div></div>"
    )


def _brand_icon(kind: str, size: int = 32) -> str:
    """Ícones e logotipos vetoriais minimalistas na paleta oficial iFood."""
    svgs = {
        "firebase": (
            '<path d="M5.5 17.5L8.2 4.6c.2-.8 1.3-.9 1.7-.2l2.3 4.3 2.5-2.6c.6-.6 1.6-.3 1.8.5l2 10.9L12 21l-6.5-3.5z" '
            'fill="none" stroke="#FF1E48" stroke-width="2" stroke-linejoin="round"/>'
            '<path d="M6 17l6-5.5L18 17" fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linejoin="round"/>'
        ),
        "cloud_run": (
            '<polygon points="4 6 11 12 4 18 7 18 14 12 7 6 4 6" fill="#FF1E48"/>'
            '<polygon points="12 6 19 12 12 18 15 18 22 12 15 6 12 6" fill="#FFFFFF" fill-opacity="0.9"/>'
        ),
        "cloud_sql": (
            '<ellipse cx="12" cy="6" rx="8" ry="3" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<path d="M4 6v6c0 1.66 3.58 3 8 3s8-1.34 8-3V6" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<path d="M4 12v6c0 1.66 3.58 3 8 3s8-1.34 8-3v-6" fill="none" stroke="#FFFFFF" stroke-opacity="0.85" stroke-width="2"/>'
        ),
        "vertex": (
            '<path d="M12 2L14.8 9.2L22 12L14.8 14.8L12 22L9.2 14.8L2 12L9.2 9.2Z" '
            'fill="#FF1E48" fill-opacity="0.22" stroke="#FF1E48" stroke-width="2" stroke-linejoin="round"/>'
            '<circle cx="12" cy="12" r="2.2" fill="#FFFFFF"/>'
        ),
        "colab": (
            '<path d="M8.5 8.5a4.5 4.5 0 1 0 0 7l7-7a4.5 4.5 0 1 1 0 7l-7-7z" '
            'fill="none" stroke="#FF1E48" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
        ),
        "whatsapp": (
            '<path d="M20 11.5a8.5 8.5 0 0 1-12.5 7.5L3 20.5l1.6-4.2A8.5 8.5 0 1 1 20 11.5z" '
            'fill="none" stroke="#FF1E48" stroke-width="2" stroke-linejoin="round"/>'
            '<path d="M9.5 9.2c.3 1.8 2.2 3.7 4 4l1.1-.9 1.6.9-.6 1.5c-1.8.4-4.9-1.4-6.3-3.5-.6-.9-.9-1.9-.7-2.7l1.5-.6.9 1.6-.5-.3z" '
            'fill="#FFFFFF"/>'
        ),
        "ml": (
            '<circle cx="5" cy="7" r="2" fill="#FFFFFF"/>'
            '<circle cx="5" cy="17" r="2" fill="#FFFFFF"/>'
            '<circle cx="12" cy="5" r="2" fill="#FF1E48"/>'
            '<circle cx="12" cy="12" r="2.2" fill="#FF1E48"/>'
            '<circle cx="12" cy="19" r="2" fill="#FF1E48"/>'
            '<circle cx="19" cy="12" r="2.4" fill="#FFFFFF"/>'
            '<path d="M7 7l3-1.5M7 7l3 4M7 17l3-4M7 17l3 1.5M14 5l3 5.5M14 12h3M14 19l3-5.5" '
            'stroke="#FF1E48" stroke-width="1.6"/>'
        ),
        "mic_cam": (
            '<rect x="5" y="3" width="5" height="9" rx="2.5" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<path d="M3 10a4.5 4.5 0 0 0 9 0M7.5 14.5v3.5" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round"/>'
            '<rect x="13.5" y="9" width="8.5" height="7" rx="1.5" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<circle cx="17.7" cy="12.5" r="1.4" fill="#FFFFFF"/>'
        ),
        "qr": (
            '<rect x="3" y="3" width="7" height="7" rx="1.2" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<rect x="14" y="3" width="7" height="7" rx="1.2" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<rect x="3" y="14" width="7" height="7" rx="1.2" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<rect x="5.5" y="5.5" width="2" height="2" fill="#FFFFFF"/>'
            '<rect x="16.5" y="5.5" width="2" height="2" fill="#FFFFFF"/>'
            '<rect x="5.5" y="16.5" width="2" height="2" fill="#FFFFFF"/>'
            '<path d="M14 14h3v3h-3zM18 18h3v3h-3zM14 20h2" stroke="#FFFFFF" stroke-width="2" fill="none"/>'
        ),
        "shield": (
            '<path d="M12 3l7.5 3v6c0 4.8-3.2 8.2-7.5 9.5C7.7 20.2 4.5 16.8 4.5 12V6L12 3z" '
            'fill="none" stroke="#FF1E48" stroke-width="2" stroke-linejoin="round"/>'
            '<polyline points="9 12 11.2 14.2 15.5 9.8" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'
        ),
        "target": (
            '<circle cx="12" cy="12" r="9" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<circle cx="12" cy="12" r="5" fill="none" stroke="#FFFFFF" stroke-opacity="0.85" stroke-width="1.8"/>'
            '<circle cx="12" cy="12" r="2" fill="#FF1E48"/>'
        ),
        "clock": (
            '<circle cx="12" cy="12" r="9" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<polyline points="12 7 12 12 15.8 14" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'
        ),
        "ban": (
            '<circle cx="12" cy="12" r="9" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<line x1="6" y1="6" x2="18" y2="18" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'
        ),
        "map": (
            '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<circle cx="12" cy="9.5" r="2.4" fill="#FFFFFF"/>'
        ),
        "lock": (
            '<rect x="5" y="11" width="14" height="10" rx="2" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<path d="M8 11V7a4 4 0 0 1 8 0v4" fill="none" stroke="#FFFFFF" stroke-width="2"/>'
        ),
        "chart": (
            '<rect x="4" y="13" width="3.5" height="7" rx="1" fill="#FFFFFF" fill-opacity="0.75"/>'
            '<rect x="10.2" y="9" width="3.5" height="11" rx="1" fill="#FF1E48"/>'
            '<rect x="16.5" y="4" width="3.5" height="16" rx="1" fill="#FFFFFF"/>'
        ),
        "check": (
            '<circle cx="12" cy="12" r="9" fill="none" stroke="#FF1E48" stroke-width="2"/>'
            '<polyline points="8.5 12.2 11 14.7 16 9.5" fill="none" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round"/>'
        ),
        "store": (
            '<path d="M3.5 9L5 4.5h14L20.5 9v1.8a2.7 2.7 0 0 1-5.4 0 2.7 2.7 0 0 1-5.4 0 2.7 2.7 0 0 1-5.4 0V9z" '
            'fill="none" stroke="#FF1E48" stroke-width="2" stroke-linejoin="round"/>'
            '<path d="M5.5 13.5V20h13v-6.5" fill="none" stroke="#FFFFFF" stroke-width="2"/>'
        ),
    }
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">'
        f"{svgs.get(kind, svgs['vertex'])}</svg>"
    )


def _footer(page_num: int, synthetic: bool = False) -> str:
    center = '<div class="synth-badge">DADOS SINTÉTICOS</div>' if synthetic else "<div></div>"
    return (
        '<div class="slide-footer">'
        f'<div class="page-num">{page_num}</div>'
        f"{center}"
        f'<div class="footer-brand">{_brand_lockup(0.86)}</div>'
        "</div>"
    )


BASE_CSS = """
@page {
  size: 20in 11.25in;
  margin: 0;
}
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  -webkit-print-color-adjust: exact !important;
  print-color-adjust: exact !important;
}
html, body {
  width: 1920px;
  background: #030001;
  color: #FFFFFF;
  font-family: 'Nunito Sans', 'Segoe UI', Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  font-variant-numeric: tabular-nums;
}
h1, h2, h3, .font-display {
  font-family: 'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif;
  letter-spacing: -0.02em;
}
.slide-page {
  position: relative;
  width: 1920px;
  height: 1079px;
  overflow: hidden;
  padding: 90px 128px 108px 128px;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  background: radial-gradient(ellipse 95% 58% at 50% -6%, #590617 0%, #2C030B 38%, #0E0104 68%, #030001 100%);
  page-break-after: always;
  break-after: page;
}
.slide-page:last-child {
  page-break-after: auto;
  break-after: auto;
}
.red-banner {
  display: inline-block;
  align-self: flex-start;
  background: #FF0938;
  color: #FFFFFF;
  font-family: 'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif;
  font-size: 44px;
  font-weight: 800;
  line-height: 1.12;
  padding: 12px 28px 14px 28px;
  border-radius: 5px;
  margin-bottom: 20px;
  letter-spacing: -0.02em;
}
.lead-copy {
  font-size: 25px;
  line-height: 1.35;
  color: #EBE5E7;
  margin-bottom: 32px;
  max-width: 1560px;
}
.wine-card {
  background: linear-gradient(180deg, rgba(38, 6, 13, 0.78) 0%, rgba(12, 2, 4, 0.94) 100%);
  border: 1.5px solid rgba(195, 24, 54, 0.58);
  border-radius: 18px;
  box-shadow: 0 0 34px rgba(255, 9, 56, 0.11);
  padding: 28px 30px;
}
.wine-strip {
  background: linear-gradient(90deg, rgba(66, 7, 19, 0.78) 0%, rgba(34, 4, 10, 0.88) 55%, rgba(66, 7, 19, 0.78) 100%);
  border: 1.5px solid rgba(195, 24, 54, 0.52);
  border-radius: 18px;
  padding: 24px 36px;
}
.icon-box {
  width: 60px;
  height: 60px;
  border-radius: 15px;
  background: rgba(145, 12, 36, 0.42);
  border: 1px solid rgba(255, 30, 72, 0.40);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.big-red {
  font-family: 'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif;
  font-size: 68px;
  font-weight: 800;
  color: #FF0938;
  line-height: 1.04;
  letter-spacing: -0.03em;
}
.card-h3 {
  font-family: 'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif;
  font-size: 28px;
  font-weight: 700;
  color: #FFFFFF;
  line-height: 1.2;
}
.card-p {
  font-size: 21px;
  line-height: 1.4;
  color: #D9D0D3;
}
.grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 28px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 28px; }
.grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; }
.browser-frame {
  border-radius: 16px;
  overflow: hidden;
  border: 1.5px solid rgba(210, 32, 65, 0.65);
  background: #140307;
  box-shadow: 0 18px 42px rgba(0, 0, 0, 0.55);
  display: flex;
  flex-direction: column;
}
.browser-top {
  height: 34px;
  background: #23060D;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 14px;
}
.dots { display: flex; gap: 6px; }
.dot { width: 9px; height: 9px; border-radius: 50%; background: rgba(255, 255, 255, 0.25); }
.dot.r { background: #FF0938; }
.slide-footer {
  position: absolute;
  left: 128px;
  right: 128px;
  bottom: 42px;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
}
.page-num {
  font-size: 20px;
  color: #9E9095;
  font-weight: 600;
}
.synth-badge {
  border: 1.5px solid #C81E3E;
  color: #FF2A52;
  font-family: 'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif;
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 0.22em;
  padding: 6px 24px;
  border-radius: 999px;
  text-transform: uppercase;
}
.footer-brand { justify-self: end; }
.brand-lockup { display: inline-flex; align-items: center; }
.genai-word {
  display: inline-flex;
  align-items: baseline;
  font-family: 'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif;
  line-height: 1;
}
.genai-gen { font-weight: 800; color: #FFFFFF; letter-spacing: -0.03em; }
"""


def _wrap_html(title: str, body_html: str) -> str:
    return (
        "<!DOCTYPE html>\n"
        '<html lang="pt-BR">\n'
        "<head>\n"
        '  <meta charset="UTF-8" />\n'
        f"  <title>{title}</title>\n"
        '  <link rel="preconnect" href="https://fonts.googleapis.com" />\n'
        '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />\n'
        '  <link href="https://fonts.googleapis.com/css2?family=Nunito+Sans:wght@400;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet" />\n'
        f"  <style>{BASE_CSS}</style>\n"
        "</head>\n"
        f"<body>\n{body_html}\n</body>\n"
        "</html>\n"
    )


def _architecture_svg_block() -> str:
    """Diagrama visual GCP com logos vetoriais, pouco texto e setas 100% alinhadas."""
    return f"""
<svg viewBox="0 0 1664 670" width="1664" height="670" xmlns="http://www.w3.org/2000/svg" style="display:block;">
  <defs>
    <!-- Marker único apontando para direita: orient="auto" alinha em qualquer direção -->
    <marker id="arrRed" markerWidth="11" markerHeight="11" refX="8" refY="5" orient="auto">
      <path d="M0,1 L9,5 L0,9 Z" fill="#FF0938"/>
    </marker>
    <marker id="arrSoft" markerWidth="11" markerHeight="11" refX="8" refY="5" orient="auto">
      <path d="M0,1 L9,5 L0,9 Z" fill="#E6C9CF"/>
    </marker>
    <linearGradient id="gCard" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#28060E" stop-opacity="0.94"/>
      <stop offset="100%" stop-color="#0D0205" stop-opacity="0.98"/>
    </linearGradient>
  </defs>

  <!-- COLUNA 1: CANAIS & USUÁRIOS -->
  <rect x="0" y="18" width="320" height="624" rx="18" fill="url(#gCard)" stroke="#8F162D" stroke-width="1.6"/>
  <rect x="24" y="42" width="272" height="40" rx="6" fill="#FF0938"/>
  <text x="160" y="68" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="800" fill="#FFFFFF">1. CANAIS</text>

  <g transform="translate(24,106)">
    <rect width="272" height="148" rx="14" fill="#140307" stroke="#6E1224" stroke-width="1.3"/>
    <g transform="translate(18,22)">{_brand_icon("chart", 36)}</g>
    <text x="68" y="46" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Time iFood</text>
    <text x="18" y="88" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Carteira ML, Funil &amp; Levas</text>
    <text x="18" y="122" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="700" fill="#FF4D6D">/interno</text>
  </g>

  <g transform="translate(24,274)">
    <rect width="272" height="156" rx="14" fill="#140307" stroke="#6E1224" stroke-width="1.3"/>
    <g transform="translate(18,22)">{_brand_icon("whatsapp", 36)}</g>
    <text x="68" y="46" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">WhatsApp Convite</text>
    <text x="18" y="88" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Bagzinho: voz, foto e texto</text>
    <text x="18" y="126" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="700" fill="#FF4D6D">/diagnostico (Pré-conta)</text>
  </g>

  <g transform="translate(24,450)">
    <rect width="272" height="162" rx="14" fill="#140307" stroke="#6E1224" stroke-width="1.3"/>
    <g transform="translate(18,22)">{_brand_icon("store", 36)}</g>
    <text x="68" y="46" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Portal Parceiro</text>
    <text x="18" y="88" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Playbook, QR e Giftback</text>
    <text x="18" y="128" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="700" fill="#FF4D6D">/parceiro + Consultor IA</text>
  </g>

  <!-- SETA 1 -> 2 -->
  <line x1="322" y1="330" x2="380" y2="330" stroke="#FF0938" stroke-width="3.2" marker-end="url(#arrRed)"/>
  <text x="351" y="315" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="14" font-weight="700" fill="#FFB3C1">HTTPS</text>

  <!-- COLUNA 2: FIREBASE HOSTING -->
  <rect x="386" y="140" width="292" height="380" rx="18" fill="url(#gCard)" stroke="#C31836" stroke-width="1.8"/>
  <rect x="410" y="166" width="244" height="40" rx="6" fill="#FF0938"/>
  <text x="532" y="192" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="17" font-weight="800" fill="#FFFFFF">2. FIREBASE HOSTING</text>
  <g transform="translate(504,226)">{_brand_icon("firebase", 56)}</g>
  <text x="532" y="314" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="24" font-weight="800" fill="#FFFFFF">CDN Global + SPA</text>
  <text x="532" y="352" text-anchor="middle" font-family="Nunito Sans, sans-serif" font-size="18" fill="#D9D0D3">React · TypeScript</text>
  <text x="532" y="382" text-anchor="middle" font-family="Nunito Sans, sans-serif" font-size="18" fill="#D9D0D3">Voz e Foto no Browser</text>
  <rect x="410" y="430" width="244" height="48" rx="10" fill="#140307" stroke="#FF0938" stroke-width="1.3"/>
  <text x="532" y="460" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="15" font-weight="700" fill="#FFFFFF">ifood-comer-fora-2027.web.app</text>

  <!-- SETA 2 -> 3 -->
  <line x1="680" y1="330" x2="738" y2="330" stroke="#FF0938" stroke-width="3.2" marker-end="url(#arrRed)"/>
  <text x="709" y="315" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="14" font-weight="700" fill="#FFB3C1">REST</text>

  <!-- COLUNA 3: CLOUD RUN -->
  <rect x="744" y="18" width="444" height="624" rx="18" fill="url(#gCard)" stroke="#FF0938" stroke-width="2"/>
  <g transform="translate(768,40)">
    <rect width="396" height="44" rx="6" fill="#FF0938"/>
    <g transform="translate(14,7)">{_brand_icon("cloud_run", 30)}</g>
    <text x="214" y="29" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="800" fill="#FFFFFF">3. CLOUD RUN · SÃO PAULO</text>
  </g>

  <g transform="translate(768,108)">
    <rect width="396" height="114" rx="14" fill="#140307" stroke="#8F162D" stroke-width="1.3"/>
    <g transform="translate(18,22)">{_brand_icon("shield", 36)}</g>
    <text x="68" y="46" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Motor Determinístico</text>
    <text x="68" y="78" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Trava 19h–21h30, cota e projeção</text>
  </g>

  <g transform="translate(768,238)">
    <rect width="396" height="114" rx="14" fill="#140307" stroke="#8F162D" stroke-width="1.3"/>
    <g transform="translate(18,22)">{_brand_icon("ml", 36)}</g>
    <text x="68" y="46" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Inferência ML (0.91)</text>
    <text x="68" y="78" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Re-score em tempo real &amp; Levas</text>
  </g>

  <g transform="translate(768,368)">
    <rect width="396" height="114" rx="14" fill="#140307" stroke="#8F162D" stroke-width="1.3"/>
    <g transform="translate(18,22)">{_brand_icon("vertex", 36)}</g>
    <text x="68" y="46" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Orquestrador Bagzinho</text>
    <text x="68" y="78" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">RAG 70/30, blindagem e fallback</text>
  </g>

  <g transform="translate(768,498)">
    <rect width="396" height="118" rx="14" fill="#140307" stroke="#8F162D" stroke-width="1.3"/>
    <g transform="translate(18,24)">{_brand_icon("whatsapp", 36)}</g>
    <text x="68" y="48" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">CRM Inbox &amp; Exportação</text>
    <text x="68" y="80" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Regra 24h, Kanban e PDF / CSV</text>
  </g>

  <!-- SETAS 3 -> 4 (ADC, Socket, Colab) -->
  <line x1="1190" y1="130" x2="1262" y2="130" stroke="#FF0938" stroke-width="3.2" marker-end="url(#arrRed)"/>
  <text x="1226" y="116" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="13.5" font-weight="700" fill="#FFB3C1">IAM</text>

  <line x1="1190" y1="368" x2="1262" y2="368" stroke="#FF0938" stroke-width="3.2" marker-end="url(#arrRed)"/>
  <text x="1226" y="354" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="13.5" font-weight="700" fill="#FFB3C1">Socket</text>

  <line x1="1262" y1="566" x2="1196" y2="566" stroke="#E6C9CF" stroke-width="2.6" stroke-dasharray="6 5" marker-end="url(#arrSoft)"/>
  <text x="1229" y="551" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="13.5" font-weight="700" fill="#D9D0D3">Treino</text>

  <!-- COLUNA 4: SERVIÇOS GERENCIADOS GCP -->
  <rect x="1270" y="18" width="394" height="224" rx="18" fill="url(#gCard)" stroke="#C31836" stroke-width="1.6"/>
  <rect x="1294" y="42" width="346" height="40" rx="6" fill="#FF0938"/>
  <text x="1467" y="68" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="800" fill="#FFFFFF">4. VERTEX AI (GCP)</text>
  <g transform="translate(1300,114)">{_brand_icon("vertex", 44)}</g>
  <text x="1360" y="132" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Gemini Flash Multimodal</text>
  <text x="1360" y="160" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Texto, voz e foto estruturados</text>
  <text x="1300" y="206" font-family="Plus Jakarta Sans, sans-serif" font-size="18.5" font-weight="700" fill="#FF4D6D">+ Embeddings 768d (RAG Híbrido)</text>

  <rect x="1270" y="262" width="394" height="216" rx="18" fill="url(#gCard)" stroke="#C31836" stroke-width="1.6"/>
  <rect x="1294" y="286" width="346" height="40" rx="6" fill="#FF0938"/>
  <text x="1467" y="312" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="800" fill="#FFFFFF">5. CLOUD SQL POSTGRES 16</text>
  <g transform="translate(1300,356)">{_brand_icon("cloud_sql", 44)}</g>
  <text x="1360" y="374" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Persistência ACID</text>
  <text x="1360" y="402" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">2.500 lojas, scores, funil e planos</text>
  <text x="1300" y="446" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="700" fill="#FF4D6D">Unix Socket Privado · São Paulo</text>

  <rect x="1270" y="498" width="394" height="144" rx="18" fill="url(#gCard)" stroke="#8F162D" stroke-width="1.4"/>
  <g transform="translate(1300,536)">{_brand_icon("colab", 44)}</g>
  <text x="1360" y="556" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Google Colab + B2B</text>
  <text x="1360" y="586" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Treino scikit-learn · Places &amp; CNPJ</text>
</svg>
"""


def _bagzinho_svg_block(bagzinho_uri: str) -> str:
    """Diagrama visual do Agente Bagzinho com ícones, avatar e setas verticais corrigidas."""
    return f"""
<svg viewBox="0 0 1664 670" width="1664" height="670" xmlns="http://www.w3.org/2000/svg" style="display:block;">
  <defs>
    <!-- Marker único apontando para direita: orient="auto" garante direção exata mesmo em setas verticais! -->
    <marker id="bagArr" markerWidth="11" markerHeight="11" refX="8" refY="5" orient="auto">
      <path d="M0,1 L9,5 L0,9 Z" fill="#FF0938"/>
    </marker>
    <marker id="bagArrSoft" markerWidth="11" markerHeight="11" refX="8" refY="5" orient="auto">
      <path d="M0,1 L9,5 L0,9 Z" fill="#E6C9CF"/>
    </marker>
    <linearGradient id="bgWine" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#28060E" stop-opacity="0.94"/>
      <stop offset="100%" stop-color="#0D0205" stop-opacity="0.98"/>
    </linearGradient>
    <clipPath id="bagClip">
      <circle cx="152" cy="154" r="58"/>
    </clipPath>
  </defs>

  <!-- BLOCO 1: ENTRADA MULTIMODAL -->
  <rect x="0" y="18" width="304" height="446" rx="18" fill="url(#bgWine)" stroke="#C31836" stroke-width="1.6"/>
  <rect x="20" y="40" width="264" height="38" rx="6" fill="#FF0938"/>
  <text x="152" y="65" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="800" fill="#FFFFFF">1. ENTRADA MULTIMODAL</text>

  <circle cx="152" cy="154" r="61" fill="none" stroke="#FF0938" stroke-width="2.6"/>
  <image href="{bagzinho_uri}" x="94" y="96" width="116" height="116" clip-path="url(#bagClip)" preserveAspectRatio="xMidYMid slice"/>

  <g transform="translate(132,232)">{_brand_icon("mic_cam", 40)}</g>
  <text x="152" y="302" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="22" font-weight="700" fill="#FFFFFF">Texto, Voz ou Foto</text>
  <text x="152" y="334" text-anchor="middle" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">Áudio gravado c/ prévia</text>
  <text x="152" y="360" text-anchor="middle" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">e foto de salão / QR Code</text>

  <rect x="24" y="384" width="256" height="58" rx="12" fill="#140307" stroke="#6E1224" stroke-width="1.2"/>
  <text x="152" y="419" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="700" fill="#FF4D6D">Pré-conta &amp; Pós-conta</text>

  <!-- SETA 1 -> 2 -->
  <line x1="306" y1="242" x2="342" y2="242" stroke="#FF0938" stroke-width="3.2" marker-end="url(#bagArr)"/>

  <!-- BLOCO 2: DEFESA 3 CAMADAS -->
  <rect x="348" y="18" width="298" height="446" rx="18" fill="url(#bgWine)" stroke="#C31836" stroke-width="1.6"/>
  <rect x="368" y="40" width="258" height="38" rx="6" fill="#FF0938"/>
  <text x="497" y="65" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="800" fill="#FFFFFF">2. DEFESA 3 CAMADAS</text>

  <g transform="translate(473,96)">{_brand_icon("lock", 48)}</g>

  <rect x="368" y="158" width="258" height="82" rx="12" fill="#140307" stroke="#6E1224" stroke-width="1.2"/>
  <text x="386" y="191" font-family="Plus Jakarta Sans, sans-serif" font-size="18.5" font-weight="700" fill="#FFFFFF">1. Pré-Filtro</text>
  <text x="386" y="220" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#D9D0D3">Bloqueia jailbreak e burlas</text>

  <rect x="368" y="254" width="258" height="86" rx="12" fill="#140307" stroke="#6E1224" stroke-width="1.2"/>
  <text x="386" y="287" font-family="Plus Jakarta Sans, sans-serif" font-size="18.5" font-weight="700" fill="#FFFFFF">2. Isolamento XML</text>
  <text x="386" y="316" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#D9D0D3">Separa chat de dados reais</text>

  <rect x="368" y="354" width="258" height="88" rx="12" fill="#140307" stroke="#6E1224" stroke-width="1.2"/>
  <text x="386" y="387" font-family="Plus Jakarta Sans, sans-serif" font-size="18.5" font-weight="700" fill="#FFFFFF">3. Pós-Validação</text>
  <text x="386" y="416" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#D9D0D3">Valida cota 10–75% e sanitiza</text>

  <!-- SETA 2 -> 3 -->
  <line x1="648" y1="242" x2="684" y2="242" stroke="#FF0938" stroke-width="3.2" marker-end="url(#bagArr)"/>

  <!-- BLOCO 3: RAG HÍBRIDO -->
  <rect x="690" y="18" width="298" height="446" rx="18" fill="url(#bgWine)" stroke="#C31836" stroke-width="1.6"/>
  <rect x="710" y="40" width="258" height="38" rx="6" fill="#FF0938"/>
  <text x="839" y="65" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="800" fill="#FFFFFF">3. RAG HÍBRIDO</text>

  <text x="839" y="138" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="46" font-weight="800" fill="#FF0938">70% / 30%</text>
  <text x="839" y="170" text-anchor="middle" font-family="Nunito Sans, sans-serif" font-size="17.5" fill="#D9D0D3">Vetorial Vertex + Lexical TF-IDF</text>

  <rect x="710" y="196" width="258" height="246" rx="12" fill="#140307" stroke="#6E1224" stroke-width="1.2"/>
  <text x="728" y="230" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="700" fill="#FFFFFF">12 Políticas Oficiais</text>
  <text x="728" y="266" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#D9D0D3">• Corte de Dark Kitchens</text>
  <text x="728" y="298" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#D9D0D3">• Trava pico 19h–21h30</text>
  <text x="728" y="330" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#D9D0D3">• Giftback &amp; QR de Mesa</text>
  <text x="728" y="362" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#D9D0D3">• Rollout &amp; Privacidade</text>
  <text x="728" y="408" font-family="Plus Jakarta Sans, sans-serif" font-size="15.5" font-weight="700" fill="#FF4D6D">+ Boost pelo perfil da loja</text>

  <!-- SETA 3 -> 4 -->
  <line x1="990" y1="242" x2="1026" y2="242" stroke="#FF0938" stroke-width="3.2" marker-end="url(#bagArr)"/>

  <!-- BLOCO 4: GEMINI FLASH -->
  <rect x="1032" y="18" width="298" height="446" rx="18" fill="url(#bgWine)" stroke="#FF0938" stroke-width="1.8"/>
  <rect x="1052" y="40" width="258" height="38" rx="6" fill="#FF0938"/>
  <text x="1181" y="65" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="800" fill="#FFFFFF">4. GEMINI FLASH</text>

  <g transform="translate(1157,96)">{_brand_icon("vertex", 48)}</g>

  <text x="1181" y="178" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">6 Pilares + 3 Few-Shot</text>
  <text x="1054" y="216" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">• Apresenta o programa</text>
  <text x="1054" y="246" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">• Tira dúvidas via RAG</text>
  <text x="1054" y="276" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">• Cita histórico Delivery</text>
  <text x="1054" y="306" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">• Corta dark kitchen no ato</text>

  <rect x="1052" y="332" width="258" height="110" rx="12" fill="#140307" stroke="#6E1224" stroke-width="1.2"/>
  <text x="1181" y="372" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="700" fill="#FF4D6D">Saída JSON Estrita</text>
  <text x="1181" y="404" text-anchor="middle" font-family="Nunito Sans, sans-serif" font-size="16" fill="#D9D0D3">Zero cálculo livre pela LLM</text>

  <!-- SETA 4 -> 5 -->
  <line x1="1332" y1="242" x2="1368" y2="242" stroke="#FF0938" stroke-width="3.2" marker-end="url(#bagArr)"/>

  <!-- BLOCO 5: MOTOR DETERMINÍSTICO -->
  <rect x="1374" y="18" width="290" height="446" rx="18" fill="url(#bgWine)" stroke="#C31836" stroke-width="1.6"/>
  <rect x="1394" y="40" width="250" height="38" rx="6" fill="#FF0938"/>
  <text x="1519" y="65" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="800" fill="#FFFFFF">5. MOTOR ZERO CHUTE</text>

  <g transform="translate(1495,96)">{_brand_icon("shield", 48)}</g>

  <text x="1519" y="178" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">Cálculo Exato &amp; Ação</text>
  <text x="1398" y="216" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">• Visitas, receita &amp; SLA</text>
  <text x="1398" y="246" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">• Playbook em 4 fases</text>
  <text x="1398" y="276" font-family="Nunito Sans, sans-serif" font-size="17" fill="#D9D0D3">• Salvo no Cloud SQL</text>

  <rect x="1394" y="302" width="250" height="140" rx="14" fill="#FF0938"/>
  <text x="1519" y="352" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="20" font-weight="800" fill="#FFFFFF">Diagnóstico 100%</text>
  <text x="1519" y="384" text-anchor="middle" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#FFFFFF">Botão no chat já leva</text>
  <text x="1519" y="410" text-anchor="middle" font-family="Nunito Sans, sans-serif" font-size="16.5" fill="#FFFFFF">à conta preenchida</text>

  <!-- SETAS VERTICAIS CORRIGIDAS APONTANDO PARA BAIXO -->
  <line x1="497" y1="466" x2="497" y2="512" stroke="#E6C9CF" stroke-width="2.6" marker-end="url(#bagArrSoft)"/>
  <line x1="1181" y1="466" x2="1181" y2="512" stroke="#E6C9CF" stroke-width="2.6" marker-end="url(#bagArrSoft)"/>

  <!-- CAIXAS INFERIORES -->
  <rect x="0" y="522" width="816" height="120" rx="16" fill="#160409" stroke="#8F162D" stroke-width="1.4"/>
  <g transform="translate(26,558)">{_brand_icon("whatsapp", 44)}</g>
  <text x="88" y="572" font-family="Plus Jakarta Sans, sans-serif" font-size="22" font-weight="700" fill="#FFFFFF">Human-in-the-Loop (Escalonamento)</text>
  <text x="88" y="608" font-family="Nunito Sans, sans-serif" font-size="18" fill="#D9D0D3">Pedido de atendente ou taxa abre ticket direto na fila comercial do iFood.</text>

  <rect x="848" y="522" width="816" height="120" rx="16" fill="#160409" stroke="#8F162D" stroke-width="1.4"/>
  <g transform="translate(874,558)">{_brand_icon("check", 44)}</g>
  <text x="936" y="572" font-family="Plus Jakarta Sans, sans-serif" font-size="22" font-weight="700" fill="#FFFFFF">Contingência Automática e Paridade</text>
  <text x="936" y="608" font-family="Nunito Sans, sans-serif" font-size="18" fill="#D9D0D3">Se a IA oscilar, NLU determinístico + TF-IDF assume sem afetar números.</text>
</svg>
"""


def build_deck_html(
    bagzinho_uri: str,
    screen_interno: str,
    screen_diag: str,
    screen_parceiro: str,
) -> str:
    slides: list[str] = []

    # SLIDE 1 — CAPA (estilo Pág. 1 oficial)
    slides.append(
        f"""
<section class="slide-page" style="justify-content:space-between;padding:86px 128px 90px 128px;">
  <div>{_brand_lockup(1.42)}</div>

  <div style="display:grid;grid-template-columns:1.35fr 0.75fr;gap:64px;align-items:center;">
    <div>
      <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:21px;font-weight:700;letter-spacing:0.20em;color:#FF1E48;text-transform:uppercase;margin-bottom:24px;">
        CASE AI BUILDER · IFOOD COMER FORA
      </div>
      <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:78px;font-weight:800;line-height:1.02;color:#FFFFFF;margin-bottom:14px;">
        PONTE
      </div>
      <div style="display:inline-block;background:#FF0938;padding:10px 30px 14px 30px;border-radius:6px;margin-bottom:34px;">
        <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:72px;font-weight:800;line-height:1.0;color:#FFFFFF;">DELIVERY → SALÃO</span>
      </div>
      <p style="font-size:27px;line-height:1.4;color:#EBE5E7;max-width:920px;">
        Qualificação com ML, prospecção comercial e Bagzinho multimodal para dobrar o Comer Fora protegendo o delivery.
      </p>
    </div>

    <div class="wine-card" style="padding:36px;display:flex;flex-direction:column;align-items:center;text-align:center;gap:22px;">
      <div style="padding:6px;border-radius:999px;border:3px solid #FF0938;box-shadow:0 0 42px rgba(255,9,56,0.36);">
        <img src="{bagzinho_uri}" alt="Bagzinho iFood" style="width:196px;height:196px;border-radius:999px;object-fit:cover;display:block;" />
      </div>
      <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:24px;font-weight:800;color:#FFFFFF;">Aplicação ao Vivo</div>
      <div style="background:#FF0938;border-radius:10px;padding:12px 22px;font-family:'Plus Jakarta Sans',sans-serif;font-size:19px;font-weight:800;color:#FFFFFF;">
        ifood-comer-fora-2027.web.app
      </div>
      <div style="display:flex;gap:14px;align-items:center;justify-content:center;padding-top:6px;">
        {_brand_icon("firebase", 30)}
        {_brand_icon("cloud_run", 30)}
        {_brand_icon("cloud_sql", 30)}
        {_brand_icon("vertex", 30)}
      </div>
    </div>
  </div>

  <div style="display:flex;align-items:center;justify-content:space-between;color:#9E9095;font-size:18px;">
    <span>Firebase Hosting · Cloud Run · Cloud SQL PostgreSQL 16 · Vertex AI</span>
    <span>100% Dados Sintéticos · LGPD</span>
  </div>
</section>
"""
    )

    # SLIDE 2 — DESCONSTRUÇÃO DOS 75% (Números + Gráfico Visual SVG)
    slides.append(
        f"""
<section class="slide-page">
  <div class="red-banner">Por que 75% só delivery não é homogêneo</div>
  <p class="lead-copy">
    Abordar essa base como massa única gera perda comercial: o verdadeiro gargalo une praça, salão físico e proteção no pico.
  </p>

  <div style="display:grid;grid-template-columns:0.88fr 1.12fr;gap:36px;flex:1;align-items:stretch;">
    <div style="display:flex;flex-direction:column;justify-content:space-between;gap:20px;">
      <div class="wine-card" style="display:flex;align-items:center;gap:28px;padding:28px 34px;flex:1;">
        <div class="big-red" style="min-width:210px;">65 mi</div>
        <div class="card-p">usuários iFood frente à meta de <strong style="color:#fff;">2,5M → 5M</strong> no Comer Fora até 2028.</div>
      </div>
      <div class="wine-card" style="display:flex;align-items:center;gap:28px;padding:28px 34px;flex:1;">
        <div class="big-red" style="min-width:210px;">75%</div>
        <div class="card-p">dos 400 mil parceiros operam só no delivery — onde moram as oportunidades reais.</div>
      </div>
      <div class="wine-card" style="display:flex;align-items:center;gap:28px;padding:28px 34px;flex:1;">
        <div class="big-red" style="min-width:210px;">20%</div>
        <div class="card-p">apenas divulgam o Comer Fora no salão, deixando 80% do fluxo sem retorno.</div>
      </div>
    </div>

    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:space-between;padding:34px 36px;">
      <div class="card-h3" style="font-size:28px;">O que existe dentro dos 75% Só-Delivery</div>
      <svg viewBox="0 0 760 410" width="100%" height="410" xmlns="http://www.w3.org/2000/svg">
        <!-- Barra 1 -->
        <text x="0" y="34" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">1. Fora da praça ativa (rollout)</text>
        <rect x="0" y="48" width="760" height="32" rx="8" fill="#18050A"/>
        <rect x="0" y="48" width="490" height="32" rx="8" fill="#591223"/>
        <text x="510" y="71" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="700" fill="#B89FA7">Pré-cadastro regional</text>

        <!-- Barra 2 -->
        <text x="0" y="132" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">2. Dark kitchens sem salão</text>
        <rect x="0" y="146" width="760" height="32" rx="8" fill="#18050A"/>
        <rect x="0" y="146" width="236" height="32" rx="8" fill="#8C122B"/>
        <text x="256" y="169" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="700" fill="#FF6B84">31% dos não adeptos → Bloquear</text>

        <!-- Barra 3 -->
        <text x="0" y="230" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">3. Salão real com pico saturado (&gt;=82%)</text>
        <rect x="0" y="244" width="760" height="32" rx="8" fill="#18050A"/>
        <rect x="0" y="244" width="184" height="32" rx="8" fill="#C81432"/>
        <text x="204" y="267" font-family="Plus Jakarta Sans, sans-serif" font-size="18" font-weight="700" fill="#FFD1D9">468 lojas → Trava 19h–21h30</text>

        <!-- Barra 4 -->
        <text x="0" y="328" font-family="Plus Jakarta Sans, sans-serif" font-size="21" font-weight="700" fill="#FFFFFF">4. Salão pronto e ocioso (1ª Leva)</text>
        <rect x="0" y="342" width="760" height="36" rx="8" fill="#18050A"/>
        <rect x="0" y="342" width="290" height="36" rx="8" fill="#FF0938"/>
        <text x="310" y="367" font-family="Plus Jakarta Sans, sans-serif" font-size="20" font-weight="800" fill="#FFFFFF">142 lojas prioritárias · Foco imediato</text>
      </svg>
    </div>
  </div>
  {_footer(2, synthetic=True)}
</section>
"""
    )

    # SLIDE 3 — PONTE DELIVERY -> SALÃO (Timeline Visual com Setas Corrigidas)
    slides.append(
        f"""
<section class="slide-page">
  <div class="red-banner">A Ponte Delivery → Salão</div>
  <p class="lead-copy">
    Pipeline integrado que descobre salões ocultos, valida o ponto em segundos e guia a operação presencial sem atrasar entregas.
  </p>

  <svg viewBox="0 0 1664 385" width="1664" height="385" xmlns="http://www.w3.org/2000/svg" style="display:block;margin-bottom:26px;">
    <defs>
      <marker id="tlArr" markerWidth="11" markerHeight="11" refX="8" refY="5" orient="auto">
        <path d="M0,1 L9,5 L0,9 Z" fill="#FF0938"/>
      </marker>
    </defs>

    <!-- Card 1 -->
    <g transform="translate(0,10)">
      <rect width="366" height="350" rx="18" fill="#1D040A" stroke="#C31836" stroke-width="1.6"/>
      <text x="318" y="64" text-anchor="end" font-family="Plus Jakarta Sans, sans-serif" font-size="48" font-weight="800" fill="#7E6E73">01</text>
      <g transform="translate(30,30)">{_brand_icon("ml", 56)}</g>
      <text x="30" y="152" font-family="Plus Jakarta Sans, sans-serif" font-size="30" font-weight="800" fill="#FFFFFF">Qualificação ML</text>
      <text x="30" y="198" font-family="Nunito Sans, sans-serif" font-size="21" fill="#D9D0D3">Score 0–100 e corte de</text>
      <text x="30" y="228" font-family="Nunito Sans, sans-serif" font-size="21" fill="#D9D0D3">dark kitchens no início.</text>
      <rect x="30" y="274" width="306" height="44" rx="10" fill="#120205" stroke="#8F162D"/>
      <text x="183" y="302" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16.5" font-weight="700" fill="#FF4D6D">142 lojas na 1ª Leva</text>
    </g>

    <line x1="370" y1="185" x2="424" y2="185" stroke="#FF0938" stroke-width="3.5" marker-end="url(#tlArr)"/>

    <!-- Card 2 -->
    <g transform="translate(432,10)">
      <rect width="366" height="350" rx="18" fill="#1D040A" stroke="#C31836" stroke-width="1.6"/>
      <text x="318" y="64" text-anchor="end" font-family="Plus Jakarta Sans, sans-serif" font-size="48" font-weight="800" fill="#7E6E73">02</text>
      <g transform="translate(30,30)">{_brand_icon("whatsapp", 56)}</g>
      <text x="30" y="152" font-family="Plus Jakarta Sans, sans-serif" font-size="30" font-weight="800" fill="#FFFFFF">Prospecção CRM</text>
      <text x="30" y="198" font-family="Nunito Sans, sans-serif" font-size="21" fill="#D9D0D3">Revalidação Maps/CNPJ e</text>
      <text x="30" y="228" font-family="Nunito Sans, sans-serif" font-size="21" fill="#D9D0D3">disparo oficial WhatsApp.</text>
      <rect x="30" y="274" width="306" height="44" rx="10" fill="#120205" stroke="#8F162D"/>
      <text x="183" y="302" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16.5" font-weight="700" fill="#FF4D6D">Just-in-Time pré-convite</text>
    </g>

    <line x1="802" y1="185" x2="856" y2="185" stroke="#FF0938" stroke-width="3.5" marker-end="url(#tlArr)"/>

    <!-- Card 3 -->
    <g transform="translate(864,10)">
      <rect width="366" height="350" rx="18" fill="#1D040A" stroke="#FF0938" stroke-width="2"/>
      <text x="318" y="64" text-anchor="end" font-family="Plus Jakarta Sans, sans-serif" font-size="48" font-weight="800" fill="#7E6E73">03</text>
      <g transform="translate(30,30)">{_brand_icon("mic_cam", 56)}</g>
      <text x="30" y="152" font-family="Plus Jakarta Sans, sans-serif" font-size="30" font-weight="800" fill="#FFFFFF">Bagzinho IA</text>
      <text x="30" y="198" font-family="Nunito Sans, sans-serif" font-size="21" fill="#D9D0D3">Diagnóstico por voz, foto</text>
      <text x="30" y="228" font-family="Nunito Sans, sans-serif" font-size="21" fill="#D9D0D3">ou texto antes da conta.</text>
      <rect x="30" y="274" width="306" height="44" rx="10" fill="#FF0938"/>
      <text x="183" y="302" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16.5" font-weight="800" fill="#FFFFFF">Cálculo Zero Chute</text>
    </g>

    <line x1="1234" y1="185" x2="1288" y2="185" stroke="#FF0938" stroke-width="3.5" marker-end="url(#tlArr)"/>

    <!-- Card 4 -->
    <g transform="translate(1296,10)">
      <rect width="366" height="350" rx="18" fill="#1D040A" stroke="#C31836" stroke-width="1.6"/>
      <text x="318" y="64" text-anchor="end" font-family="Plus Jakarta Sans, sans-serif" font-size="48" font-weight="800" fill="#7E6E73">04</text>
      <g transform="translate(30,30)">{_brand_icon("qr", 56)}</g>
      <text x="30" y="152" font-family="Plus Jakarta Sans, sans-serif" font-size="30" font-weight="800" fill="#FFFFFF">Salão &amp; Giftback</text>
      <text x="30" y="198" font-family="Nunito Sans, sans-serif" font-size="21" fill="#D9D0D3">Playbook 4 fases, trava de</text>
      <text x="30" y="228" font-family="Nunito Sans, sans-serif" font-size="21" fill="#D9D0D3">pico e Display QR na mesa.</text>
      <rect x="30" y="274" width="306" height="44" rx="10" fill="#120205" stroke="#8F162D"/>
      <text x="183" y="302" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="16.5" font-weight="700" fill="#FF4D6D">Retorno recorrente</text>
    </g>
  </svg>

  <div class="wine-strip" style="flex:1;display:grid;grid-template-columns:1fr 1fr;gap:44px;align-items:center;">
    <div style="display:flex;align-items:center;gap:22px;">
      <div class="icon-box">{_brand_icon("store", 34)}</div>
      <div>
        <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:22px;font-weight:700;color:#FFFFFF;">Para quem resolvemos</div>
        <div class="card-p" style="font-size:19.5px;">Expansão iFood (priorização) + Restaurante (mesas cheias sem atrasar entregas).</div>
      </div>
    </div>
    <div style="display:flex;align-items:center;gap:22px;">
      <div class="icon-box">{_brand_icon("check", 34)}</div>
      <div>
        <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:22px;font-weight:700;color:#FFFFFF;">Como medimos sucesso</div>
        <div class="card-p" style="font-size:19.5px;">0% dark kitchen na 1ª leva · SLA delivery &gt;= 95% · Adoção de QR &amp; Giftback.</div>
      </div>
    </div>
  </div>
  {_footer(3, synthetic=True)}
</section>
"""
    )

    # SLIDE 4 — BASE SINTÉTICA + MAPA DAS 12 PRAÇAS + 2 TEMPOS VISUAL
    slides.append(
        f"""
<section class="slide-page">
  <div class="red-banner">Base 100% sintética e validação em 2 tempos</div>
  <p class="lead-copy">
    Banco PostgreSQL 16 gerenciado na GCP sem dados reais ou pessoais, reproduzindo territorialidade e gargalos de operação.
  </p>

  <div class="grid-3" style="margin-bottom:28px;">
    <div class="wine-card" style="display:flex;align-items:center;gap:24px;padding:24px 28px;">
      <div class="icon-box">{_brand_icon("cloud_sql", 36)}</div>
      <div>
        <div class="big-red" style="font-size:52px;">2.500</div>
        <div class="card-p" style="font-size:19px;">lojas em 12 praças (553 adeptas)</div>
      </div>
    </div>
    <div class="wine-card" style="display:flex;align-items:center;gap:24px;padding:24px 28px;">
      <div class="icon-box">{_brand_icon("ban", 36)}</div>
      <div>
        <div class="big-red" style="font-size:52px;">604</div>
        <div class="card-p" style="font-size:19px;">dark kitchens para stress-test</div>
      </div>
    </div>
    <div class="wine-card" style="display:flex;align-items:center;gap:24px;padding:24px 28px;">
      <div class="icon-box">{_brand_icon("clock", 36)}</div>
      <div>
        <div class="big-red" style="font-size:52px;">468</div>
        <div class="card-p" style="font-size:19px;">lojas c/ pico crítico &gt;= 82%</div>
      </div>
    </div>
  </div>

  <div class="grid-2" style="flex:1;align-items:stretch;">
    <!-- Visual 12 praças -->
    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:space-between;">
      <div class="card-h3" style="font-size:25px;">Recorte Territorial: 12 Praças</div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;">
        <div style="background:#140307;border:1.5px solid #FF0938;border-radius:12px;padding:16px 18px;">
          <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:28px;font-weight:800;color:#FF0938;">5 Ativas</div>
          <div class="card-p" style="font-size:17.5px;">SP · BH · BSB · CWB · CPS (~31% adesão)</div>
        </div>
        <div style="background:#140307;border:1px solid #8F162D;border-radius:12px;padding:16px 18px;">
          <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:28px;font-weight:800;color:#FFFFFF;">3 Expansão</div>
          <div class="card-p" style="font-size:17.5px;">RJ · REC · POA (~10% adesão)</div>
        </div>
        <div style="background:#140307;border:1px solid #6E1224;border-radius:12px;padding:16px 18px;">
          <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:28px;font-weight:800;color:#D9D0D3;">2 Planejadas</div>
          <div class="card-p" style="font-size:17.5px;">GYN · FLN (pré-cadastro regional)</div>
        </div>
        <div style="background:#140307;border:1px solid #4A0E1B;border-radius:12px;padding:16px 18px;">
          <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:28px;font-weight:800;color:#9E9095;">2 Fora</div>
          <div class="card-p" style="font-size:17.5px;">FOR · SSA (sem rollout atual)</div>
        </div>
      </div>
    </div>

    <!-- Visual Maps + CNPJ em 2 tempos -->
    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:space-between;">
      <div class="card-h3" style="font-size:25px;">Maps &amp; CNPJ em 2 Tempos (Custo Zero Desperdício)</div>
      <svg viewBox="0 0 740 245" width="100%" height="245" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <marker id="m2t" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto">
            <path d="M0,1 L9,5 L0,9 Z" fill="#FF0938"/>
          </marker>
        </defs>
        <rect x="0" y="18" width="320" height="205" rx="14" fill="#140307" stroke="#8F162D" stroke-width="1.5"/>
        <text x="24" y="58" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="800" fill="#FF4D6D">TEMPO 1 · BATCH NA BASE</text>
        <text x="24" y="100" font-family="Plus Jakarta Sans, sans-serif" font-size="24" font-weight="700" fill="#FFFFFF">Sinais Históricos</text>
        <text x="24" y="138" font-family="Nunito Sans, sans-serif" font-size="18.5" fill="#D9D0D3">Alimentam o ML sem consultar</text>
        <text x="24" y="166" font-family="Nunito Sans, sans-serif" font-size="18.5" fill="#D9D0D3">400 mil lojas por dia em APIs.</text>

        <line x1="324" y1="120" x2="394" y2="120" stroke="#FF0938" stroke-width="3.2" marker-end="url(#m2t)"/>

        <rect x="402" y="18" width="336" height="205" rx="14" fill="#140307" stroke="#FF0938" stroke-width="1.8"/>
        <text x="426" y="58" font-family="Plus Jakarta Sans, sans-serif" font-size="16" font-weight="800" fill="#FF0938">TEMPO 2 · JUST-IN-TIME</text>
        <text x="426" y="100" font-family="Plus Jakarta Sans, sans-serif" font-size="24" font-weight="700" fill="#FFFFFF">Pré-WhatsApp ao Vivo</text>
        <text x="426" y="138" font-family="Nunito Sans, sans-serif" font-size="18.5" fill="#D9D0D3">Revalida fachada/CNPJ e re-pontua</text>
        <text x="426" y="166" font-family="Nunito Sans, sans-serif" font-size="18.5" fill="#D9D0D3">antes de gastar envio comercial.</text>
      </svg>
    </div>
  </div>
  {_footer(4, synthetic=True)}
</section>
"""
    )

    # SLIDE 5 — MACHINE LEARNING COM 2 GRÁFICOS SVG REAIS
    slides.append(
        f"""
<section class="slide-page">
  <div class="red-banner">Machine Learning calibrado e explicável</div>
  <p class="lead-copy">
    Treinado no Google Colab em scikit-learn sobre os 553 adeptos (<strong style="color:#fff;">ROC-AUC 0.91</strong> em 5-Fold CV) com explicabilidade por loja.
  </p>

  <div class="grid-2" style="margin-bottom:26px;flex:1;">
    <!-- Gráfico 1: Importância de Features -->
    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:space-between;">
      <div class="card-h3" style="font-size:25px;">O que mais pesa na nota (Permutation Importance)</div>
      <svg viewBox="0 0 740 320" width="100%" height="320" xmlns="http://www.w3.org/2000/svg">
        <text x="0" y="42" font-family="Nunito Sans, sans-serif" font-size="19" fill="#FFFFFF">Fotos de salão no Maps</text>
        <rect x="275" y="22" width="445" height="26" rx="6" fill="#FF0938"/>
        <text x="710" y="41" text-anchor="end" font-family="Plus Jakarta Sans, sans-serif" font-size="15" font-weight="800" fill="#FFFFFF">0.097</text>

        <text x="0" y="102" font-family="Nunito Sans, sans-serif" font-size="19" fill="#FFFFFF">Cancelamento no pico (%)</text>
        <rect x="275" y="82" width="265" height="26" rx="6" fill="#C81432"/>
        <text x="556" y="101" font-family="Plus Jakarta Sans, sans-serif" font-size="15" font-weight="700" fill="#FFD1D9">0.052</text>

        <text x="0" y="162" font-family="Nunito Sans, sans-serif" font-size="19" fill="#FFFFFF">Capacidade de lugares</text>
        <rect x="275" y="142" width="205" height="26" rx="6" fill="#A6122B"/>
        <text x="496" y="161" font-family="Plus Jakarta Sans, sans-serif" font-size="15" font-weight="700" fill="#FFD1D9">0.040</text>

        <text x="0" y="222" font-family="Nunito Sans, sans-serif" font-size="19" fill="#FFFFFF">Avaliações no Maps</text>
        <rect x="275" y="202" width="84" height="26" rx="6" fill="#7D1024"/>
        <text x="375" y="221" font-family="Plus Jakarta Sans, sans-serif" font-size="15" font-weight="700" fill="#D9D0D3">0.011</text>

        <text x="0" y="282" font-family="Nunito Sans, sans-serif" font-size="19" fill="#FFFFFF">Sobrecarga no pico (%)</text>
        <rect x="275" y="262" width="80" height="26" rx="6" fill="#591223"/>
        <text x="371" y="281" font-family="Plus Jakarta Sans, sans-serif" font-size="15" font-weight="700" fill="#D9D0D3">0.011</text>
      </svg>
    </div>

    <!-- Gráfico 2: Separação de Score por Grupo -->
    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:space-between;">
      <div class="card-h3" style="font-size:25px;">Separação de Score por Perfil (0–100)</div>
      <svg viewBox="0 0 740 320" width="100%" height="320" xmlns="http://www.w3.org/2000/svg">
        <!-- Eixos -->
        <line x1="80" y1="260" x2="710" y2="260" stroke="#6E1224" stroke-width="2"/>
        <!-- Barra 1: 1a Leva (78.5) -->
        <rect x="135" y="45" width="130" height="215" rx="10" fill="#FF0938"/>
        <text x="200" y="34" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="28" font-weight="800" fill="#FFFFFF">78,5</text>
        <text x="200" y="294" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="19" font-weight="700" fill="#FFFFFF">1ª Leva (142)</text>

        <!-- Barra 2: Pico Alto (6.5) -->
        <rect x="335" y="236" width="130" height="24" rx="6" fill="#9E162F"/>
        <text x="400" y="224" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="28" font-weight="800" fill="#FFB3C1">6,5</text>
        <text x="400" y="294" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="19" font-weight="700" fill="#D9D0D3">Pico &gt;= 82%</text>

        <!-- Barra 3: Dark Kitchen (1.3) -->
        <rect x="535" y="251" width="130" height="9" rx="4" fill="#591223"/>
        <text x="600" y="238" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="28" font-weight="800" fill="#9E9095">1,3</text>
        <text x="600" y="294" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="19" font-weight="700" fill="#9E9095">Dark Kitchens</text>
      </svg>
    </div>
  </div>

  <div class="wine-strip" style="display:grid;grid-template-columns:repeat(3,1fr);gap:28px;">
    <div style="display:flex;align-items:center;gap:16px;">
      {_brand_icon("shield", 34)}
      <div><strong style="color:#fff;font-size:20px;">Anti-Leakage:</strong> <span class="card-p" style="font-size:18.5px;">zero dados pós-adesão</span></div>
    </div>
    <div style="display:flex;align-items:center;gap:16px;">
      {_brand_icon("target", 34)}
      <div><strong style="color:#fff;font-size:20px;">Sem Viés PU:</strong> <span class="card-p" style="font-size:18.5px;">descobre salões ocultos</span></div>
    </div>
    <div style="display:flex;align-items:center;gap:16px;">
      {_brand_icon("chart", 34)}
      <div><strong style="color:#fff;font-size:20px;">Monotônico:</strong> <span class="card-p" style="font-size:18.5px;">+ What-If ao vivo por praça</span></div>
    </div>
  </div>
  {_footer(5, synthetic=True)}
</section>
"""
    )

    # SLIDE 6 — PRODUTO REAL FUNCIONANDO (3 SCREENSHOTS AO VIVO)
    slides.append(
        f"""
<section class="slide-page">
  <div class="red-banner">Solução completa funcionando ao vivo</div>
  <p class="lead-copy">
    Capturas reais da plataforma publicada em produção conectando expansão B2B, Bagzinho multimodal e Portal do Parceiro.
  </p>

  <div class="grid-3" style="flex:1;align-items:stretch;">
    <div class="browser-frame">
      <div class="browser-top">
        <div class="dots"><span class="dot r"></span><span class="dot"></span><span class="dot"></span></div>
        <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:13px;font-weight:700;color:#FF8095;">/interno</span>
      </div>
      <div style="flex:1;overflow:hidden;background:#fff;">
        <img src="{screen_interno}" alt="Console Expansão iFood" style="width:100%;height:100%;object-fit:cover;object-position:top left;display:block;" />
      </div>
      <div style="padding:18px 22px;background:#160409;border-top:1px solid rgba(195,24,54,0.4);">
        <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:21px;font-weight:700;color:#FFFFFF;">1. Console Expansão</div>
        <div class="card-p" style="font-size:17px;">Carteira ML, Kanban e WhatsApp Inbox</div>
      </div>
    </div>

    <div class="browser-frame" style="border-color:#FF0938;">
      <div class="browser-top">
        <div class="dots"><span class="dot r"></span><span class="dot"></span><span class="dot"></span></div>
        <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:13px;font-weight:700;color:#FF8095;">/diagnostico</span>
      </div>
      <div style="flex:1;overflow:hidden;background:#fff;">
        <img src="{screen_diag}" alt="Bagzinho Pré-Conta Multimodal" style="width:100%;height:100%;object-fit:cover;object-position:top left;display:block;" />
      </div>
      <div style="padding:18px 22px;background:#160409;border-top:1px solid rgba(195,24,54,0.4);">
        <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:21px;font-weight:700;color:#FFFFFF;">2. Bagzinho Pré-Conta</div>
        <div class="card-p" style="font-size:17px;">Conversa por voz, foto e texto antes da conta</div>
      </div>
    </div>

    <div class="browser-frame">
      <div class="browser-top">
        <div class="dots"><span class="dot r"></span><span class="dot"></span><span class="dot"></span></div>
        <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:13px;font-weight:700;color:#FF8095;">/parceiro</span>
      </div>
      <div style="flex:1;overflow:hidden;background:#fff;">
        <img src="{screen_parceiro}" alt="Portal do Parceiro" style="width:100%;height:100%;object-fit:cover;object-position:top left;display:block;" />
      </div>
      <div style="padding:18px 22px;background:#160409;border-top:1px solid rgba(195,24,54,0.4);">
        <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:21px;font-weight:700;color:#FFFFFF;">3. Portal do Parceiro</div>
        <div class="card-p" style="font-size:17px;">Simulador anti-pico, Playbook 4 fases e QR</div>
      </div>
    </div>
  </div>
  {_footer(6, synthetic=False)}
</section>
"""
    )

    # SLIDE 7 — ARQUITETURA GCP
    slides.append(
        f"""
<section class="slide-page" style="padding-top:78px;padding-bottom:96px;">
  <div class="red-banner" style="margin-bottom:16px;">Arquitetura em nuvem ponta a ponta</div>
  <p class="lead-copy" style="margin-bottom:20px;font-size:23px;">
    Firebase Hosting na borda conectado via HTTPS ao Cloud Run em São Paulo, Cloud SQL privado e Vertex AI.
  </p>
  <div style="flex:1;display:flex;align-items:center;justify-content:center;">
    {_architecture_svg_block()}
  </div>
  {_footer(7, synthetic=False)}
</section>
"""
    )

    # SLIDE 8 — AGENTE BAGZINHO
    slides.append(
        f"""
<section class="slide-page" style="padding-top:78px;padding-bottom:96px;">
  <div class="red-banner" style="margin-bottom:16px;">Por dentro do agente Bagzinho</div>
  <p class="lead-copy" style="margin-bottom:20px;font-size:23px;">
    Atendimento multimodal guiado por RAG híbrido e blindagem em 3 camadas, com 100% dos números no motor determinístico.
  </p>
  <div style="flex:1;display:flex;align-items:center;justify-content:center;">
    {_bagzinho_svg_block(bagzinho_uri)}
  </div>
  {_footer(8, synthetic=False)}
</section>
"""
    )

    # SLIDE 9 — PROCESSO: PROMPTS (Antes vs Depois visual)
    slides.append(
        f"""
<section class="slide-page">
  <div class="red-banner">Processo: como evoluímos os prompts</div>
  <p class="lead-copy">
    Saímos de perguntas rígidas para um consultor multimodal transparente nos dados históricos e blindado contra desvios.
  </p>

  <div style="display:grid;grid-template-columns:0.85fr 90px 1.25fr;gap:20px;align-items:stretch;flex:1;">
    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:center;gap:22px;opacity:0.88;">
      <div style="display:flex;align-items:center;gap:16px;">
        <div class="icon-box">{_brand_icon("ban", 34)}</div>
        <div class="card-h3" style="color:#B89FA7;">Versão Inicial (Rígida)</div>
      </div>
      <div class="card-p">• Perguntas numeradas ("1/5 — ...").</div>
      <div class="card-p">• Pressupunha pico sem explicar a fonte.</div>
      <div class="card-p">• Formulário concorria com o chat.</div>
      <div class="card-p">• Fim do diagnóstico pedia outra tela.</div>
    </div>

    <div style="display:flex;align-items:center;justify-content:center;">
      <svg width="72" height="72" viewBox="0 0 72 72" xmlns="http://www.w3.org/2000/svg">
        <defs><marker id="pArr" markerWidth="11" markerHeight="11" refX="8" refY="5" orient="auto"><path d="M0,1 L9,5 L0,9 Z" fill="#FF0938"/></marker></defs>
        <line x1="6" y1="36" x2="58" y2="36" stroke="#FF0938" stroke-width="5" marker-end="url(#pArr)"/>
      </svg>
    </div>

    <div class="wine-card" style="border-color:#FF0938;display:flex;flex-direction:column;justify-content:center;gap:20px;">
      <div style="display:flex;align-items:center;gap:16px;">
        <div class="icon-box">{_brand_icon("vertex", 34)}</div>
        <div class="card-h3">Versão Final (6 Pilares + Multimodal)</div>
      </div>
      <div class="card-p"><strong style="color:#fff;">• Abertura consultiva:</strong> explica o programa e tira dúvidas via RAG.</div>
      <div class="card-p"><strong style="color:#fff;">• Origem explícita:</strong> cita histórico no iFood Delivery (ticket e pico).</div>
      <div class="card-p"><strong style="color:#fff;">• Voz, foto e texto:</strong> extrai tudo em 1 JSON + XML + 3 Few-Shot.</div>
      <div class="card-p"><strong style="color:#fff;">• CTA imediato:</strong> botão leva direto à conta com o plano pronto.</div>
    </div>
  </div>
  {_footer(9, synthetic=False)}
</section>
"""
    )

    # SLIDE 10 — PROCESSO: APIS E FERRAMENTAS (Grade 3x2 com logos grandes)
    slides.append(
        f"""
<section class="slide-page">
  <div class="red-banner">Processo: APIs, stack e porquês</div>
  <p class="lead-copy">
    Stack escolhida para baixa latência em São Paulo, escalabilidade serverless e isolamento estrito entre IA e cálculo.
  </p>

  <div class="grid-3" style="flex:1;align-items:stretch;">
    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:center;gap:14px;">
      <div class="icon-box">{_brand_icon("firebase", 36)}</div>
      <div class="card-h3" style="font-size:25px;">Firebase Hosting</div>
      <div class="card-p" style="font-size:19.5px;">CDN global instantânea para o frontend e PDFs.</div>
    </div>

    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:center;gap:14px;">
      <div class="icon-box">{_brand_icon("cloud_run", 36)}</div>
      <div class="card-h3" style="font-size:25px;">Cloud Run · FastAPI</div>
      <div class="card-p" style="font-size:19.5px;">API em São Paulo sem cold start (min 1).</div>
    </div>

    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:center;gap:14px;">
      <div class="icon-box">{_brand_icon("cloud_sql", 36)}</div>
      <div class="card-h3" style="font-size:25px;">Cloud SQL Postgres 16</div>
      <div class="card-p" style="font-size:19.5px;">ACID e JSONB via Unix Socket privado.</div>
    </div>

    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:center;gap:14px;">
      <div class="icon-box">{_brand_icon("vertex", 36)}</div>
      <div class="card-h3" style="font-size:25px;">Vertex AI (Gemini &amp; 768d)</div>
      <div class="card-p" style="font-size:19.5px;">Multimodal + RAG autenticados por IAM.</div>
    </div>

    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:center;gap:14px;">
      <div class="icon-box">{_brand_icon("colab", 36)}</div>
      <div class="card-h3" style="font-size:25px;">Colab + scikit-learn</div>
      <div class="card-p" style="font-size:19.5px;">Modelo tabular auditável e monotônico.</div>
    </div>

    <div class="wine-card" style="display:flex;flex-direction:column;justify-content:center;gap:14px;">
      <div class="icon-box">{_brand_icon("whatsapp", 36)}</div>
      <div class="card-h3" style="font-size:25px;">WhatsApp, Maps &amp; CNPJ</div>
      <div class="card-p" style="font-size:19.5px;">Adaptadores prontos para chave real B2B.</div>
    </div>
  </div>
  {_footer(10, synthetic=False)}
</section>
"""
    )

    # SLIDE 11 — PROCESSO: RISCOS E MITIGAÇÕES (estilo Pág. 7 super limpo)
    slides.append(
        f"""
<section class="slide-page">
  <div class="red-banner">Processo: riscos mapeados e mitigados</div>
  <p class="lead-copy">
    Todas as falhas críticas de negócio, segurança e custo em escala foram neutralizadas direto na arquitetura.
  </p>

  <div class="grid-2" style="gap:64px;flex:1;align-content:center;">
    <div>
      <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:18px;font-weight:700;color:#FF1E48;letter-spacing:0.12em;text-transform:uppercase;margin-bottom:26px;">NEGÓCIO &amp; ESCALA</div>
      <div class="rule-row">
        <div class="icon-box">{_brand_icon("clock", 32)}</div>
        <div>
          <div class="rule-title">Canibalização do pico noturno</div>
          <div class="rule-desc">Trava automática 19h–21h30 quando sobrecarga &gt;= 82% ou cancelamento &gt;= 5,5%.</div>
        </div>
      </div>
      <div class="rule-row">
        <div class="icon-box">{_brand_icon("ban", 32)}</div>
        <div>
          <div class="rule-title">Falsos positivos em dark kitchens</div>
          <div class="rule-desc">Remoção do viés PU + filtro determinístico e bloqueio no 1º turno do chat.</div>
        </div>
      </div>
      <div class="rule-row">
        <div class="icon-box">{_brand_icon("map", 32)}</div>
        <div>
          <div class="rule-title">Custo de APIs de mapas em massa</div>
          <div class="rule-desc">Checagem em 2 tempos consulta sinal ao vivo somente antes do disparo pago.</div>
        </div>
      </div>
    </div>

    <div>
      <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:18px;font-weight:700;color:#FF1E48;letter-spacing:0.12em;text-transform:uppercase;margin-bottom:26px;">IA, SEGURANÇA &amp; UPTIME</div>
      <div class="rule-row">
        <div class="icon-box">{_brand_icon("chart", 32)}</div>
        <div>
          <div class="rule-title">Alucinação matemática da LLM</div>
          <div class="rule-desc">Regra Zero Chute: receita, visitas e SLA vêm 100% do motor determinístico.</div>
        </div>
      </div>
      <div class="rule-row">
        <div class="icon-box">{_brand_icon("lock", 32)}</div>
        <div>
          <div class="rule-title">Prompt injection &amp; LGPD</div>
          <div class="rule-desc">Defesa em 3 camadas, isolamento por loja e transferência para humano.</div>
        </div>
      </div>
      <div class="rule-row">
        <div class="icon-box">{_brand_icon("check", 32)}</div>
        <div>
          <div class="rule-title">Oscilação da IA externa</div>
          <div class="rule-desc">Fallback automático em NLU determinística + TF-IDF garante 100% de uptime.</div>
        </div>
      </div>
    </div>
  </div>
  {_footer(11, synthetic=False)}
</section>
"""
    )

    # SLIDE 12 — FECHAMENTO COM SCREENSHOT REAL + LINK
    slides.append(
        f"""
<section class="slide-page" style="justify-content:center;">
  <div style="display:grid;grid-template-columns:1.1fr 0.9fr;gap:56px;align-items:center;">
    <div>
      <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:84px;font-weight:800;line-height:1.05;color:#FFFFFF;margin-bottom:14px;">
        Pronto para dobrar
      </div>
      <div style="display:inline-block;background:#FF0938;padding:10px 30px 16px 30px;border-radius:6px;margin-bottom:32px;">
        <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:82px;font-weight:800;line-height:1.0;color:#FFFFFF;">o Comer Fora!</span>
      </div>
      <p style="font-size:25px;line-height:1.42;color:#EBE5E7;max-width:780px;margin-bottom:34px;">
        Salões reais ativados em janelas ociosas, delivery protegido no pico e retorno recorrente com QR Code e Giftback.
      </p>
      <div style="display:inline-flex;align-items:center;gap:14px;background:#160409;border:2px solid #FF0938;border-radius:14px;padding:16px 26px;">
        {_brand_icon("firebase", 28)}
        <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:25px;font-weight:800;color:#FFFFFF;">https://ifood-comer-fora-2027.web.app</span>
      </div>
    </div>

    <div class="browser-frame" style="height:560px;border-color:#FF0938;">
      <div class="browser-top">
        <div class="dots"><span class="dot r"></span><span class="dot"></span><span class="dot"></span></div>
        <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:13px;font-weight:700;color:#FF8095;">ifood-comer-fora-2027.web.app/diagnostico</span>
      </div>
      <div style="flex:1;overflow:hidden;background:#fff;">
        <img src="{screen_diag}" alt="Demonstração ao Vivo Bagzinho" style="width:100%;height:100%;object-fit:cover;object-position:top left;display:block;" />
      </div>
    </div>
  </div>
  {_footer(12, synthetic=False)}
</section>
"""
    )

    return _wrap_html("iFood genAI · Case AI Builder — Ponte Delivery → Salão", "\n".join(slides))


def build_architecture_diagram_html() -> str:
    page = f"""
<section class="slide-page" style="padding-top:78px;padding-bottom:96px;">
  <div class="red-banner" style="margin-bottom:16px;">Arquitetura em nuvem · Ponte Delivery → Salão</div>
  <p class="lead-copy" style="margin-bottom:20px;font-size:23px;">
    Firebase Hosting na borda conectado ao Cloud Run em São Paulo, Cloud SQL PostgreSQL 16 via socket privado e Vertex AI.
  </p>
  <div style="flex:1;display:flex;align-items:center;justify-content:center;">
    {_architecture_svg_block()}
  </div>
  {_footer(1, synthetic=False)}
</section>
"""
    return _wrap_html("Arquitetura em Nuvem — Ponte Delivery → Salão (iFood Comer Fora)", page)


def build_bagzinho_diagram_html(bagzinho_uri: str) -> str:
    page = f"""
<section class="slide-page" style="padding-top:78px;padding-bottom:96px;">
  <div class="red-banner" style="margin-bottom:16px;">Funcionamento do agente Bagzinho</div>
  <p class="lead-copy" style="margin-bottom:20px;font-size:23px;">
    Atendimento multimodal com defesa em 3 camadas, RAG híbrido (70% vetorial / 30% TF-IDF) e motor determinístico Zero Chute.
  </p>
  <div style="flex:1;display:flex;align-items:center;justify-content:center;">
    {_bagzinho_svg_block(bagzinho_uri)}
  </div>
  {_footer(1, synthetic=False)}
</section>
"""
    return _wrap_html("Funcionamento do Agente Bagzinho — iFood Comer Fora", page)


def _render_pdf(browser_bin: Path, html_path: Path, pdf_path: Path) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp_profile:
        cmd = [
            str(browser_bin),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            "--virtual-time-budget=6000",
            f"--user-data-dir={tmp_profile}",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        subprocess.run(cmd, check=True, timeout=60)


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_DOCS_DIR.mkdir(parents=True, exist_ok=True)

    browser_bin = _find_browser()
    bagzinho_uri = _data_uri(BAGZINHO_PATH, "image/jpeg")
    screen_interno = _data_uri(ASSETS_DIR / "screen_interno.png", "image/png")
    screen_diag = _data_uri(ASSETS_DIR / "screen_diagnostico.png", "image/png")
    screen_parceiro = _data_uri(ASSETS_DIR / "screen_parceiro.png", "image/png")

    deck_html = build_deck_html(bagzinho_uri, screen_interno, screen_diag, screen_parceiro)
    arch_html = build_architecture_diagram_html()
    bag_html = build_bagzinho_diagram_html(bagzinho_uri)

    deck_html_docs = DOCS_DIR / "APRESENTACAO_CASE_IFOOD_GENAI_2027.html"
    deck_html_pub = PUBLIC_DOCS_DIR / "pitch-ifood-genai.html"
    arch_html_docs = DOCS_DIR / "DIAGRAMA_ARQUITETURA_GCP.html"
    arch_html_pub = PUBLIC_DOCS_DIR / "arquitetura-gcp.html"
    bag_html_docs = DOCS_DIR / "DIAGRAMA_AGENTE_BAGZINHO.html"
    bag_html_pub = PUBLIC_DOCS_DIR / "agente-bagzinho.html"

    for p, content in [
        (deck_html_docs, deck_html),
        (deck_html_pub, deck_html),
        (arch_html_docs, arch_html),
        (arch_html_pub, arch_html),
        (bag_html_docs, bag_html),
        (bag_html_pub, bag_html),
    ]:
        p.write_text(content, encoding="utf-8")

    outputs = [
        (deck_html_docs, DOCS_DIR / "APRESENTACAO_CASE_IFOOD_GENAI_2027.pdf", PUBLIC_DOCS_DIR / "APRESENTACAO_CASE_IFOOD_GENAI_2027.pdf"),
        (arch_html_docs, DOCS_DIR / "DIAGRAMA_ARQUITETURA_GCP.pdf", PUBLIC_DOCS_DIR / "DIAGRAMA_ARQUITETURA_GCP.pdf"),
        (bag_html_docs, DOCS_DIR / "DIAGRAMA_AGENTE_BAGZINHO.pdf", PUBLIC_DOCS_DIR / "DIAGRAMA_AGENTE_BAGZINHO.pdf"),
    ]
    for html_src, pdf_docs, pdf_pub in outputs:
        _render_pdf(browser_bin, html_src, pdf_docs)
        shutil.copy2(pdf_docs, pdf_pub)
        print(f"PDF gerado: {pdf_docs} ({pdf_docs.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
