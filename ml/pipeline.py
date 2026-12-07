"""Pipeline reutilizável de ML (scikit-learn), explicabilidade e guardrails de negócio."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder


ROOT_DIR = Path(__file__).resolve().parent.parent

# Colunas excluídas do vetor X para evitar data leakage pós-adesão ou viés de seleção PU
LEAKAGE_FEATURES = [
    "status_adesao",
    "target_adepto",
    "divulga_no_salao",
    "usa_reserva_fila",
    "usa_giftback_crm",
    "tipo_operacao",
]

# Colunas geográficas/rollout tratadas na camada determinística de praça
GEO_EXCLUDED_FEATURES = [
    "praca_codigo",
    "cidade",
    "uf",
    "regiao",
    "status_rollout",
    "densidade_usuarios_comer_fora",
]

NUMERIC_FEATURES = [
    "ticket_medio_delivery",
    "pedidos_delivery_mes",
    "nota_media_ifood",
    "taxa_recorrencia_clientes",
    "tempo_preparo_medio_min",
    "taxa_cancelamento_pico",
    "ociosidade_janela_vales_pct",
    "sobrecarga_pico_pct",
    "is_dark_kitchen",
    "possui_espaco_fisico",
    "capacidade_lugares",
    "tem_area_espera",
    "maps_nota",
    "maps_total_avaliacoes",
    "maps_fotos_salao_detectadas",
    "cnpj_sede_bate_endereco",
]

CATEGORICAL_FEATURES = [
    "categoria_culinaria",
    "tipo_ponto_comercial",
    "sinais_maps_status",
]

ALL_MODEL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Restrições monotônicas nativas alinhadas a ALL_MODEL_FEATURES (19 features)
MONOTONIC_CONSTRAINTS = [
    1,   # ticket_medio_delivery
    0,   # pedidos_delivery_mes
    1,   # nota_media_ifood
    1,   # taxa_recorrencia_clientes
    -1,  # tempo_preparo_medio_min
    -1,  # taxa_cancelamento_pico
    1,   # ociosidade_janela_vales_pct
    -1,  # sobrecarga_pico_pct
    -1,  # is_dark_kitchen
    1,   # possui_espaco_fisico
    1,   # capacidade_lugares
    1,   # tem_area_espera
    1,   # maps_nota
    1,   # maps_total_avaliacoes
    1,   # maps_fotos_salao_detectadas
    1,   # cnpj_sede_bate_endereco
    0,   # categoria_culinaria
    0,   # tipo_ponto_comercial
    0,   # sinais_maps_status
]

FEATURE_LABELS_PT = {
    "ticket_medio_delivery": "Ticket médio delivery (R$)",
    "pedidos_delivery_mes": "Pedidos/mês no delivery",
    "nota_media_ifood": "Nota média no iFood",
    "taxa_recorrencia_clientes": "Recorrência de clientes (%)",
    "tempo_preparo_medio_min": "Tempo médio de preparo (min)",
    "taxa_cancelamento_pico": "Cancelamento no pico (%)",
    "ociosidade_janela_vales_pct": "Ociosidade em janelas de vale (%)",
    "sobrecarga_pico_pct": "Sobrecarga em horário de pico (%)",
    "is_dark_kitchen": "Operação dark kitchen",
    "possui_espaco_fisico": "Possui espaço físico / salão",
    "capacidade_lugares": "Capacidade de lugares",
    "tem_area_espera": "Área de espera",
    "maps_nota": "Nota no Google Maps",
    "maps_total_avaliacoes": "Avaliações no Google Maps",
    "maps_fotos_salao_detectadas": "Fotos de salão no Maps",
    "cnpj_sede_bate_endereco": "Endereço bate com sede CNPJ",
    "categoria_culinaria": "Categoria culinária",
    "tipo_operacao": "Tipo de operação",
    "tipo_ponto_comercial": "Tipo de ponto comercial",
    "sinais_maps_status": "Validação de salão no Maps",
}


@dataclass
class ScoringConfig:
    """Parâmetros ajustáveis de qualificação e guardrails (demo ao vivo)."""

    model_version: str = "hgb_v1_colab"
    random_state: int = 2027
    threshold_1a_leva: float = 70.0
    threshold_levas_seguintes: float = 45.0
    pico_alto_sobrecarga: float = 82.0
    pico_alto_cancelamento: float = 5.5
    pico_moderado_sobrecarga: float = 70.0
    pico_moderado_cancelamento: float = 3.5
    incluir_expansao_na_1a_leva: bool = False


def get_db_connection(autocommit: bool = False) -> psycopg.Connection:
    load_dotenv(ROOT_DIR / ".env")
    host = os.environ["DB_HOST"].strip()
    kwargs: dict[str, Any] = {
        "host": host,
        "dbname": os.environ["DB_NAME"],
        "user": os.environ["DB_USER"],
        "password": os.environ["DB_PASSWORD"],
        "connect_timeout": 15,
        "options": "-c client_encoding=UTF8",
        "autocommit": autocommit,
    }
    if not host.startswith("/"):
        kwargs["port"] = int(os.environ.get("DB_PORT", "5432"))
        kwargs["sslmode"] = os.environ.get("DB_SSLMODE", "require")
    return psycopg.connect(**kwargs)


def load_dataset_from_db() -> pd.DataFrame:
    """Carrega a view vw_dataset_ml do Cloud SQL PostgreSQL."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM vw_dataset_ml ORDER BY restaurante_id;")
            rows = cur.fetchall()
            cols = [desc.name for desc in cur.description]
    df = pd.DataFrame(rows, columns=cols)
    for col in [
        "ticket_medio_delivery",
        "nota_media_ifood",
        "taxa_recorrencia_clientes",
        "taxa_cancelamento_pico",
        "ociosidade_janela_vales_pct",
        "sobrecarga_pico_pct",
        "maps_nota",
        "densidade_usuarios_comer_fora",
    ]:
        if col in df.columns:
            df[col] = df[col].astype(float)
    return df


