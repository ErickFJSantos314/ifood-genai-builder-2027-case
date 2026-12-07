"""Executa o pipeline de ML sobre vw_dataset_ml e grava scores em ml_qualificacao."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.pipeline import (
    ScoringConfig,
    load_dataset_from_db,
    save_scores_to_db,
    train_and_score,
)


DATA_DIR = ROOT_DIR / "data"
MODELS_DIR = ROOT_DIR / "models"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Treina HistGradientBoostingClassifier e popula ml_qualificacao no Cloud SQL."
    )
    parser.add_argument("--threshold-1a-leva", type=float, default=70.0)
    parser.add_argument("--threshold-levas-seguintes", type=float, default=45.0)
    parser.add_argument("--incluir-expansao-1a-leva", action="store_true")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    print("1/4 Carregando vw_dataset_ml do Cloud SQL...")
    df = load_dataset_from_db()
    dataset_csv = DATA_DIR / "vw_dataset_ml.csv"
    df.to_csv(dataset_csv, index=False, encoding="utf-8")
    print(f"    -> {len(df)} restaurantes carregados e salvos em {dataset_csv.name}")

    config = ScoringConfig(
        threshold_1a_leva=args.threshold_1a_leva,
        threshold_levas_seguintes=args.threshold_levas_seguintes,
        incluir_expansao_na_1a_leva=args.incluir_expansao_1a_leva,
    )

    print("2/4 Treinando HistGradientBoostingClassifier vs RandomForestClassifier (5-fold CV)...")
    model, metrics, scored_df, importances_df = train_and_score(df, config=config)

    print("    -> Métricas 5-fold CV:")
    for model_name, vals in metrics["cv_5fold"].items():
        print(
            f"       * {model_name}: ROC-AUC={vals['roc_auc']:.4f} | "
            f"PR-AUC={vals['average_precision']:.4f} | F1@0.5={vals['f1_at_0_5']:.4f} | "
            f"Brier={vals['brier_score']:.4f}"
        )

    print("3/4 Salvando artefatos locais (modelo, métricas, importâncias e CSV pontuado)...")
    model_path = MODELS_DIR / "hgb_fit_model.joblib"
    joblib.dump(model, model_path)

    metrics_path = MODELS_DIR / "model_metrics.json"
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    imp_path = MODELS_DIR / "permutation_importances.csv"
    importances_df.to_csv(imp_path, index=False, encoding="utf-8")

    scored_export = scored_df.copy()
    scored_export["fatores_explicativos"] = scored_export["fatores_explicativos"].apply(
        lambda x: json.dumps(x, ensure_ascii=False)
    )
    scored_csv = DATA_DIR / "ml_qualificacao_scored.csv"
    scored_export.to_csv(scored_csv, index=False, encoding="utf-8")

    print("4/4 Gravando scores, faixas e fatores explicativos em ml_qualificacao (Cloud SQL)...")
    n_upserted = save_scores_to_db(scored_df)
    print(f"    -> {n_upserted} linhas gravadas/atualizadas em ml_qualificacao.")

    print("\nResumo das faixas de prioridade:")
    for faixa, count in sorted(metrics["faixa_prioridade_counts"].items()):
        print(f" - {faixa}: {count}")


if __name__ == "__main__":
    main()
