
import logging
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

BYBIT_API_URL = "https://api.bybit.com/v2/public/tickers"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я криптобот. Напиши /btc или /top5.")

async def btc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = requests.get(BYBIT_API_URL).json()
    for item in data["result"]:
        if item["symbol"] == "BTCUSDT":
            price = item["last_price"]
            change = item["percent_change"]
            await update.message.reply_text(f"BTC/USDT: ${price} ({change}%)")
            return
    await update.message.reply_text("Не удалось получить цену BTC.")

async def top5(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = requests.get(BYBIT_API_URL).json()
    sorted_data = sorted(data["result"], key=lambda x: float(x["percent_change"]), reverse=True)[:5]
    message = "Топ-5 монет по росту:\n"
    for coin in sorted_data:
        message += f"{coin['symbol']}: {coin['last_price']} USD ({coin['percent_change']}%)\n"
    await update.message.reply_text(message)

if __name__ == '__main__':
    app = ApplicationBuilder().token("7220747956:AAE76bjGwfRumlYz1bp3P_dSe9mvEI4vj2Y").build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("btc", btc))
    app.add_handler(CommandHandler("top5", top5))

    app.run_polling()
