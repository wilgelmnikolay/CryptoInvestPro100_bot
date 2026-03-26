"""ML модель для прогноза направления цены."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


@dataclass
class ModelMetrics:
    accuracy: float
    precision: float
    recall: float


class PriceDirectionModel:
    """Классификатор направления следующей свечи (up/down)."""

    feature_cols = [
        "open",
        "high",
        "low",
        "close",
        "volume",
        "sma_20",
        "ema_20",
        "rsi_14",
        "macd",
        "macd_signal",
        "macd_hist",
        "bb_mid",
        "bb_upper",
        "bb_lower",
        "bb_width",
        "vol_sma_20",
        "vol_ratio",
    ]

    def __init__(self, random_state: int = 42):
        self.pipeline = Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                (
                    "model",
                    RandomForestClassifier(
                        n_estimators=300,
                        max_depth=8,
                        min_samples_leaf=5,
                        random_state=random_state,
                        n_jobs=-1,
                    ),
                ),
            ]
        )

    @staticmethod
    def prepare_dataset(df: pd.DataFrame) -> pd.DataFrame:
        """Создает целевую переменную: 1 если следующая цена close выше текущей."""
        out = df.copy()
        out["target"] = (out["close"].shift(-1) > out["close"]).astype(int)
        out = out.dropna().reset_index(drop=True)
        return out

    def split_train_test(
        self,
        data: pd.DataFrame,
        train_size: float = 0.8,
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        split_idx = int(len(data) * train_size)
        train_df = data.iloc[:split_idx]
        test_df = data.iloc[split_idx:]

        x_train = train_df[self.feature_cols]
        y_train = train_df["target"]
        x_test = test_df[self.feature_cols]
        y_test = test_df["target"]
        return x_train, x_test, y_train, y_test

    def train(self, x_train: pd.DataFrame, y_train: pd.Series) -> None:
        self.pipeline.fit(x_train, y_train)

    def evaluate(self, x_test: pd.DataFrame, y_test: pd.Series) -> ModelMetrics:
        pred = self.pipeline.predict(x_test)
        return ModelMetrics(
            accuracy=accuracy_score(y_test, pred),
            precision=precision_score(y_test, pred, zero_division=0),
            recall=recall_score(y_test, pred, zero_division=0),
        )

    def predict_proba(self, x: pd.DataFrame) -> np.ndarray:
        return self.pipeline.predict_proba(x)
