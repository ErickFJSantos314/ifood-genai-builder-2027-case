"""Gerador determinístico de dados 100% sintéticos para o iFood Comer Fora (Etapa 1)."""

from __future__ import annotations

import argparse
import json
import os
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb


ROOT_DIR = Path(__file__).resolve().parent.parent
SEED = 2027
TOTAL_RESTAURANTES = 2500

PRACAS_CATALOG = [
    # Ativas (5 praças do briefing — ~65% da base)
    ("SP", "São Paulo", "SP", "Sudeste", "ativa", 78.50, 1850000, 0.28,
     ["Pinheiros", "Vila Madalena", "Itaim Bibi", "Moema", "Perdizes", "Tatuapé", "Santana", "Consolação"]),
    ("BH", "Belo Horizonte", "MG", "Sudeste", "ativa", 62.00, 420000, 0.11,
     ["Savassi", "Lourdes", "Funcionários", "Buritis", "Pampulha", "Santa Tereza"]),
    ("BSB", "Brasília", "DF", "Centro-Oeste", "ativa", 58.50, 350000, 0.09,
     ["Asa Sul", "Asa Norte", "Águas Claras", "Sudoeste", "Lago Sul"]),
    ("CWB", "Curitiba", "PR", "Sul", "ativa", 61.00, 380000, 0.09,
     ["Batel", "Água Verde", "Centro", "Cabral", "Bigorrilho", "Juvevê"]),
    ("CPS", "Campinas", "SP", "Sudeste", "ativa", 54.00, 240000, 0.08,
     ["Cambuí", "Taquaral", "Barão Geraldo", "Guanabara", "Nova Campinas"]),
    # Em expansão (3 praças — ~20% da base)
    ("RJ", "Rio de Janeiro", "RJ", "Sudeste", "em_expansao", 41.00, 780000, 0.10,
     ["Botafogo", "Leblon", "Tijuca", "Barra da Tijuca", "Copacabana", "Ipanema"]),
    ("POA", "Porto Alegre", "RS", "Sul", "em_expansao", 36.50, 290000, 0.05,
     ["Moinhos de Vento", "Cidade Baixa", "Bom Fim", "Bela Vista", "Menino Deus"]),
    ("REC", "Recife", "PE", "Nordeste", "em_expansao", 33.00, 240000, 0.05,
     ["Boa Viagem", "Graças", "Espinheiro", "Casa Forte", "Recife Antigo"]),
    # Planejadas (2 praças — ~8% da base)
    ("FOR", "Fortaleza", "CE", "Nordeste", "planejada", 12.00, 220000, 0.04,
     ["Meireles", "Aldeota", "Cocó", "Varjota", "Fátima"]),
    ("SSA", "Salvador", "BA", "Nordeste", "planejada", 14.50, 250000, 0.04,
     ["Barra", "Rio Vermelho", "Pituba", "Caminho das Árvores", "Graça"]),
    # Não disponíveis (2 praças — ~7% da base)
    ("GYN", "Goiânia", "GO", "Centro-Oeste", "nao_disponivel", 4.00, 140000, 0.04,
     ["Setor Bueno", "Setor Marista", "Setor Oeste", "Jardim Goiás"]),
    ("FLN", "Florianópolis", "SC", "Sul", "nao_disponivel", 5.50, 130000, 0.03,
     ["Centro", "Trindade", "Lagoa da Conceição", "Itacorubi", "Coqueiros"]),
]

CATEGORIAS = [
    "Brasileira", "Italiana", "Hambúrguer Artesanal", "Japonesa", "Pizzaria",
    "Contemporânea", "Árabe", "Mexicana", "Saudável & Bowls", "Carnes & Parrilla",
    "Padaria & Café", "Frutos do Mar",
]

PREFIXOS_NOME = [
    "Bistrô", "Cantina", "Casa", "Empório", "Estação", "Fogo & Brasa", "Galpão",
    "Jardim", "La", "Mercado", "Osteria", "Pátio", "Quintal", "Rota", "Sabor",
    "Taberna", "Trattoria", "Vila", "Boteco", "Cozinha",
]

NUCLEOS_NOME = [
    "das Flores", "do Porto", "Paulista", "Mineira", "Central", "Norte",
    "Artesanal", "Urbano", "do Chef", "da Esquina", "Real", "Moderna",
    "da Praça", "Alecrim", "Oliva", "Brasa", "Bambuzal", "Horizonte",
    "Laranjeira", "Ipê", "Pinheiro", "Mercato", "Velho Chico", "Serrana",
]

LOGRADOUROS = [
    "Rua das Acácias", "Av. Brasil", "Rua Augusta", "Av. Paulista", "Rua dos Pinheiros",
    "Av. Getúlio Vargas", "Rua Paraíba", "Av. Afonso Pena", "Rua Padre Chagas",
    "Av. Boa Viagem", "Rua Coronel Dulcídio", "Av. Barão de Itapura", "CLS 205 Bloco B",
    "Rua Marquês de São Vicente", "Av. T-63", "Rua Bocaiúva",
]


