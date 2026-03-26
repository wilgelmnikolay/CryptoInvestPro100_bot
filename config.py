"""Конфигурация проекта.

Все параметры можно переопределить через переменные окружения или .env файл.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    # API
    bybit_api_key: str = os.getenv("BYBIT_API_KEY", "")
    bybit_api_secret: str = os.getenv("BYBIT_API_SECRET", "")
    bybit_base_url: str = os.getenv("BYBIT_BASE_URL", "https://api.bybit.com")
    bybit_ws_url: str = os.getenv("BYBIT_WS_URL", "wss://stream.bybit.com/v5/public/linear")

    # Данные
    symbol: str = os.getenv("SYMBOL", "BTCUSDT")
    category: str = os.getenv("CATEGORY", "linear")
    interval: str = os.getenv("INTERVAL", "60")
    history_limit: int = int(os.getenv("HISTORY_LIMIT", "1000"))

    # Модель
    train_size: float = float(os.getenv("TRAIN_SIZE", "0.8"))
    random_state: int = int(os.getenv("RANDOM_STATE", "42"))
    confidence_threshold: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.60"))

    # Риск-менеджмент
    deposit_usdt: float = float(os.getenv("DEPOSIT_USDT", "10000"))
    position_size_pct: float = float(os.getenv("POSITION_SIZE_PCT", "0.05"))
    stop_loss_pct: float = float(os.getenv("STOP_LOSS_PCT", "0.01"))
    take_profit_pct: float = float(os.getenv("TAKE_PROFIT_PCT", "0.02"))
    max_daily_loss_pct: float = float(os.getenv("MAX_DAILY_LOSS_PCT", "0.03"))

    # Сервис
    save_signals_csv: bool = os.getenv("SAVE_SIGNALS_CSV", "true").lower() == "true"
    signals_csv_path: str = os.getenv("SIGNALS_CSV_PATH", "signals.csv")


config = Config()
