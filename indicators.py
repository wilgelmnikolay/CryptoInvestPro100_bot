"""Расчет технических индикаторов."""
from __future__ import annotations

import pandas as pd


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Добавляет RSI, MACD, EMA/SMA, Bollinger Bands и признаки объема."""
    out = df.copy()

    # SMA/EMA
    out["sma_20"] = out["close"].rolling(window=20).mean()
    out["ema_20"] = out["close"].ewm(span=20, adjust=False).mean()

    # RSI(14)
    delta = out["close"].diff()
    gain = delta.clip(lower=0).rolling(window=14).mean()
    loss = (-delta.clip(upper=0)).rolling(window=14).mean()
    rs = gain / loss.replace(0, 1e-9)
    out["rsi_14"] = 100 - (100 / (1 + rs))

    # MACD(12,26,9)
    ema_12 = out["close"].ewm(span=12, adjust=False).mean()
    ema_26 = out["close"].ewm(span=26, adjust=False).mean()
    out["macd"] = ema_12 - ema_26
    out["macd_signal"] = out["macd"].ewm(span=9, adjust=False).mean()
    out["macd_hist"] = out["macd"] - out["macd_signal"]

    # Bollinger Bands(20, 2)
    rolling_std = out["close"].rolling(window=20).std()
    out["bb_mid"] = out["sma_20"]
    out["bb_upper"] = out["bb_mid"] + 2 * rolling_std
    out["bb_lower"] = out["bb_mid"] - 2 * rolling_std
    out["bb_width"] = (out["bb_upper"] - out["bb_lower"]) / out["bb_mid"].replace(0, 1e-9)

    # Признаки объема
    out["vol_sma_20"] = out["volume"].rolling(20).mean()
    out["vol_ratio"] = out["volume"] / out["vol_sma_20"].replace(0, 1e-9)

    return out
