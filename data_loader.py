"""Загрузка данных с Bybit REST/WebSocket API."""
from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import AsyncGenerator

import pandas as pd
import requests
import websockets

from config import Config

logger = logging.getLogger(__name__)


class BybitDataLoader:
    """Класс для получения исторических и потоковых рыночных данных."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

    def _request_with_retries(self, path: str, params: dict, retries: int = 5) -> dict:
        """REST-запрос с обработкой временных ошибок и ограничений по rate limit."""
        url = f"{self.cfg.bybit_base_url}{path}"
        last_error: Exception | None = None

        for attempt in range(1, retries + 1):
            try:
                response = self.session.get(url, params=params, timeout=15)
                if response.status_code == 429:
                    sleep_s = min(2**attempt, 30)
                    logger.warning("Rate limit hit (%s). Sleep %ss", response.status_code, sleep_s)
                    time.sleep(sleep_s)
                    continue

                response.raise_for_status()
                payload = response.json()

                # Bybit V5: retCode == 0 для успешного ответа
                if payload.get("retCode") != 0:
                    code = payload.get("retCode")
                    msg = payload.get("retMsg", "Unknown Bybit error")
                    raise RuntimeError(f"Bybit API error code={code}: {msg}")

                return payload
            except (requests.RequestException, ValueError, RuntimeError) as err:
                last_error = err
                sleep_s = min(2**attempt, 30)
                logger.warning("Request attempt %s/%s failed: %s", attempt, retries, err)
                time.sleep(sleep_s)

        raise RuntimeError(f"Bybit request failed after {retries} attempts: {last_error}")

    def get_historical_ohlcv(
        self,
        symbol: str,
        interval: str,
        limit: int,
        category: str = "linear",
    ) -> pd.DataFrame:
        """Загрузка исторических OHLCV с эндпоинта /v5/market/kline."""
        payload = self._request_with_retries(
            "/v5/market/kline",
            {
                "category": category,
                "symbol": symbol,
                "interval": interval,
                "limit": limit,
            },
        )

        rows = payload["result"]["list"]
        # Формат: [startTime, openPrice, highPrice, lowPrice, closePrice, volume, turnover]
        df = pd.DataFrame(
            rows,
            columns=["timestamp", "open", "high", "low", "close", "volume", "turnover"],
        )

        numeric_cols = ["open", "high", "low", "close", "volume", "turnover"]
        df[numeric_cols] = df[numeric_cols].astype(float)
        df["timestamp"] = pd.to_datetime(df["timestamp"].astype("int64"), unit="ms", utc=True)
        df = df.sort_values("timestamp").reset_index(drop=True)
        return df

    async def stream_ticker(self, symbol: str) -> AsyncGenerator[dict, None]:
        """Поток данных по тикеру через WebSocket Bybit.

        Возвращает словари с полями price, bid1Price, ask1Price, ts и т.д.
        """
        topic = f"tickers.{symbol}"
        subscribe_message = {"op": "subscribe", "args": [topic]}

        while True:
            try:
                async with websockets.connect(self.cfg.bybit_ws_url, ping_interval=20, ping_timeout=20) as ws:
                    await ws.send(json.dumps(subscribe_message))
                    logger.info("Subscribed to %s", topic)

                    async for msg in ws:
                        payload = json.loads(msg)
                        if payload.get("topic") != topic:
                            continue

                        data_list = payload.get("data", [])
                        if not data_list:
                            continue

                        yield data_list[0]
            except Exception as err:  # noqa: BLE001
                logger.warning("WS connection error: %s. Reconnect in 5s", err)
                await asyncio.sleep(5)
