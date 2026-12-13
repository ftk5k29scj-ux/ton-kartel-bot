import os
from pathlib import Path

import telebot
from telebot import types

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID_RAW = os.getenv("ADMIN_ID")

if not BOT_TOKEN:
    raise RuntimeError("Не задана переменная BOT_TOKEN в Railway Variables")

if not ADMIN_ID_RAW:
    raise RuntimeError("Не задана переменная ADMIN_ID в Railway Variables")

try:
    ADMIN_ID = int(ADMIN_ID_RAW)
except ValueError:
    raise RuntimeError("ADMIN_ID должен быть числовым Telegram ID")

bot = telebot.TeleBot(BOT_TOKEN)

# Цены в рублях
PACKAGES = {
    50: 65,
    75: 97,
    100: 130,
    150: 194,
    250: 323,
    350: 452,
    500: 646,
    750: 969,
    1000: 1292,
    1500: 1938,
    2500: 3229,
    5000: 6458,
    10000: 12916,
}

PHOTO_PATH = Path(__file__).with_name("IMG_2996.jpeg")

# Храним пользователей, которые сейчас вводят своё количество
waiting_for_amount = set()

def make_start_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)

    buttons = [
        types.InlineKeyboardButton(
            text=f"⭐ {amount} звёзд • {price}₽",
            callback_data=f"buy:{amount}"
        )
        for amount, price in PACKAGES.items()
    ]

    keyboard.add(@id58222140 (*buttons))
    keyboard.add(
        types.InlineKeyboardButton(
            text="🖊️ Укажите своё количество",
            callback_data="custom_amount"
        )
    )
    return keyboard

START_CAPTION = (
    "💫 Выберите пакет ниже или укажите своё количество:\n\n"
    "📌 Минимальная сумма покупки — 50 звёзд"
)

@bot.message_handler(commands=["start"])
def start(message):
    waiting_for_amount.discard(message.from_user.id)
    keyboard = make_start_keyboard()

    if PHOTO_PATH.is_file():
        with PHOTO_PATH.open("rb") as photo:
            bot.send_photo(
                message.chat.id,
                photo,
                caption=START_CAPTION,
                reply_markup=keyboard
            )
    else:
        bot.send_message(
            message.chat.id,
            START_CAPTION + "\n\n⚠️ Фото не найдено. Проверьте файл IMG_2996.jpeg в GitHub.",
            reply_markup=keyboard
        )

@bot.message_handler(commands=["help"])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "Если возникли сложности, напишите в поддержку: @tonkartel"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("buy:"))
def buy_package(call):
    try:
        amount = int(call.data.split(":", 1)[1])
        price = PACKAGES[amount]
    except (ValueError, KeyError):
        bot.answer_callback_query(call.id, "Не удалось определить пакет.")
        return

    user = call.from_user
    username = f"@{user.username}" if user.username else "не указан"

    bot.send_message(
        ADMIN_ID,
        "🛒 Новая заявка TON KARTEL\n\n"
        f"Пакет: {amount} звёзд\n"
        f"Стоимость: {price}₽\n"
        f"Покупатель: {username}\n"
        f"Telegram ID: {user.id}"
    )

    bot.answer_callback_query(call.id, "Заявка отправлена!")
    bot.send_message(
        call.message.chat.id,
        f"✅ Заявка на {amount} звёзд за {price}₽ отправлена.\n"
        "Для завершения заказа дождитесь сообщения от поддержки @tonkartel."
    )

@bot.callback_query_handler(func=lambda call: call.data == "custom_amount")
def ask_custom_amount(call):
    waiting_for_amount.add(call.from_user.id)
    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        "✏️ Введите количество звёзд (минимум 50):"
    )

@bot.message_handler(
    func=lambda message: message.from_user.id in waiting_for_amount,
    content_types=["text"]
)
def custom_amount(message):
    user_id = message.from_user.id
    raw_amount = message.text.strip().replace(" ", "")

    try:
        amount = int(raw_amount)
    except ValueError:
        bot.send_message(message.chat.id, "Введите количество целым числом.")
        return

    if amount < 50:
        bot.send_message(message.chat.id, "Минимальная сумма — 50 звёзд. Попробуйте ещё раз.")
        return

    waiting_for_amount.discard(user_id)
    user = message.from_user
username = f"@{user.username}" if user.username else "не указан"

    bot.send_message(
        ADMIN_ID,
        "🛒 Новая заявка TON KARTEL\n\n"
        f"Количество: {amount} звёзд\n"
        "Стоимость: уточняется администратором\n"
        f"Покупатель: {username}\n"
        f"Telegram ID: {user.id}"
    )

    bot.send_message(
        message.chat.id,
        f"✅ Заявка на {amount} звёзд отправлена.\n"
        "Стоимость подтвердит поддержка @tonkartel."
    )

if __name__ == "__main__":
    print("TON KARTEL bot is running")
    bot.infinity_polling(
        skip_pending=True,
        timeout=30,
        long_polling_timeout=30
    )
