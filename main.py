"""Точка входа: backtest и live-режим сигналов."""
from __future__ import annotations

import argparse
import asyncio
import logging

import pandas as pd

from config import config
from data_loader import BybitDataLoader
from indicators import add_indicators
from model import PriceDirectionModel
from strategy import RiskConfig, SignalStrategy

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("bybit-bot")


def build_strategy() -> SignalStrategy:
    risk = RiskConfig(
        deposit_usdt=config.deposit_usdt,
        position_size_pct=config.position_size_pct,
        stop_loss_pct=config.stop_loss_pct,
        take_profit_pct=config.take_profit_pct,
        max_daily_loss_pct=config.max_daily_loss_pct,
    )
    return SignalStrategy(confidence_threshold=config.confidence_threshold, risk=risk)


def train_model(loader: BybitDataLoader, symbol: str, interval: str, limit: int):
    raw_df = loader.get_historical_ohlcv(
        symbol=symbol,
        interval=interval,
        limit=limit,
        category=config.category,
    )
    feat_df = add_indicators(raw_df).dropna().reset_index(drop=True)

    mdl = PriceDirectionModel(random_state=config.random_state)
    dataset = mdl.prepare_dataset(feat_df)
    x_train, x_test, y_train, y_test = mdl.split_train_test(dataset, train_size=config.train_size)

    mdl.train(x_train, y_train)
    metrics = mdl.evaluate(x_test, y_test)

    logger.info(
        "Model metrics | accuracy=%.4f precision=%.4f recall=%.4f",
        metrics.accuracy,
        metrics.precision,
        metrics.recall,
    )

    return mdl, dataset, x_test


def run_backtest(symbol: str, interval: str, limit: int) -> None:
    loader = BybitDataLoader(config)
    strategy = build_strategy()
    model, dataset, x_test = train_model(loader, symbol, interval, limit)

    test_df = dataset.iloc[-len(x_test) :].reset_index(drop=True)
    probs_up = pd.Series(model.predict_proba(x_test)[:, 1])
    signals = strategy.backtest_signals(test_df, probs_up)

    logger.info("Backtest completed. Generated %s signals", len(signals))
    logger.info("Last 5 signals:\n%s", signals.tail(5).to_string(index=False))

    if config.save_signals_csv:
        signals.to_csv(config.signals_csv_path, index=False)
        logger.info("Signals saved to %s", config.signals_csv_path)


async def run_live(symbol: str, interval: str, limit: int) -> None:
    loader = BybitDataLoader(config)
    strategy = build_strategy()
    model, dataset, _ = train_model(loader, symbol, interval, limit)

    logger.info("Live mode started (signals only, no real orders).")
    feature_buffer = dataset.tail(200).copy()

    async for ticker in loader.stream_ticker(symbol):
        last_price = float(ticker.get("lastPrice", 0.0) or 0.0)
        if last_price <= 0:
            continue

        last_row = feature_buffer.iloc[-1].copy()
        last_row["close"] = last_price
        last_row["high"] = max(last_row["high"], last_price)
        last_row["low"] = min(last_row["low"], last_price)

        simulated = pd.concat([feature_buffer, pd.DataFrame([last_row])], ignore_index=True)
        simulated = add_indicators(simulated).dropna().reset_index(drop=True)
        latest_features = simulated[PriceDirectionModel.feature_cols].tail(1)

        prob_up = float(model.predict_proba(latest_features)[0, 1])
        signal = strategy.generate_signal(prob_up, current_price=last_price)

        logger.info(
            "LIVE %s | price=%.2f signal=%s conf=%.3f qty=%.6f sl=%s tp=%s",
            symbol,
            last_price,
            signal["signal"],
            signal["confidence"],
            signal["qty"],
            f"{signal['stop_loss']:.2f}" if signal["stop_loss"] else "-",
            f"{signal['take_profit']:.2f}" if signal["take_profit"] else "-",
        )

        feature_buffer = simulated.tail(200).copy()


def parse_args():
    parser = argparse.ArgumentParser(description="Bybit Futures Analysis & Signal Bot")
    parser.add_argument("--mode", choices=["backtest", "live"], default="backtest")
    parser.add_argument("--symbol", default=config.symbol, help="Например BTCUSDT")
    parser.add_argument("--interval", default=config.interval, help="Bybit interval (1,5,15,60,240,D)")
    parser.add_argument("--limit", type=int, default=config.history_limit)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.mode == "backtest":
        run_backtest(symbol=args.symbol, interval=args.interval, limit=args.limit)
    else:
        asyncio.run(run_live(symbol=args.symbol, interval=args.interval, limit=args.limit))