def gerar_cnpj_sintetico(idx: int) -> str:
    """Gera CNPJ sintético com prefixos fictícios (90–99) e dígitos verificadores válidos."""
    prefix = 90 + (idx % 10)
    base12 = f"{prefix:02d}{(100000 + idx * 7) % 1000000:06d}0001"
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma1 = sum(int(d) * p for d, p in zip(base12, pesos1))
    dv1 = 0 if soma1 % 11 < 2 else 11 - (soma1 % 11)
    base13 = base12 + str(dv1)
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma2 = sum(int(d) * p for d, p in zip(base13, pesos2))
    dv2 = 0 if soma2 % 11 < 2 else 11 - (soma2 % 11)
    full = base13 + str(dv2)
    return f"{full[:2]}.{full[2:5]}.{full[5:8]}/{full[8:12]}-{full[12:]}"


def get_connection() -> psycopg.Connection:
    load_dotenv(ROOT_DIR / ".env")
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode=os.environ.get("DB_SSLMODE", "require"),
        options="-c client_encoding=UTF8",
    )


def clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def gerar_restaurante(
    idx: int,
    praca_id: int,
    praca_info: tuple[Any, ...],
    arquetipo: str,
    rng: np.random.Generator,
    py_rng: random.Random,
) -> dict[str, Any]:
    codigo_praca, cidade, uf, _, status_rollout, _, _, _, bairros = praca_info

    bairro = py_rng.choice(bairros)
    categoria = py_rng.choice(CATEGORIAS)
    if arquetipo == "dark_kitchen":
        nome = f"{py_rng.choice(['Cozinha', 'Lab', 'Express', 'Hub', 'Kitchen'])} {py_rng.choice(NUCLEOS_NOME)} #{idx % 97 + 1}"
    else:
        nome = f"{py_rng.choice(PREFIXOS_NOME)} {py_rng.choice(NUCLEOS_NOME)} ({bairro})"

    endereco = f"{py_rng.choice(LOGRADOUROS)}, {py_rng.randint(45, 2450)} - {bairro}, {cidade}/{uf}"
    codigo_parceiro = f"IFD-{codigo_praca}-{idx:05d}"
    cnpj = gerar_cnpj_sintetico(idx)

    # Defaults base
    status_adesao = "nao_adepto"
    data_adesao = None
    divulga_no_salao = False
    usa_reserva_fila = False
    usa_giftback_crm = False

    if arquetipo == "adepto":
        status_adesao = "adepto"
        dias_atras = int(rng.integers(25, 420))
        data_adesao = date(2026, 12, 1) - timedelta(days=dias_atras)
        divulga_no_salao = bool(rng.random() < 0.34)
        usa_reserva_fila = bool(rng.random() < 0.54)
        usa_giftback_crm = bool(rng.random() < 0.44)

        ruido_adepto = rng.random() < 0.03
        if not ruido_adepto:
            tipo_operacao = "salao_e_delivery" if rng.random() < 0.87 else "so_delivery_com_espaco"
            is_dark_kitchen = False
            possui_espaco_fisico = True
            capacidade_lugares = int(clamp(rng.normal(68, 28), 22, 190))
            tem_area_espera = bool(capacidade_lugares >= 40 and rng.random() < 0.78)
            tipo_ponto = py_rng.choices(["rua_comercial", "shopping", "galeria"], weights=[0.62, 0.23, 0.15])[0]
            sinais_maps = "confirmado_salao"
            maps_nota = round(float(clamp(rng.normal(4.55, 0.22), 3.9, 4.95)), 2)
            maps_total = int(clamp(rng.normal(480, 260), 45, 2400))
            maps_fotos = int(clamp(rng.normal(18, 8), 4, 65))
            cnpj_bate = True
            ticket = round(float(clamp(rng.normal(76, 22), 38, 175)), 2)
            pedidos = int(clamp(rng.normal(920, 420), 180, 3200))
            nota_ifood = round(float(clamp(rng.normal(4.65, 0.18), 4.0, 4.98)), 2)
            recorrencia = round(float(clamp(rng.normal(44, 10), 20, 74)), 2)
            preparo = int(clamp(rng.normal(28, 7), 14, 48))
            canc_pico = round(float(clamp(rng.normal(1.8, 0.9), 0.2, 5.0)), 2)
            ociosidade = round(float(clamp(rng.normal(48, 12), 18, 76)), 2)
            sobrecarga = round(float(clamp(rng.normal(58, 14), 24, 83)), 2)
        else:
            # Ruído realista (~3% dos adeptos) para o ML não virar regra determinística perfeita
            tipo_operacao = "balcao_retirada"
            is_dark_kitchen = False
            possui_espaco_fisico = True
            capacidade_lugares = int(rng.integers(8, 20))
            tem_area_espera = False
            tipo_ponto = "galeria"
            sinais_maps = "duvidoso"
            maps_nota = round(float(clamp(rng.normal(4.1, 0.25), 3.5, 4.6)), 2)
            maps_total = int(rng.integers(15, 90))
            maps_fotos = int(rng.integers(0, 3))
            cnpj_bate = bool(rng.random() < 0.7)
            ticket = round(float(clamp(rng.normal(52, 14), 28, 95)), 2)
            pedidos = int(clamp(rng.normal(540, 240), 120, 1400))
            nota_ifood = round(float(clamp(rng.normal(4.35, 0.2), 3.8, 4.8)), 2)
            recorrencia = round(float(clamp(rng.normal(31, 8), 14, 52)), 2)
            preparo = int(clamp(rng.normal(34, 8), 18, 52))
            canc_pico = round(float(clamp(rng.normal(3.9, 1.4), 1.0, 7.5)), 2)
            ociosidade = round(float(clamp(rng.normal(35, 11), 12, 60)), 2)
            sobrecarga = round(float(clamp(rng.normal(76, 10), 50, 92)), 2)

    elif arquetipo == "alto_fit_1a_leva":
        tipo_operacao = "salao_e_delivery" if rng.random() < 0.55 else "so_delivery_com_espaco"
        is_dark_kitchen = False
        possui_espaco_fisico = True
        capacidade_lugares = int(clamp(rng.normal(64, 24), 26, 150))
        tem_area_espera = bool(rng.random() < 0.72)
        tipo_ponto = py_rng.choices(["rua_comercial", "shopping", "galeria"], weights=[0.65, 0.20, 0.15])[0]
        sinais_maps = "confirmado_salao"
        maps_nota = round(float(clamp(rng.normal(4.55, 0.20), 4.0, 4.95)), 2)
        maps_total = int(clamp(rng.normal(420, 220), 60, 1800))
        maps_fotos = int(clamp(rng.normal(15, 7), 4, 48))
        cnpj_bate = True
        ticket = round(float(clamp(rng.normal(74, 20), 40, 165)), 2)
        pedidos = int(clamp(rng.normal(820, 340), 220, 2500))
        nota_ifood = round(float(clamp(rng.normal(4.62, 0.18), 4.15, 4.96)), 2)
        recorrencia = round(float(clamp(rng.normal(46, 9), 28, 72)), 2)
        preparo = int(clamp(rng.normal(27, 6), 15, 42))
        canc_pico = round(float(clamp(rng.normal(1.6, 0.8), 0.2, 3.8)), 2)
        ociosidade = round(float(clamp(rng.normal(54, 10), 34, 78)), 2)
        sobrecarga = round(float(clamp(rng.normal(52, 11), 25, 72)), 2)

    elif arquetipo == "espaco_pico_alto":
        tipo_operacao = "so_delivery_com_espaco" if rng.random() < 0.65 else "salao_e_delivery"
        is_dark_kitchen = False
        possui_espaco_fisico = True
        capacidade_lugares = int(clamp(rng.normal(48, 18), 20, 110))
        tem_area_espera = bool(rng.random() < 0.45)
        tipo_ponto = py_rng.choices(["rua_comercial", "galeria", "shopping"], weights=[0.68, 0.18, 0.14])[0]
        sinais_maps = "confirmado_salao"
        maps_nota = round(float(clamp(rng.normal(4.35, 0.22), 3.8, 4.85)), 2)
        maps_total = int(clamp(rng.normal(290, 160), 35, 1100))
        maps_fotos = int(clamp(rng.normal(10, 5), 2, 30))
        cnpj_bate = True
        ticket = round(float(clamp(rng.normal(66, 18), 35, 130)), 2)
        pedidos = int(clamp(rng.normal(1350, 480), 480, 3400))
        nota_ifood = round(float(clamp(rng.normal(4.42, 0.22), 3.85, 4.85)), 2)
        recorrencia = round(float(clamp(rng.normal(38, 9), 18, 60)), 2)
        preparo = int(clamp(rng.normal(42, 8), 28, 62))
        canc_pico = round(float(clamp(rng.normal(6.8, 2.0), 3.5, 13.5)), 2)
        ociosidade = round(float(clamp(rng.normal(46, 12), 20, 72)), 2)
        sobrecarga = round(float(clamp(rng.normal(89, 5), 82, 99)), 2)

    elif arquetipo == "dark_kitchen":
        tipo_operacao = "dark_kitchen"
        is_dark_kitchen = True
        possui_espaco_fisico = False
        capacidade_lugares = 0
        tem_area_espera = False
        tipo_ponto = "galpao_cozinha" if rng.random() < 0.72 else "residencial_adaptado"
        sinais_maps = "sem_atendimento_local" if rng.random() < 0.86 else "nao_encontrado"
        maps_nota = None if sinais_maps == "nao_encontrado" else round(float(clamp(rng.normal(4.1, 0.35), 3.2, 4.7)), 2)
        maps_total = 0 if sinais_maps == "nao_encontrado" else int(rng.integers(3, 45))
        maps_fotos = 0
        cnpj_bate = bool(rng.random() < 0.68)
        ticket = round(float(clamp(rng.normal(58, 19), 26, 135)), 2)
        # Inclui dark kitchens com volume alto para testar filtro anti-falso-positivo
        pedidos = int(clamp(rng.normal(1480, 720), 250, 4400))
        nota_ifood = round(float(clamp(rng.normal(4.52, 0.22), 3.9, 4.92)), 2)
        recorrencia = round(float(clamp(rng.normal(36, 11), 15, 65)), 2)
        preparo = int(clamp(rng.normal(24, 6), 12, 40))
        canc_pico = round(float(clamp(rng.normal(2.9, 1.4), 0.5, 7.5)), 2)
        ociosidade = round(float(clamp(rng.normal(41, 14), 12, 74)), 2)
        sobrecarga = round(float(clamp(rng.normal(69, 15), 32, 95)), 2)

    elif arquetipo == "fora_de_praca":
        sub_roll = rng.random()
        if sub_roll < 0.60:
            tipo_operacao = "salao_e_delivery" if rng.random() < 0.5 else "so_delivery_com_espaco"
            is_dark_kitchen = False
            possui_espaco_fisico = True
            capacidade_lugares = int(clamp(rng.normal(58, 22), 24, 140))
            tem_area_espera = bool(rng.random() < 0.65)
            tipo_ponto = py_rng.choices(["rua_comercial", "shopping", "galeria"], weights=[0.65, 0.20, 0.15])[0]
            sinais_maps = "confirmado_salao"
            maps_nota = round(float(clamp(rng.normal(4.50, 0.22), 3.9, 4.92)), 2)
            maps_total = int(clamp(rng.normal(360, 190), 40, 1500))
            maps_fotos = int(clamp(rng.normal(14, 6), 3, 45))
            cnpj_bate = True
        elif sub_roll < 0.85:
            tipo_operacao = "dark_kitchen"
            is_dark_kitchen = True
            possui_espaco_fisico = False
            capacidade_lugares = 0
            tem_area_espera = False
            tipo_ponto = "galpao_cozinha"
            sinais_maps = "sem_atendimento_local"
            maps_nota = round(float(clamp(rng.normal(4.0, 0.3), 3.3, 4.6)), 2)
            maps_total = int(rng.integers(2, 30))
            maps_fotos = 0
            cnpj_bate = bool(rng.random() < 0.7)
        else:
            tipo_operacao = "balcao_retirada"
            is_dark_kitchen = False
            possui_espaco_fisico = False
            capacidade_lugares = int(rng.integers(0, 8))
            tem_area_espera = False
            tipo_ponto = "galeria"
            sinais_maps = "duvidoso"
            maps_nota = round(float(clamp(rng.normal(4.2, 0.25), 3.5, 4.7)), 2)
            maps_total = int(rng.integers(15, 110))
            maps_fotos = int(rng.integers(0, 3))
            cnpj_bate = bool(rng.random() < 0.6)

        ticket = round(float(clamp(rng.normal(64, 20), 28, 145)), 2)
        pedidos = int(clamp(rng.normal(740, 360), 140, 2600))
        nota_ifood = round(float(clamp(rng.normal(4.51, 0.21), 3.8, 4.93)), 2)
        recorrencia = round(float(clamp(rng.normal(39, 10), 16, 66)), 2)
        preparo = int(clamp(rng.normal(29, 7), 15, 48))
        canc_pico = round(float(clamp(rng.normal(2.5, 1.2), 0.3, 6.8)), 2)
        ociosidade = round(float(clamp(rng.normal(45, 12), 16, 75)), 2)
        sobrecarga = round(float(clamp(rng.normal(61, 16), 25, 92)), 2)

    else:
        # balcao_ou_inconsistente
        is_balcao = rng.random() < 0.58
        if is_balcao:
            tipo_operacao = "balcao_retirada"
            is_dark_kitchen = False
            possui_espaco_fisico = bool(rng.random() < 0.45)
            capacidade_lugares = int(rng.integers(4, 16)) if possui_espaco_fisico else 0
            tem_area_espera = False
            tipo_ponto = "galeria" if rng.random() < 0.6 else "rua_comercial"
            sinais_maps = "duvidoso"
            maps_nota = round(float(clamp(rng.normal(4.15, 0.25), 3.4, 4.7)), 2)
            maps_total = int(rng.integers(18, 140))
            maps_fotos = int(rng.integers(0, 4))
            cnpj_bate = bool(rng.random() < 0.65)
        else:
            tipo_operacao = "so_delivery_com_espaco"
            is_dark_kitchen = False
            possui_espaco_fisico = True
            capacidade_lugares = int(rng.integers(18, 55))
            tem_area_espera = False
            tipo_ponto = "rua_comercial"
            sinais_maps = "duvidoso" if rng.random() < 0.65 else "nao_encontrado"
            maps_nota = None if sinais_maps == "nao_encontrado" else round(float(clamp(rng.normal(4.0, 0.3), 3.3, 4.6)), 2)
            maps_total = 0 if sinais_maps == "nao_encontrado" else int(rng.integers(8, 70))
            maps_fotos = int(rng.integers(0, 3))
            cnpj_bate = False

        ticket = round(float(clamp(rng.normal(48, 15), 24, 105)), 2)
        pedidos = int(clamp(rng.normal(520, 270), 90, 1750))
        nota_ifood = round(float(clamp(rng.normal(4.32, 0.24), 3.6, 4.85)), 2)
        recorrencia = round(float(clamp(rng.normal(28, 9), 10, 52)), 2)
        preparo = int(clamp(rng.normal(31, 8), 16, 54))
        canc_pico = round(float(clamp(rng.normal(3.8, 1.6), 0.6, 9.5)), 2)
        ociosidade = round(float(clamp(rng.normal(39, 13), 12, 70)), 2)
        sobrecarga = round(float(clamp(rng.normal(66, 15), 28, 92)), 2)

    return {
        "codigo_parceiro": codigo_parceiro,
        "nome_fantasia": nome,
        "cnpj_sintetico": cnpj,
        "praca_id": praca_id,
        "bairro": bairro,
        "endereco_cadastro": endereco,
        "categoria_culinaria": categoria,
        "ticket_medio_delivery": ticket,
        "pedidos_delivery_mes": pedidos,
        "nota_media_ifood": nota_ifood,
        "taxa_recorrencia_clientes": recorrencia,
        "tempo_preparo_medio_min": preparo,
        "taxa_cancelamento_pico": canc_pico,
        "ociosidade_janela_vales_pct": ociosidade,
        "sobrecarga_pico_pct": sobrecarga,
        "tipo_operacao": tipo_operacao,
        "is_dark_kitchen": is_dark_kitchen,
        "possui_espaco_fisico": possui_espaco_fisico,
        "capacidade_lugares": capacidade_lugares,
        "tem_area_espera": tem_area_espera,
        "tipo_ponto_comercial": tipo_ponto,
        "sinais_maps_status": sinais_maps,
        "maps_nota": maps_nota,
        "maps_total_avaliacoes": maps_total,
        "maps_fotos_salao_detectadas": maps_fotos,
        "cnpj_sede_bate_endereco": cnpj_bate,
        "status_adesao": status_adesao,
        "data_adesao_comer_fora": data_adesao,
        "divulga_no_salao": divulga_no_salao,
        "usa_reserva_fila": usa_reserva_fila,
        "usa_giftback_crm": usa_giftback_crm,
        "_arquetipo": arquetipo,
        "_status_rollout": status_rollout,
        "_cidade": cidade,
    }


