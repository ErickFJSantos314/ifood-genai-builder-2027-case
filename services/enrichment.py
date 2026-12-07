"""Adaptador de enriquecimento (Google Maps + CNPJ) em modo sintético e re-score ML."""

from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.pipeline import (
    ALL_MODEL_FEATURES,
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    ScoringConfig,
    _apply_business_rules,
    _compute_local_explanations,
    get_db_connection,
    prepare_feature_frame,
    save_scores_to_db,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT_DIR / "models" / "hgb_fit_model.joblib"
DATASET_CSV_PATH = ROOT_DIR / "data" / "vw_dataset_ml.csv"

CNAE_MAP = {
    "Padaria & Café": ("4721-1/02", "Padaria e confeitaria com predominância de revenda"),
    "Hambúrguer Artesanal": ("5611-2/03", "Lanchonetes, casas de chá, de sucos e similares"),
    "Pizzaria": ("5611-2/01", "Restaurantes e similares"),
    "Saudável & Bowls": ("5611-2/03", "Lanchonetes, casas de chá, de sucos e similares"),
}


@lru_cache(maxsize=1)
def _load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Modelo ML não encontrado em {MODEL_PATH}")
    return joblib.load(MODEL_PATH)


@lru_cache(maxsize=1)
def _load_train_reference() -> pd.DataFrame:
    if DATASET_CSV_PATH.exists():
        df = pd.read_csv(DATASET_CSV_PATH)
    else:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM vw_dataset_ml WHERE status_rollout IN ('ativa', 'em_expansao');"
                )
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        df = pd.DataFrame(rows, columns=cols)
    df_train = df[df["status_rollout"].isin(["ativa", "em_expansao"])].copy()
    return prepare_feature_frame(df_train)


