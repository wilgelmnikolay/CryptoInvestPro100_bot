# Bybit Futures Analysis & Prediction Bot (Python)

Бот для анализа и прогнозирования направления цены на фьючерсном рынке Bybit.

## Возможности
- Интеграция с **Bybit REST API (V5)** для исторических OHLCV.
- Интеграция с **Bybit WebSocket API (V5)** для live-потока тикера.
- Технические индикаторы:
  - RSI(14)
  - MACD(12,26,9)
  - EMA/SMA
  - Bollinger Bands
  - Признаки объема
- ML-модель: **RandomForestClassifier**.
- Нормализация признаков: **StandardScaler**.
- Сигналы:
  - LONG
  - SHORT
  - HOLD
- Порог уверенности модели (`CONFIDENCE_THRESHOLD`).
- Риск-менеджмент:
  - stop-loss
  - take-profit
  - размер позиции (% от депозита)
  - ограничение max daily loss
- Режимы:
  - Backtest на истории
  - Live (только сигналы, без реальных ордеров)
- Метрики качества: accuracy, precision, recall.
- Сохранение сигналов в CSV (опционально).

## Структура проекта
- `config.py` — настройки и env-переменные.
- `data_loader.py` — работа с Bybit REST/WebSocket.
- `indicators.py` — индикаторы.
- `model.py` — обучение/оценка модели.
- `strategy.py` — генерация сигналов + риск-менеджмент.
- `main.py` — CLI-точка входа (backtest/live).

## Установка
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
```

## Настройка
1. Скопируйте шаблон:
```bash
cp .env.example .env
```
2. Заполните `.env` при необходимости.

> Для публичных рыночных данных Bybit ключи не обязательны, но файл поддерживает их хранение.

## Запуск
### 1) Backtesting
```bash
python main.py --mode backtest --symbol BTCUSDT --interval 60 --limit 1000
```

Что делает:
- Загружает исторические свечи.
- Считает индикаторы.
- Обучает модель.
- Показывает `accuracy`, `precision`, `recall`.
- Генерирует сигналы на тестовой выборке.
- Сохраняет сигналы в CSV (если `SAVE_SIGNALS_CSV=true`).

### 2) Live-режим (без сделок)
```bash
python main.py --mode live --symbol BTCUSDT --interval 60 --limit 1000
```

Что делает:
- Обучает модель на истории.
- Подключается к WebSocket Bybit.
- Печатает live-сигналы в консоль.

## Пример вывода
```text
Model metrics | accuracy=0.62 precision=0.60 recall=0.65
LIVE BTCUSDT | price=63520.50 signal=LONG conf=0.71 qty=0.007872 sl=62885.29 tp=64790.91
```

## Важно
- Это образовательный пример и не финансовая рекомендация.
- В live-режиме бот **не отправляет ордера**.
- Перед реальной торговлей обязательно добавьте полноценный тест риск-сценариев и мониторинг.
