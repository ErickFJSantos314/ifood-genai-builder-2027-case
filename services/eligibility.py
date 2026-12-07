"""Motor determinístico de elegibilidade, capacidade e proteção anti-canibalização."""

from __future__ import annotations

from typing import Any


def _to_float(val: Any, default: float = 0.0) -> float:
    return float(val) if val is not None else default


def evaluate_eligibility(restaurante: dict[str, Any]) -> dict[str, Any]:
    """Classifica prontidão operacional para o Comer Fora e gera alertas objetivos."""
    is_dk = bool(restaurante.get("is_dark_kitchen", False))
    possui_espaco = bool(restaurante.get("possui_espaco_fisico", False))
    rollout = str(restaurante.get("status_rollout", "nao_disponivel"))
    tipo_op = str(restaurante.get("tipo_operacao", "so_delivery_com_espaco"))
    sinais_maps = str(restaurante.get("sinais_maps_status", "nao_encontrado"))
    cnpj_bate = bool(restaurante.get("cnpj_sede_bate_endereco", False))
    capacidade = int(restaurante.get("capacidade_lugares", 0) or 0)
    sobrecarga = _to_float(restaurante.get("sobrecarga_pico_pct"), 0.0)
    canc_pico = _to_float(restaurante.get("taxa_cancelamento_pico"), 0.0)
    ociosidade = _to_float(restaurante.get("ociosidade_janela_vales_pct"), 0.0)
    status_adesao = str(restaurante.get("status_adesao", "nao_adepto"))
    divulga_salao = bool(restaurante.get("divulga_no_salao", False))
    cidade = str(restaurante.get("cidade", "Praça"))

    if sobrecarga >= 82.0 or canc_pico >= 5.5:
        risco_canibalizacao = "alto"
    elif sobrecarga >= 70.0 or canc_pico >= 3.5:
        risco_canibalizacao = "moderado"
    else:
        risco_canibalizacao = "baixo"

    alertas: list[dict[str, str]] = []
    janelas: list[dict[str, str]] = []
    canais: list[str] = []

    if is_dk or not possui_espaco:
        status_eleg = "nao_elegivel_dark_kitchen"
        estagio_sugerido = "diagnostico"
        canais = ["retencao_delivery_apenas"]
        alertas.append(
            {
                "tipo": "dark_kitchen",
                "severidade": "bloqueio",
                "mensagem": (
                    "Operação identificada como dark kitchen / sem espaço físico para atendimento local. "
                    "Abertura de salão ou fila presencial bloqueada para evitar atrito e falha de experiência."
                ),
            }
        )
    elif rollout in ("planejada", "nao_disponivel"):
        status_eleg = "aguardando_praca"
        estagio_sugerido = "diagnostico"
        canais = ["lista_espera_praca"]
        alertas.append(
            {
                "tipo": "praca_inativa",
                "severidade": "media",
                "mensagem": (
                    f"A praça {cidade} está no estágio '{rollout}' do rollout do iFood Comer Fora. "
                    "Manter em fila de pré-cadastro até abertura regional."
                ),
            }
        )
    elif tipo_op == "balcao_retirada" or (not cnpj_bate) or sinais_maps in ("duvidoso", "nao_encontrado"):
        status_eleg = "somente_fidelizacao_retirada"
        estagio_sugerido = "preparacao_salao"
        canais = ["giftback_retirada", "validacao_cadastral"]
        janelas = [
            {
                "janela": "Ter–Sex 14h00–17h30",
                "foco": "Retirada no balcão + cupom de retorno para clientes do bairro",
                "risco_pico": "baixo",
            }
        ]
        alertas.append(
            {
                "tipo": "validacao_ponto",
                "severidade": "media",
                "mensagem": (
                    "Sinais de endereço/Maps pendentes ou perfil focado em balcão. "
                    "Confirmar estrutura de mesas e fachada antes de habilitar reservas."
                ),
            }
        )
    elif risco_canibalizacao == "alto":
        status_eleg = "pronto_gradual_vales"
        estagio_sugerido = "piloto_janelas_ociosas"
        canais = ["fila_janelas_ociosas", "giftback_vale"]
        janelas = [
            {
                "janela": "Seg–Qui 14h30–17h45",
                "foco": f"Ocupar {ociosidade:.0f}% de ociosidade em vale sem competir com o pico do delivery",
                "risco_pico": "baixo",
            },
            {
                "janela": "Sáb 15h00–17h30",
                "foco": "Check-in presencial limitado por capacidade da cozinha",
                "risco_pico": "baixo",
            },
        ]
        alertas.append(
            {
                "tipo": "anti_canibalizacao",
                "severidade": "alta",
                "mensagem": (
                    f"Sobrecarga de pico em {sobrecarga:.1f}% e cancelamento de {canc_pico:.1f}%. "
                    "Obrigatório ativar salão apenas em janelas ociosas e travar check-in entre 19h e 21h30."
                ),
            }
        )
    else:
        status_eleg = "pronto_salao_completo"
        estagio_sugerido = "operacao_ativa" if status_adesao == "adepto" else "preparacao_salao"
        canais = ["descoberta_app", "reserva_e_fila", "giftback_crm", "divulgacao_salao_qr"]
        janelas = [
            {
                "janela": "Ter–Qui 12h00–14h30",
                "foco": "Almoço com fila inteligente e conversão de recorrentes do delivery",
                "risco_pico": "baixo",
            },
            {
                "janela": "Ter–Qui 15h00–18h00",
                "foco": f"Ativar janelas de vale ({ociosidade:.0f}% ociosas) com benefício Giftback",
                "risco_pico": "baixo",
            },
            {
                "janela": "Sex–Dom 18h30–22h00",
                "foco": f"Reserva antecipada limitada a {max(10, int(capacidade * 0.45))} lugares",
                "risco_pico": "moderado" if risco_canibalizacao == "moderado" else "baixo",
            },
        ]

    if status_adesao == "adepto" and not divulga_salao and possui_espaco and not is_dk:
        alertas.append(
            {
                "tipo": "divulgacao_salao",
                "severidade": "media",
                "mensagem": (
                    "Parceiro já é adepto ao Comer Fora, mas não divulga no salão. "
                    "Alto potencial de retorno rápido com QR Code de mesa e Giftback."
                ),
            }
        )

    pode_prospectar_comer_fora = status_eleg in (
        "pronto_salao_completo",
        "pronto_gradual_vales",
        "somente_fidelizacao_retirada",
    )

    return {
        "status_elegibilidade": status_eleg,
        "estagio_sugerido": estagio_sugerido,
        "risco_canibalizacao": risco_canibalizacao,
        "pode_prospectar_comer_fora": pode_prospectar_comer_fora,
        "canais_recomendados": canais,
        "janelas_recomendadas": janelas,
        "alertas_operacionais": alertas,
    }