def verify_maps_and_cnpj(
    restaurante: dict[str, Any],
    override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Simula consulta Google Places + Receita/CNPJ no contrato de produção (100% sintético)."""
    dados = dict(restaurante)
    if override:
        dados.update(override)

    codigo = str(dados.get("codigo_parceiro", "IFD-000"))
    digest = hashlib.sha1(codigo.encode("utf-8")).hexdigest()[:12].upper()

    sinais_maps = str(dados.get("sinais_maps_status", "nao_encontrado"))
    is_dk = bool(dados.get("is_dark_kitchen", False))
    possui_espaco = bool(dados.get("possui_espaco_fisico", False))
    capacidade = int(dados.get("capacidade_lugares", 0) or 0)
    fotos = int(dados.get("maps_fotos_salao_detectadas", 0) or 0)
    maps_nota = float(dados["maps_nota"]) if dados.get("maps_nota") is not None else 0.0
    maps_avals = int(dados.get("maps_total_avaliacoes", 0) or 0)
    cnpj_bate = bool(dados.get("cnpj_sede_bate_endereco", False))

    categoria = str(dados.get("categoria_culinaria", "Brasileira"))
    cnae_code, cnae_desc = CNAE_MAP.get(
        categoria, ("5611-2/01", "Restaurantes e similares")
    )
    endereco_ifood = str(dados.get("endereco_cadastro", ""))
    if cnpj_bate:
        endereco_sede = endereco_ifood
        similaridade = 97.4
    else:
        cidade = str(dados.get("cidade", "Praça Local"))
        uf = str(dados.get("uf", "BR"))
        endereco_sede = f"Rua Comercial Alternativa, 900 - Centro, {cidade}/{uf} (sede administrativa divergente)"
        similaridade = 42.0

    dine_in = (not is_dk) and possui_espaco and sinais_maps in ("confirmado_salao", "duvidoso")

    return {
        "source_mode": "simulated_synthetic",
        "aviso_sintetico": (
            "Dados 100% sintéticos para demonstração do fluxo; "
            "adaptador pronto para Google Places API e consulta CNPJ real."
        ),
        "google_maps": {
            "place_id_sintetico": f"ChIJ_SINTETICO_{digest}",
            "business_status": "OPERATIONAL" if sinais_maps != "nao_encontrado" else "NOT_FOUND",
            "dine_in": dine_in,
            "reservable": bool(dine_in and capacidade >= 25),
            "sinais_maps_status": sinais_maps,
            "maps_nota": round(maps_nota, 2),
            "maps_total_avaliacoes": maps_avals,
            "maps_fotos_salao_detectadas": fotos,
        },
        "cnpj_receita": {
            "cnpj_sintetico": str(dados.get("cnpj_sintetico", "")),
            "status_cadastral": "ATIVA",
            "cnae_principal": cnae_code,
            "descricao_cnae": cnae_desc,
            "endereco_ifood": endereco_ifood,
            "endereco_sede_simulado": endereco_sede,
            "similaridade_endereco_pct": similaridade,
            "cnpj_sede_bate_endereco": cnpj_bate,
        },
        "sinais_aplicados": {
            "is_dark_kitchen": is_dk,
            "possui_espaco_fisico": possui_espaco,
            "capacidade_lugares": capacidade,
            "sinais_maps_status": sinais_maps,
            "maps_fotos_salao_detectadas": fotos,
            "cnpj_sede_bate_endereco": cnpj_bate,
        },
    }


def _fetch_restaurant_and_score(restaurante_id: int) -> tuple[dict[str, Any], dict[str, Any] | None]:
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    v.*,
                    r.cnpj_sintetico,
                    r.endereco_cadastro,
                    r.bairro
                FROM vw_dataset_ml v
                JOIN restaurantes r ON r.id = v.restaurante_id
                WHERE v.restaurante_id = %s;
                """,
                (restaurante_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError(f"Restaurante id={restaurante_id} não encontrado.")
            cols = [d.name for d in cur.description]
            rest_dict = dict(zip(cols, row))

            cur.execute(
                """
                SELECT modelo_versao, probabilidade_fit, score_fit, faixa_prioridade,
                       elegivel_regra_negocio, motivo_bloqueio_regra, risco_canibalizacao,
                       fatores_explicativos
                FROM ml_qualificacao
                WHERE restaurante_id = %s;
                """,
                (restaurante_id,),
            )
            ml_row = cur.fetchone()
            if ml_row:
                ml_cols = [d.name for d in cur.description]
                antes = dict(zip(ml_cols, ml_row))
                antes["probabilidade_fit"] = float(antes["probabilidade_fit"])
                antes["score_fit"] = float(antes["score_fit"])
            else:
                antes = None

    for num_col in (
        "ticket_medio_delivery",
        "nota_media_ifood",
        "taxa_recorrencia_clientes",
        "taxa_cancelamento_pico",
        "ociosidade_janela_vales_pct",
        "sobrecarga_pico_pct",
        "maps_nota",
        "densidade_usuarios_comer_fora",
    ):
        if rest_dict.get(num_col) is not None:
            rest_dict[num_col] = float(rest_dict[num_col])
    return rest_dict, antes


def revalidate_and_rescore_restaurant(
    restaurante_id: int,
    override: dict[str, Any] | None = None,
    persist_changes: bool = False,
    config: ScoringConfig | None = None,
) -> dict[str, Any]:
    """Revalida sinais de Maps/CNPJ (com override opcional) e recalcula o score ML."""
    rest_dict, antes = _fetch_restaurant_and_score(restaurante_id)
    enrichment_payload = verify_maps_and_cnpj(rest_dict, override=override)

    updated = dict(rest_dict)
    if override:
        updated.update(override)

    df_row = pd.DataFrame([updated])
    X_row = prepare_feature_frame(df_row)
    X_train_ref = _load_train_reference()
    model = _load_model()

    probs = model.predict_proba(X_row)[:, 1]
    explanations = _compute_local_explanations(model, X_row, X_train_ref, probs)
    scored_df = _apply_business_rules(df_row, probs, explanations, config or ScoringConfig())
    depois_row = scored_df.iloc[0].to_dict()

    depois = {
        "modelo_versao": depois_row["modelo_versao"],
        "probabilidade_fit": float(depois_row["probabilidade_fit"]),
        "score_fit": float(depois_row["score_fit"]),
        "faixa_prioridade": depois_row["faixa_prioridade"],
        "elegivel_regra_negocio": bool(depois_row["elegivel_regra_negocio"]),
        "motivo_bloqueio_regra": depois_row["motivo_bloqueio_regra"],
        "risco_canibalizacao": depois_row["risco_canibalizacao"],
        "fatores_explicativos": depois_row["fatores_explicativos"],
    }

    if persist_changes:
        allowed_override_cols = {
            "tipo_operacao",
            "is_dark_kitchen",
            "possui_espaco_fisico",
            "capacidade_lugares",
            "tem_area_espera",
            "sinais_maps_status",
            "maps_nota",
            "maps_total_avaliacoes",
            "maps_fotos_salao_detectadas",
            "cnpj_sede_bate_endereco",
            "sobrecarga_pico_pct",
            "taxa_cancelamento_pico",
            "ociosidade_janela_vales_pct",
        }
        with get_db_connection() as conn:
            if override:
                updates = {k: v for k, v in override.items() if k in allowed_override_cols}
                if updates:
                    set_clause = ", ".join(f"{col} = %s" for col in updates)
                    vals = list(updates.values()) + [restaurante_id]
                    with conn.cursor() as cur:
                        cur.execute(
                            f"UPDATE restaurantes SET {set_clause}, updated_at = NOW() WHERE id = %s;",
                            vals,
                        )
            save_scores_to_db(scored_df, conn=conn)

    return {
        "restaurante_id": restaurante_id,
        "codigo_parceiro": rest_dict["codigo_parceiro"],
        "nome_fantasia": rest_dict["nome_fantasia"],
        "antes": antes,
        "depois": depois,
        "enrichment_payload": enrichment_payload,
        "persistido": persist_changes,
    }
