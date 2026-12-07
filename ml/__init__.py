"""Módulo de Machine Learning para qualificação de restaurantes (iFood Comer Fora)."""

from ml.pipeline import (
    CATEGORICAL_FEATURES,
    GEO_EXCLUDED_FEATURES,
    LEAKAGE_FEATURES,
    NUMERIC_FEATURES,
    ScoringConfig,
    load_dataset_from_db,
    save_scores_to_db,
    train_and_score,
)

__all__ = [
    "CATEGORICAL_FEATURES",
    "GEO_EXCLUDED_FEATURES",
    "LEAKAGE_FEATURES",
    "NUMERIC_FEATURES",
    "ScoringConfig",
    "load_dataset_from_db",
    "save_scores_to_db",
    "train_and_score",
]