def simulate_operation_impact(
    restaurante: dict[str, Any],
    capacidade_alocada_pct: int = 35,
    proteger_pico_delivery: bool = True,
    meta_conversao_recorrentes_pct: float = 12.0,
) -> dict[str, Any]:
    """Calcula projeção determinística de ocupação, receita incremental e impacto no SLA."""
    is_dk = bool(restaurante.get("is_dark_kitchen", False))
    possui_espaco = bool(restaurante.get("possui_espaco_fisico", False))
    capacidade = int(restaurante.get("capacidade_lugares", 0) or 0)
    ticket = _to_float(restaurante.get("ticket_medio_delivery"), 60.0)
    pedidos_mes = int(restaurante.get("pedidos_delivery_mes", 0) or 0)
    recorrencia_pct = _to_float(restaurante.get("taxa_recorrencia_clientes"), 30.0)
    ociosidade = _to_float(restaurante.get("ociosidade_janela_vales_pct"), 35.0)
    sobrecarga = _to_float(restaurante.get("sobrecarga_pico_pct"), 60.0)
    canc_pico = _to_float(restaurante.get("taxa_cancelamento_pico"), 2.0)

    if is_dk or not possui_espaco or capacidade <= 0:
        return {
            "viavel_salao": False,
            "lugares_alocados": 0,
            "atendimentos_presenciais_mes": 0,
            "recorrentes_convertidos_mes": 0,
            "receita_incremental_mensal_brl": 0.0,
            "impacto_preparo_delivery_min": 0.0,
            "sla_delivery_projetado_pct": round(max(85.0, 98.5 - canc_pico), 2),
            "alerta_canibalizacao_critico": False,
            "veredito_viabilidade": "Inviável para salão — operação sem espaço físico (dark kitchen).",
        }

    cap_pct = max(10, min(80, int(capacidade_alocada_pct)))
    lugares_alocados = max(4, round(capacidade * (cap_pct / 100.0)))

    # Taxa de giro conservadora por janela ociosa protegida vs operação aberta
    fator_janela = (ociosidade / 100.0) * (0.95 if proteger_pico_delivery else 1.25)
    atendimentos_por_lugar_mes = 8.0 + 14.0 * fator_janela
    atendimentos_salao_mes = int(round(lugares_alocados * atendimentos_por_lugar_mes))

    base_recorrentes = pedidos_mes * (recorrencia_pct / 100.0)
    recorrentes_convertidos = int(
        round(min(atendimentos_salao_mes, base_recorrentes * (meta_conversao_recorrentes_pct / 100.0)))
    )

    # Ticket presencial tende a ser ~12% maior que delivery (bebidas/sobremesa)
    ticket_salao = round(ticket * 1.12, 2)
    receita_incremental = round(atendimentos_salao_mes * ticket_salao, 2)

    # Impacto determinístico no tempo de preparo e SLA do delivery
    pressao_adicional = max(0.0, (sobrecarga - 65.0) * 0.14) + (cap_pct / 100.0) * 4.0
    if proteger_pico_delivery:
        impacto_preparo_min = round(min(2.5, pressao_adicional * 0.25), 1)
        sla_projetado = round(max(94.5, 98.8 - canc_pico * 0.35 - impacto_preparo_min * 0.4), 2)
        alerta_critico = False
    else:
        impacto_preparo_min = round(pressao_adicional * 1.35 + (4.5 if sobrecarga >= 82 else 0.0), 1)
        sla_projetado = round(max(78.0, 97.5 - canc_pico * 0.9 - impacto_preparo_min * 0.95), 2)
        alerta_critico = sla_projetado < 92.0 or sobrecarga >= 82.0

    if alerta_critico:
        veredito = (
            "RISCO DE CANIBALIZAÇÃO: abrir salão sem travar o pico derruba o SLA do delivery "
            f"para {sla_projetado:.1f}%. Ative proteção de horário de pico."
        )
    elif sobrecarga >= 80.0:
        veredito = (
            "Viável com proteção de pico: janelas ociosas geram receita adicional "
            "preservando o delivery."
        )
    else:
        veredito = "Alta viabilidade operacional para salão e conversão de recorrentes."

    return {
        "viavel_salao": True,
        "capacidade_alocada_pct": cap_pct,
        "proteger_pico_delivery": bool(proteger_pico_delivery),
        "lugares_alocados": lugares_alocados,
        "atendimentos_presenciais_mes": atendimentos_salao_mes,
        "recorrentes_convertidos_mes": recorrentes_convertidos,
        "ticket_salao_estimado_brl": ticket_salao,
        "receita_incremental_mensal_brl": receita_incremental,
        "impacto_preparo_delivery_min": impacto_preparo_min,
        "sla_delivery_projetado_pct": sla_projetado,
        "alerta_canibalizacao_critico": alerta_critico,
        "veredito_viabilidade": veredito,
    }
