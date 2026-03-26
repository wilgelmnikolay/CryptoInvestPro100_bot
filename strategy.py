"""Торговая стратегия и риск-менеджмент."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class RiskConfig:
    deposit_usdt: float
    position_size_pct: float
    stop_loss_pct: float
    take_profit_pct: float
    max_daily_loss_pct: float


class SignalStrategy:
    def __init__(self, confidence_threshold: float, risk: RiskConfig):
        self.confidence_threshold = confidence_threshold
        self.risk = risk

    def generate_signal(self, prob_up: float, current_price: float) -> dict:
        """Генерация LONG/SHORT/HOLD сигнала с параметрами риска."""
        prob_down = 1 - prob_up
        side = "HOLD"

        if prob_up >= self.confidence_threshold:
            side = "LONG"
        elif prob_down >= self.confidence_threshold:
            side = "SHORT"

        position_value = self.risk.deposit_usdt * self.risk.position_size_pct
        qty = position_value / current_price if current_price > 0 else 0.0

        stop_loss = None
        take_profit = None
        if side == "LONG":
            stop_loss = current_price * (1 - self.risk.stop_loss_pct)
            take_profit = current_price * (1 + self.risk.take_profit_pct)
        elif side == "SHORT":
            stop_loss = current_price * (1 + self.risk.stop_loss_pct)
            take_profit = current_price * (1 - self.risk.take_profit_pct)

        return {
            "signal": side,
            "confidence": max(prob_up, prob_down),
            "prob_up": prob_up,
            "qty": qty,
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "max_daily_loss_usdt": self.risk.deposit_usdt * self.risk.max_daily_loss_pct,
        }

    def backtest_signals(self, df: pd.DataFrame, probs_up: pd.Series) -> pd.DataFrame:
        """Сбор сигналов на историческом участке для анализа."""
        rows = []
        for idx, row in df.iterrows():
            signal = self.generate_signal(float(probs_up.iloc[idx]), float(row["close"]))
            rows.append(
                {
                    "timestamp": row["timestamp"],
                    "close": row["close"],
                    **signal,
                }
            )

        return pd.DataFrame(rows)