def prepare_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Prepara matriz X validando ausência de leakage e tipos consistentes."""
    missing = [c for c in ALL_MODEL_FEATURES if c not in df.columns]
    if missing:
        raise ValueError(f"Colunas ausentes no dataset de ML: {missing}")

    X = df[ALL_MODEL_FEATURES].copy()
    for col in NUMERIC_FEATURES:
        X[col] = X[col].astype(float)
    for col in CATEGORICAL_FEATURES:
        X[col] = X[col].astype(str)
    return X


def build_hgb_pipeline(random_state: int = 2027) -> Pipeline:
    """Pipeline principal com HistGradientBoostingClassifier."""
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", "passthrough", NUMERIC_FEATURES),
            (
                "cat",
                OrdinalEncoder(
                    handle_unknown="use_encoded_value",
                    unknown_value=-1,
                    encoded_missing_value=-2,
                ),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )
    categorical_indices = list(
        range(len(NUMERIC_FEATURES), len(NUMERIC_FEATURES) + len(CATEGORICAL_FEATURES))
    )
    clf = HistGradientBoostingClassifier(
        max_iter=120,
        max_depth=3,
        learning_rate=0.05,
        min_samples_leaf=40,
        l2_regularization=5.0,
        monotonic_cst=MONOTONIC_CONSTRAINTS,
        categorical_features=categorical_indices,
        class_weight="balanced",
        random_state=random_state,
    )
    return Pipeline([("preprocessor", preprocessor), ("classifier", clf)])


def build_rf_pipeline(random_state: int = 2027) -> Pipeline:
    """Pipeline comparativo (baseline) com RandomForestClassifier."""
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", "passthrough", NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )
    clf = RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=10,
        class_weight="balanced",
        random_state=random_state,
        n_jobs=1,
    )
    return Pipeline([("preprocessor", preprocessor), ("classifier", clf)])


def _compute_cv_metrics(
    pipeline: Pipeline,
    X: pd.DataFrame,
    y: np.ndarray,
    cv: StratifiedKFold,
) -> dict[str, float]:
    oof_probs = cross_val_predict(pipeline, X, y, cv=cv, method="predict_proba")[:, 1]
    oof_preds = (oof_probs >= 0.5).astype(int)
    return {
        "roc_auc": round(float(roc_auc_score(y, oof_probs)), 4),
        "average_precision": round(float(average_precision_score(y, oof_probs)), 4),
        "f1_at_0_5": round(float(f1_score(y, oof_preds)), 4),
        "brier_score": round(float(brier_score_loss(y, oof_probs)), 4),
    }


def _format_value_pt(feature: str, val: Any) -> str:
    if feature in ("is_dark_kitchen", "possui_espaco_fisico", "tem_area_espera", "cnpj_sede_bate_endereco"):
        return "Sim" if float(val) >= 0.5 else "Não"
    if feature in ("ticket_medio_delivery",):
        return f"R$ {float(val):.2f}"
    if feature in (
        "taxa_recorrencia_clientes",
        "taxa_cancelamento_pico",
        "ociosidade_janela_vales_pct",
        "sobrecarga_pico_pct",
    ):
        return f"{float(val):.1f}%"
    if feature in ("nota_media_ifood", "maps_nota"):
        return f"{float(val):.2f}"
    if feature in ("pedidos_delivery_mes", "tempo_preparo_medio_min", "capacidade_lugares", "maps_total_avaliacoes", "maps_fotos_salao_detectadas"):
        return f"{int(round(float(val)))}"
    return str(val)


def _compute_local_explanations(
    model: Pipeline,
    X_all: pd.DataFrame,
    X_train: pd.DataFrame,
    probs_all: np.ndarray,
) -> list[list[dict[str, Any]]]:
    """Calcula impacto marginal (em pontos 0-100) substituindo cada feature por sua referência neutra."""
    neutral_ref: dict[str, Any] = {}
    for col in NUMERIC_FEATURES:
        neutral_ref[col] = float(X_train[col].median())
    for col in CATEGORICAL_FEATURES:
        neutral_ref[col] = str(X_train[col].mode().iloc[0])

    n_rows = len(X_all)
    deltas = np.zeros((n_rows, len(ALL_MODEL_FEATURES)), dtype=float)

    for j, col in enumerate(ALL_MODEL_FEATURES):
        X_perturbed = X_all.copy()
        X_perturbed[col] = neutral_ref[col]
        probs_perturbed = model.predict_proba(X_perturbed)[:, 1]
        deltas[:, j] = (probs_all - probs_perturbed) * 100.0

    explanations: list[list[dict[str, Any]]] = []
    for i in range(n_rows):
        row_deltas = deltas[i]
        order = np.argsort(np.abs(row_deltas))[::-1]
        top_factors: list[dict[str, Any]] = []
        for j in order:
            impact = float(row_deltas[j])
            if abs(impact) < 0.5:
                continue
            feat = ALL_MODEL_FEATURES[j]
            val = X_all.iloc[i][feat]
            val_fmt = _format_value_pt(feat, val)
            label = FEATURE_LABELS_PT.get(feat, feat)
            direcao = "positivo" if impact > 0 else "negativo"
            sinal = "+" if impact > 0 else ""
            top_factors.append(
                {
                    "feature": feat,
                    "label": label,
                    "direcao": direcao,
                    "impacto": round(impact, 2),
                    "valor_atual": val_fmt,
                    "descricao": f"{label}: {val_fmt} ({sinal}{impact:.1f} pts no fit)",
                }
            )
            if len(top_factors) == 5:
                break
        if not top_factors:
            for j in order[:3]:
                impact = float(row_deltas[j])
                feat = ALL_MODEL_FEATURES[j]
                val = X_all.iloc[i][feat]
                val_fmt = _format_value_pt(feat, val)
                label = FEATURE_LABELS_PT.get(feat, feat)
                direcao = "positivo" if impact >= 0 else "negativo"
                sinal = "+" if impact >= 0 else ""
                top_factors.append(
                    {
                        "feature": feat,
                        "label": label,
                        "direcao": direcao,
                        "impacto": round(impact, 2),
                        "valor_atual": val_fmt,
                        "descricao": f"{label}: {val_fmt} ({sinal}{impact:.1f} pts no fit)",
                    }
                )
        explanations.append(top_factors)
    return explanations


def _apply_business_rules(
    df: pd.DataFrame,
    probs: np.ndarray,
    explanations: list[list[dict[str, Any]]],
    config: ScoringConfig,
) -> pd.DataFrame:
    """Combina probabilidade do ML com regras determinísticas anti-falso-positivo."""
    records = []
    for idx, (_, row) in enumerate(df.iterrows()):
        prob = float(probs[idx])
        score_fit = round(prob * 100.0, 2)
        sobrecarga = float(row["sobrecarga_pico_pct"])
        canc_pico = float(row["taxa_cancelamento_pico"])

        if sobrecarga >= config.pico_alto_sobrecarga or canc_pico >= config.pico_alto_cancelamento:
            risco = "alto"
        elif sobrecarga >= config.pico_moderado_sobrecarga or canc_pico >= config.pico_moderado_cancelamento:
            risco = "moderado"
        else:
            risco = "baixo"

        is_dk = bool(row["is_dark_kitchen"])
        has_space = bool(row["possui_espaco_fisico"])
        rollout = str(row["status_rollout"])
        maps_status = str(row["sinais_maps_status"])
        cnpj_ok = bool(row["cnpj_sede_bate_endereco"])
        status_adesao = str(row["status_adesao"])

        elegivel = True
        motivo_bloqueio = None

        if is_dk or not has_space:
            elegivel = False
            motivo_bloqueio = "Operação sem espaço físico/salão (dark kitchen ou ausência de salão)"
        elif rollout in ("planejada", "nao_disponivel"):
            elegivel = False
            motivo_bloqueio = f"Praça fora da janela ativa de rollout ({rollout})"
        elif maps_status == "sem_atendimento_local":
            elegivel = False
            motivo_bloqueio = "Google Maps indica ausência de atendimento local"

        if status_adesao == "adepto":
            faixa = "ja_adepto"
        elif not elegivel:
            faixa = "nao_priorizar_agora"
        else:
            praca_ok_1a = rollout == "ativa" or (
                config.incluir_expansao_na_1a_leva and rollout == "em_expansao"
            )
            if (
                praca_ok_1a
                and score_fit >= config.threshold_1a_leva
                and cnpj_ok
                and maps_status == "confirmado_salao"
                and risco != "alto"
            ):
                faixa = "1a_leva"
            elif score_fit >= config.threshold_levas_seguintes:
                faixa = "levas_seguintes"
            else:
                faixa = "nao_priorizar_agora"

        fatores = list(explanations[idx])
        if motivo_bloqueio:
            fatores.insert(
                0,
                {
                    "feature": "guardrail_negocio",
                    "label": "Regra de elegibilidade",
                    "direcao": "bloqueio",
                    "impacto": -100.0,
                    "valor_atual": "Bloqueado",
                    "descricao": motivo_bloqueio,
                },
            )
            fatores = fatores[:5]

        records.append(
            {
                "restaurante_id": int(row["restaurante_id"]),
                "codigo_parceiro": str(row["codigo_parceiro"]),
                "nome_fantasia": str(row["nome_fantasia"]),
                "praca_codigo": str(row["praca_codigo"]),
                "status_rollout": rollout,
                "status_adesao": status_adesao,
                "is_dark_kitchen": is_dk,
                "possui_espaco_fisico": has_space,
                "sinais_maps_status": maps_status,
                "cnpj_sede_bate_endereco": cnpj_ok,
                "modelo_versao": config.model_version,
                "probabilidade_fit": round(prob, 5),
                "score_fit": score_fit,
                "faixa_prioridade": faixa,
                "elegivel_regra_negocio": elegivel,
                "motivo_bloqueio_regra": motivo_bloqueio,
                "risco_canibalizacao": risco,
                "fatores_explicativos": fatores,
            }
        )

    return pd.DataFrame(records)


def train_and_score(
    df: pd.DataFrame,
    config: ScoringConfig | None = None,
) -> tuple[Pipeline, dict[str, Any], pd.DataFrame, pd.DataFrame]:
    """Treina HistGradientBoostingClassifier, compara com RandomForest e pontua toda a base."""
    cfg = config or ScoringConfig()

    df_train = df[df["status_rollout"].isin(["ativa", "em_expansao"])].copy()
    X_train = prepare_feature_frame(df_train)
    y_train = df_train["target_adepto"].astype(int).to_numpy()

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=cfg.random_state)
    hgb_pipe = build_hgb_pipeline(cfg.random_state)
    rf_pipe = build_rf_pipeline(cfg.random_state)

    hgb_cv = _compute_cv_metrics(hgb_pipe, X_train, y_train, cv)
    rf_cv = _compute_cv_metrics(rf_pipe, X_train, y_train, cv)

    # Treino final no conjunto de praças ativas/expansão
    hgb_pipe.fit(X_train, y_train)

    # Importância global por permutação (sobre X_train completo pós-fit + registro transparente)
    perm = permutation_importance(
        hgb_pipe,
        X_train,
        y_train,
        n_repeats=10,
        scoring="roc_auc",
        random_state=cfg.random_state,
        n_jobs=1,
    )
    importances_df = (
        pd.DataFrame(
            {
                "feature": ALL_MODEL_FEATURES,
                "label": [FEATURE_LABELS_PT.get(f, f) for f in ALL_MODEL_FEATURES],
                "importance_mean": np.round(perm.importances_mean, 5),
                "importance_std": np.round(perm.importances_std, 5),
            }
        )
        .sort_values("importance_mean", ascending=False)
        .reset_index(drop=True)
    )

    X_all = prepare_feature_frame(df)
    probs_all = hgb_pipe.predict_proba(X_all)[:, 1]
    explanations = _compute_local_explanations(hgb_pipe, X_all, X_train, probs_all)
    scored_df = _apply_business_rules(df, probs_all, explanations, cfg)

    faixa_counts = scored_df["faixa_prioridade"].value_counts().to_dict()
    risco_counts = scored_df["risco_canibalizacao"].value_counts().to_dict()

    metrics = {
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "config": asdict(cfg),
        "train_rows": int(len(df_train)),
        "train_positives": int(y_train.sum()),
        "total_scored_rows": int(len(scored_df)),
        "features_used": ALL_MODEL_FEATURES,
        "excluded_leakage_features": LEAKAGE_FEATURES,
        "excluded_geo_features": GEO_EXCLUDED_FEATURES,
        "cv_5fold": {
            "HistGradientBoostingClassifier": hgb_cv,
            "RandomForestClassifier": rf_cv,
        },
        "top_permutation_importances": importances_df.head(10).to_dict(orient="records"),
        "faixa_prioridade_counts": {k: int(v) for k, v in faixa_counts.items()},
        "risco_canibalizacao_counts": {k: int(v) for k, v in risco_counts.items()},
    }

    return hgb_pipe, metrics, scored_df, importances_df


def save_scores_to_db(scored_df: pd.DataFrame, conn: psycopg.Connection | None = None) -> int:
    """Persiste os scores, faixas e explicabilidade na tabela ml_qualificacao (upsert)."""
    upsert_sql = """
        INSERT INTO ml_qualificacao (
            restaurante_id,
            modelo_versao,
            probabilidade_fit,
            score_fit,
            faixa_prioridade,
            elegivel_regra_negocio,
            motivo_bloqueio_regra,
            risco_canibalizacao,
            fatores_explicativos,
            avaliado_em
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
        ON CONFLICT (restaurante_id) DO UPDATE SET
            modelo_versao = EXCLUDED.modelo_versao,
            probabilidade_fit = EXCLUDED.probabilidade_fit,
            score_fit = EXCLUDED.score_fit,
            faixa_prioridade = EXCLUDED.faixa_prioridade,
            elegivel_regra_negocio = EXCLUDED.elegivel_regra_negocio,
            motivo_bloqueio_regra = EXCLUDED.motivo_bloqueio_regra,
            risco_canibalizacao = EXCLUDED.risco_canibalizacao,
            fatores_explicativos = EXCLUDED.fatores_explicativos,
            avaliado_em = NOW();
    """

    rows = [
        (
            int(r["restaurante_id"]),
            str(r["modelo_versao"]),
            float(r["probabilidade_fit"]),
            float(r["score_fit"]),
            str(r["faixa_prioridade"]),
            bool(r["elegivel_regra_negocio"]),
            r["motivo_bloqueio_regra"],
            str(r["risco_canibalizacao"]),
            Jsonb(r["fatores_explicativos"]),
        )
        for _, r in scored_df.iterrows()
    ]

    if conn is not None:
        with conn.cursor() as cur:
            cur.executemany(upsert_sql, rows)
        conn.commit()
    else:
        with get_db_connection() as owned_conn:
            with owned_conn.cursor() as cur:
                cur.executemany(upsert_sql, rows)
            owned_conn.commit()

    return len(rows)