def distribuir_contagens_por_praca(total: int) -> list[int]:
    pesos = [p[7] for p in PRACAS_CATALOG]
    brutos = [int(round(total * w)) for w in pesos]
    diff = total - sum(brutos)
    brutos[0] += diff
    return brutos


def montar_plano_cliente(rest_id: int, rest: dict[str, Any]) -> tuple[Any, ...]:
    arquetipo = rest["_arquetipo"]
    rollout = rest["_status_rollout"]

    if rest["status_adesao"] == "adepto":
        eleg = "pronto_salao_completo" if rest["sobrecarga_pico_pct"] < 80 else "pronto_gradual_vales"
        estagio = "otimizacao_recorrencia" if rest["divulga_no_salao"] else "operacao_ativa"
        progresso = 88.0 if rest["divulga_no_salao"] else 62.0
        janelas = [
            {"janela": "Ter–Qui 14h30–17h30", "foco": "Conversão de recorrentes do delivery com Giftback", "risco_pico": "baixo"},
            {"janela": "Sex–Dom 11h30–13h30", "foco": "Reserva antecipada e fila digital", "risco_pico": "moderado"},
        ]
        alertas = []
        if not rest["divulga_no_salao"]:
            alertas.append({"tipo": "divulgacao_salao", "severidade": "media", "mensagem": "Restaurante ativo no Comer Fora, mas sem sinalização visível/QR no salão."})
        if rest["sobrecarga_pico_pct"] >= 80:
            alertas.append({"tipo": "pico_delivery", "severidade": "alta", "mensagem": "Pico de delivery acima de 80%: limitar check-in presencial nos horários 19h30–21h30."})
        playbook = {
            "titulo": "Expansão de Retorno e Divulgação no Salão",
            "acoes": [
                "Instalar display de mesa com QR Code para fila e Giftback iFood",
                "Ativar campanha de retorno em 14 dias para clientes do salão",
            ],
        }
    elif rest["is_dark_kitchen"]:
        eleg = "nao_elegivel_dark_kitchen"
        estagio = "diagnostico"
        progresso = 15.0
        janelas = []
        alertas = [
            {"tipo": "dark_kitchen", "severidade": "bloqueio", "mensagem": "Operação sem salão físico (dark kitchen). Não abrir atendimento presencial para evitar atrito e falha de experiência."}
        ]
        playbook = {
            "titulo": "Bloqueio de Salão — Foco em Retenção Delivery",
            "acoes": [
                "Manter fora das levas presenciais do Comer Fora",
                "Avaliar somente fidelização digital se houver ponto de retirada estruturado",
            ],
        }
    elif rollout in ("planejada", "nao_disponivel"):
        eleg = "aguardando_praca"
        estagio = "diagnostico"
        progresso = 20.0
        janelas = []
        alertas = [
            {"tipo": "praca_inativa", "severidade": "media", "mensagem": f"Praça {rest['_cidade']} ainda está em estágio '{rollout}' para o Comer Fora."}
        ]
        playbook = {
            "titulo": "Pré-cadastro para Próxima Onda Regional",
            "acoes": ["Confirmar capacidade de salão e manter SLA de preparo para abertura da praça"],
        }
    elif arquetipo == "espaco_pico_alto":
        eleg = "pronto_gradual_vales"
        estagio = "piloto_janelas_ociosas"
        progresso = 45.0
        janelas = [
            {"janela": "Seg–Qui 15h00–18h00", "foco": "Ocupar ociosidade de vale sem concorrer com jantar", "risco_pico": "baixo"},
            {"janela": "Sáb 15h00–17h30", "foco": "Check-in limitado por capacidade de praça/cozinha", "risco_pico": "baixo"},
        ]
        alertas = [
            {"tipo": "anti_canibalizacao", "severidade": "alta", "mensagem": f"Sobrecarga de pico em {rest['sobrecarga_pico_pct']}% e cancelamento de {rest['taxa_cancelamento_pico']}%. Ativar salão apenas em janelas ociosas."}
        ]
        playbook = {
            "titulo": "Ativação Gradual Anti-Canibalização",
            "acoes": [
                "Travar reservas presenciais entre 19h00 e 21h30 nos primeiros 30 dias",
                "Oferecer benefício Comer Fora exclusivo para janelas de baixa demanda",
            ],
        }
    elif rest["tipo_operacao"] == "balcao_retirada" or not rest["cnpj_sede_bate_endereco"]:
        eleg = "somente_fidelizacao_retirada"
        estagio = "preparacao_salao"
        progresso = 30.0
        janelas = [{"janela": "Ter–Sex 14h00–17h00", "foco": "Retirada rápida + cupom de recorrência", "risco_pico": "baixo"}]
        alertas = [
            {"tipo": "validacao_cadastral", "severidade": "media", "mensagem": "Validar endereço comercial/fotos do ambiente antes de habilitar reserva de mesas."}
        ]
        playbook = {
            "titulo": "Validação de Ponto & Fidelização de Balcão",
            "acoes": ["Conferir endereço sede vs. ponto de atendimento", "Testar Giftback em retirada local"],
        }
    else:
        eleg = "pronto_salao_completo"
        estagio = "preparacao_salao"
        progresso = 55.0
        janelas = [
            {"janela": "Ter–Qui 12h00–14h30", "foco": "Almoço executivo com fila inteligente", "risco_pico": "baixo"},
            {"janela": "Sex–Dom 18h30–22h00", "foco": "Reserva antecipada + conversão de clientes do delivery", "risco_pico": "baixo"},
        ]
        alertas = []
        playbook = {
            "titulo": "Onboarding Acelerado — 1ª Leva Comer Fora",
            "acoes": [
                "Habilitar perfil presencial com fotos verificadas e capacidade de lugares",
                "Disparar convite de visita presencial para clientes recorrentes do bairro",
            ],
        }

    sim_params = {
        "capacidade_alocada_comer_fora_pct": 25 if eleg == "pronto_gradual_vales" else (45 if eleg == "pronto_salao_completo" else 0),
        "proteger_horario_pico_delivery": eleg == "pronto_gradual_vales",
        "meta_conversao_recorrentes_pct": 12 if eleg != "nao_elegivel_dark_kitchen" else 0,
    }

    return (
        rest_id,
        eleg,
        estagio,
        Jsonb(janelas),
        Jsonb(alertas),
        Jsonb(playbook),
        Jsonb(sim_params),
        progresso,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera dados 100% sintéticos no Cloud SQL PostgreSQL.")
    parser.add_argument("--reset", action="store_true", help="Limpa tabelas antes de inserir os dados.")
    args = parser.parse_args()

    rng = np.random.default_rng(SEED)
    py_rng = random.Random(SEED)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM pracas;")
            existing_pracas = cur.fetchone()[0]
            if existing_pracas > 0 and not args.reset:
                print(f"Base já possui {existing_pracas} praças. Use --reset para recarregar.")
                return

            if args.reset:
                cur.execute(
                    """
                    TRUNCATE TABLE
                        kpis_snapshots,
                        planos_operacao_cliente,
                        prospeccao_eventos,
                        ml_qualificacao,
                        restaurantes,
                        pracas
                    RESTART IDENTITY CASCADE;
                    """
                )

            # 1) Inserir praças
            praca_rows = [
                (p[0], p[1], p[2], p[3], p[4], p[5], p[6])
                for p in PRACAS_CATALOG
            ]
            cur.executemany(
                """
                INSERT INTO pracas (
                    codigo, cidade, uf, regiao, status_rollout,
                    densidade_usuarios_comer_fora, meta_usuarios_2028
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s);
                """,
                praca_rows,
            )
            cur.execute("SELECT id, codigo FROM pracas;")
            praca_id_map = {codigo: pid for pid, codigo in cur.fetchall()}

            # 2) Gerar 2.500 restaurantes sintéticos
            contagens = distribuir_contagens_por_praca(TOTAL_RESTAURANTES)
            restaurantes_gerados: list[dict[str, Any]] = []
            idx_global = 1

            for praca_info, n_praca in zip(PRACAS_CATALOG, contagens):
                codigo_praca = praca_info[0]
                status_rollout = praca_info[4]
                pid = praca_id_map[codigo_praca]

                if status_rollout == "ativa":
                    taxa_adepto = 0.31
                elif status_rollout == "em_expansao":
                    taxa_adepto = 0.10
                else:
                    taxa_adepto = 0.0

                n_adeptos = int(round(n_praca * taxa_adepto))
                n_nao_adeptos = n_praca - n_adeptos

                arquetipos = ["adepto"] * n_adeptos
                if status_rollout in ("planejada", "nao_disponivel"):
                    arquetipos.extend(["fora_de_praca"] * n_nao_adeptos)
                else:
                    na_choices = py_rng.choices(
                        ["alto_fit_1a_leva", "espaco_pico_alto", "dark_kitchen", "balcao_ou_inconsistente"],
                        weights=[0.22, 0.19, 0.32, 0.27],
                        k=n_nao_adeptos,
                    )
                    arquetipos.extend(na_choices)

                py_rng.shuffle(arquetipos)
                for arq in arquetipos:
                    restaurantes_gerados.append(
                        gerar_restaurante(idx_global, pid, praca_info, arq, rng, py_rng)
                    )
                    idx_global += 1

            insert_rest_sql = """
                INSERT INTO restaurantes (
                    codigo_parceiro, nome_fantasia, cnpj_sintetico, praca_id, bairro,
                    endereco_cadastro, categoria_culinaria, ticket_medio_delivery,
                    pedidos_delivery_mes, nota_media_ifood, taxa_recorrencia_clientes,
                    tempo_preparo_medio_min, taxa_cancelamento_pico,
                    ociosidade_janela_vales_pct, sobrecarga_pico_pct,
                    tipo_operacao, is_dark_kitchen, possui_espaco_fisico,
                    capacidade_lugares, tem_area_espera, tipo_ponto_comercial,
                    sinais_maps_status, maps_nota, maps_total_avaliacoes,
                    maps_fotos_salao_detectadas, cnpj_sede_bate_endereco,
                    status_adesao, data_adesao_comer_fora, divulga_no_salao,
                    usa_reserva_fila, usa_giftback_crm
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                );
            """
            rest_params = [
                (
                    r["codigo_parceiro"], r["nome_fantasia"], r["cnpj_sintetico"], r["praca_id"], r["bairro"],
                    r["endereco_cadastro"], r["categoria_culinaria"], r["ticket_medio_delivery"],
                    r["pedidos_delivery_mes"], r["nota_media_ifood"], r["taxa_recorrencia_clientes"],
                    r["tempo_preparo_medio_min"], r["taxa_cancelamento_pico"],
                    r["ociosidade_janela_vales_pct"], r["sobrecarga_pico_pct"],
                    r["tipo_operacao"], r["is_dark_kitchen"], r["possui_espaco_fisico"],
                    r["capacidade_lugares"], r["tem_area_espera"], r["tipo_ponto_comercial"],
                    r["sinais_maps_status"], r["maps_nota"], r["maps_total_avaliacoes"],
                    r["maps_fotos_salao_detectadas"], r["cnpj_sede_bate_endereco"],
                    r["status_adesao"], r["data_adesao_comer_fora"], r["divulga_no_salao"],
                    r["usa_reserva_fila"], r["usa_giftback_crm"],
                )
                for r in restaurantes_gerados
            ]
            cur.executemany(insert_rest_sql, rest_params)

            cur.execute("SELECT id, codigo_parceiro FROM restaurantes;")
            rest_id_map = {cod: rid for rid, cod in cur.fetchall()}

            # 3) Eventos iniciais de prospecção (~420 eventos)
            candidatos_prospec = [
                r for r in restaurantes_gerados
                if r["status_adesao"] == "nao_adepto" and r["_status_rollout"] in ("ativa", "em_expansao")
            ]
            amostra_prospec = py_rng.sample(candidatos_prospec, min(420, len(candidatos_prospec)))
            eventos_rows = []
            agora = datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)

            for r in amostra_prospec:
                rid = rest_id_map[r["codigo_parceiro"]]
                arq = r["_arquetipo"]
                if arq == "dark_kitchen":
                    status_funil = "descartado_sem_fit"
                    canal = "portal_parceiro"
                    msg = None
                    resp = "Triagem automática identificou operação sem salão físico (dark kitchen)."
                elif arq == "alto_fit_1a_leva":
                    status_funil = py_rng.choices(
                        ["convite_enviado", "convite_lido", "diagnostico_iniciado", "simulacao_concluida", "ativado_comer_fora", "elegivel_fila"],
                        weights=[0.22, 0.20, 0.22, 0.18, 0.08, 0.10],
                    )[0]
                    canal = "whatsapp_api"
                    msg = (
                        f"Olá, equipe {r['nome_fantasia']}! Identificamos potencial no seu salão em {r['bairro']} "
                        f"para ocupar janelas ociosas sem impactar o delivery. Acesse seu diagnóstico Comer Fora."
                    )
                    resp = "Parceiro abriu o link de simulação." if status_funil in ("diagnostico_iniciado", "simulacao_concluida", "ativado_comer_fora") else None
                elif arq == "espaco_pico_alto":
                    status_funil = py_rng.choices(
                        ["elegivel_fila", "convite_enviado", "diagnostico_iniciado", "recusado"],
                        weights=[0.25, 0.35, 0.25, 0.15],
                    )[0]
                    canal = "whatsapp_api"
                    msg = (
                        f"Oi, {r['nome_fantasia']}! Preparamos um plano gradual para o seu salão focado apenas em horários de vale "
                        f"para proteger sua operação de pico no delivery."
                    )
                    resp = "Preocupação com tempo de cozinha no jantar." if status_funil == "recusado" else None
                else:
                    status_funil = py_rng.choices(["elegivel_fila", "descartado_sem_fit", "convite_enviado"], weights=[0.4, 0.4, 0.2])[0]
                    canal = "email"
                    msg = "Solicitação de confirmação de ponto físico e endereço sede para elegibilidade Comer Fora."
                    resp = None

                payload = {
                    "maps_status": r["sinais_maps_status"],
                    "maps_fotos_salao": r["maps_fotos_salao_detectadas"],
                    "cnpj_sede_match": r["cnpj_sede_bate_endereco"],
                    "whatsapp_template": "comer_fora_convite_diagnostico_v1" if canal == "whatsapp_api" else None,
                    "praca": r["_cidade"],
                }
                criado_em = agora - timedelta(days=int(rng.integers(1, 45)), hours=int(rng.integers(0, 23)))
                eventos_rows.append((
                    rid,
                    "Leva_Piloto_2026_Q4",
                    canal,
                    status_funil,
                    msg,
                    resp,
                    Jsonb(payload),
                    criado_em,
                ))

            cur.executemany(
                """
                INSERT INTO prospeccao_eventos (
                    restaurante_id, leva_campanha, canal, status_funil,
                    mensagem_enviada, resposta_parceiro, payload_enriquecimento, criado_em
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                """,
                eventos_rows,
            )

            # 4) Planos iniciais de operação do cliente (todos os adeptos + 160 não adeptos piloto)
            adeptos_list = [r for r in restaurantes_gerados if r["status_adesao"] == "adepto"]
            nao_adeptos_piloto = py_rng.sample(
                [r for r in restaurantes_gerados if r["status_adesao"] == "nao_adepto"],
                160,
            )
            planos_rows = [
                montar_plano_cliente(rest_id_map[r["codigo_parceiro"]], r)
                for r in (adeptos_list + nao_adeptos_piloto)
            ]
            cur.executemany(
                """
                INSERT INTO planos_operacao_cliente (
                    restaurante_id, status_elegibilidade, estagio_plano,
                    janelas_recomendadas, alertas_operacionais,
                    playbook_ativo, simulacao_parametros, progresso_pct
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                """,
                planos_rows,
            )

            # 5) Snapshots de KPIs (6 meses consolidados + por praça)
            meses = [
                date(2026, 7, 1),
                date(2026, 8, 1),
                date(2026, 9, 1),
                date(2026, 10, 1),
                date(2026, 11, 1),
                date(2026, 12, 1),
            ]
            total_base = len(restaurantes_gerados)
            total_adeptos_atual = len(adeptos_list)
            total_divulgam_atual = sum(1 for r in adeptos_list if r["divulga_no_salao"])

            snapshots_rows = []
            for m_idx, ref_date in enumerate(meses):
                fator = 0.72 + m_idx * 0.056  # progressão sintética até 1.00 em dez/2026
                adeptos_m = int(round(total_adeptos_atual * fator))
                divulgam_m = int(round(total_divulgam_atual * (0.65 + m_idx * 0.07)))
                eleg_1a = int(round(360 * (0.85 + m_idx * 0.03)))
                convites = int(round(45 + m_idx * 55))
                sims = int(round(18 + m_idx * 24))
                ativs = int(round(6 + m_idx * 9))
                usuarios_proj = int(round(2500000 + m_idx * 145000))
                sla_preservado = round(97.8 + m_idx * 0.18, 2)

                snapshots_rows.append((
                    ref_date, None, total_base, adeptos_m, divulgam_m,
                    eleg_1a, convites, sims, ativs, usuarios_proj, sla_preservado,
                ))

                for p_info in PRACAS_CATALOG:
                    p_cod = p_info[0]
                    pid = praca_id_map[p_cod]
                    p_rests = [r for r in restaurantes_gerados if r["praca_id"] == pid]
                    p_adep = sum(1 for r in p_rests if r["status_adesao"] == "adepto")
                    p_div = sum(1 for r in p_rests if r["status_adesao"] == "adepto" and r["divulga_no_salao"])
                    p_eleg = sum(1 for r in p_rests if r["_arquetipo"] == "alto_fit_1a_leva")
                    snapshots_rows.append((
                        ref_date,
                        pid,
                        len(p_rests),
                        int(round(p_adep * fator)),
                        int(round(p_div * (0.65 + m_idx * 0.07))),
                        p_eleg,
                        int(round(p_eleg * (0.15 + m_idx * 0.10))),
                        int(round(p_eleg * (0.06 + m_idx * 0.05))),
                        int(round(p_eleg * (0.02 + m_idx * 0.02))),
                        int(round((p_info[6] * 0.52) + m_idx * (p_info[6] * 0.025))),
                        round(97.5 + m_idx * 0.2, 2),
                    ))

            cur.executemany(
                """
                INSERT INTO kpis_snapshots (
                    data_referencia, praca_id, total_restaurantes_base,
                    total_adeptos, adeptos_divulgam_salao, elegiveis_1a_leva,
                    convites_enviados, simulacoes_concluidas, ativacoes_confirmadas,
                    usuarios_ativos_comer_fora_proj, sla_delivery_preservado_pct
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                """,
                snapshots_rows,
            )

        conn.commit()

    print(
        f"Carga sintética concluída (seed={SEED}): "
        f"{len(PRACAS_CATALOG)} praças, {len(restaurantes_gerados)} restaurantes, "
        f"{len(eventos_rows)} eventos de prospecção, {len(planos_rows)} planos e "
        f"{len(snapshots_rows)} snapshots de KPI."
    )


if __name__ == "__main__":
    main()
