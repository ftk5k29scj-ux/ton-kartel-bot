import os
import telebot
from telebot import types

# Railway Variables:
# BOT_TOKEN = token from @BotFather
# ADMIN_ID = your numeric Telegram user ID

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID_VALUE = os.getenv("ADMIN_ID")

if not BOT_TOKEN:
    raise RuntimeError("Не задана переменная BOT_TOKEN в Railway Variables.")

if not ADMIN_ID_VALUE or not ADMIN_ID_VALUE.isdigit():
    raise RuntimeError("Не задана корректная числовая переменная ADMIN_ID в Railway Variables.")

ADMIN_ID = int(ADMIN_ID_VALUE)
bot = telebot.TeleBot(BOT_TOKEN)

PACKAGES = {
    50: 72,
    75: 108,
    100: 145,
    150: 217,
    250: 350,
    350: 490,
    500: 700,
    750: 1050,
    1000: 1350,
    1500: 2025,
    2500: 3375,
    5000: 6750,
    10000: 13500,
}


def get_recipient(user):
    if user.username:
        return f"@{user.username}"
    return f"{user.first_name} (Telegram ID: {user.id})"


def build_packages_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton(
            f"{amount} ⭐ • {price}₽",
            callback_data=f"pack:{amount}"
        )
        for amount, price in PACKAGES.items()
    ]
    keyboard.add(*buttons)
    keyboard.add(
        types.InlineKeyboardButton(
            "✏️ Укажите своё количество",
            callback_data="custom"
        )
    )
    return keyboard


@bot.message_handler(commands=["start"])
def start(message):
    recipient = get_recipient(message.from_user)
    text = (
        f"Получатель: {recipient}\n\n"
        "💫 Выберите пакет ниже или введите своё количество:\n\n"
        "📌 Минимальная сумма покупки — от 50 звёзд"
    )
    bot.send_message(
        message.chat.id,
        text,
        reply_markup=build_packages_keyboard()
    )


@bot.message_handler(commands=["help"])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "Если возникли сложности, напишите нам: @tonkartel"
    )


def create_order(user, chat_id, amount, price_text):
    recipient = get_recipient(user)
    username = f"@{user.username}" if user.username else "нет username"

    admin_text = (
        "🛒 НОВАЯ ЗАЯВКА TON KARTEL\n\n"
        f"👤 Покупатель: {username}\n"
        f"🆔 Telegram ID: {user.id}\n"
        f"🎯 Получатель: {recipient}\n"
        f"⭐ Количество: {amount}\n"
        f"💰 Цена по прайсу: {price_text}\n\n"
        "Оплата и выдача пока обрабатываются вручную. "
        "Проверьте оплату самостоятельно перед выполнением заказа."
    )

    try:
        bot.send_message(ADMIN_ID, admin_text)
    except Exception:
        bot.send_message(
            chat_id,
            "Не удалось отправить заявку администратору. "
            "Пожалуйста, напишите @tonkartel."
        )
        return

    bot.send_message(
        chat_id,
        "✅ Заявка отправлена администратору!\n\n"
        "Ожидайте, пожалуйста, ответа от @tonkartel.\n"
        "Не отправляйте оплату, пока администратор не подтвердит способ и реквизиты."
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("pack:"))
def select_package(call):
    try:
        amount = int(call.data.split(":", 1)[1])
        price = PACKAGES[amount]
    except (ValueError, KeyError):
        bot.answer_callback_query(call.id, "Пакет не найден.")
        return

    bot.answer_callback_query(call.id)

    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton(
            "📩 Оставить заявку",
            callback_data=f"order:{amount}"
        )
    )

    bot.send_message(
        call.message.chat.id,
        f"⭐ Количество: {amount}\n"
        f"💰 Стоимость по прайсу: {price}₽\n\n"
        "Нажмите кнопку ниже, чтобы отправить заявку.",
        reply_markup=keyboard
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("order:"))
def submit_package_order(call):
    try:
        amount = int(call.data.split(":", 1)[1])
        price = PACKAGES[amount]
    except (ValueError, KeyError):
        bot.answer_callback_query(call.id, "Пакет не найден.")
        return

    bot.answer_callback_query(call.id, "Заявка отправляется…")
    create_order(
        user=call.from_user,
        chat_id=call.message.chat.id,
        amount=amount,
        price_text=f"{price}₽"
    )


@bot.callback_query_handler(func=lambda call: call.data == "custom")
def ask_custom_amount(call):
    bot.answer_callback_query(call.id)
    prompt = bot.send_message(
        call.message.chat.id,
        "✏️ Введите количество звёзд числом (минимум 50).\n"
        "Для отмены отправьте /cancel."
    )
    bot.register_next_step_handler(prompt, handle_custom_amount)


@bot.message_handler(commands=["cancel"])
def cancel(message):
    bot.send_message(message.chat.id, "Ввод количества отменён.")


def handle_custom_amount(message):
    if not message.text:
        prompt = bot.send_message(message.chat.id, "Введите количество цифрами.")
        bot.register_next_step_handler(prompt, handle_custom_amount)
        return

    value = message.text.strip()

    if value.startswith("/") and value.lower() == "/cancel":
        cancel(message)
        return

    if not value.isdigit():
        prompt = bot.send_message(
            message.chat.id,
            "❌ Нужно ввести целое число. Попробуйте ещё раз или отправьте /cancel."
        )
        bot.register_next_step_handler(prompt, handle_custom_amount)
        return

    amount = int(value)
    if amount < 50:
        prompt = bot.send_message(
            message.chat.id,
            "❌ Минимальная сумма — 50 звёзд. Введите число ещё раз или /cancel."
        )
        bot.register_next_step_handler(prompt, handle_custom_amount)
        return

    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton(
            "📩 Оставить заявку",
            callback_data=f"customorder:{amount}"
        )
    )

    bot.send_message(
        message.chat.id,
        f"⭐ Количество: {amount}\n"
        "💰 Стоимость уточнит администратор.\n\n"
        "Нажмите кнопку ниже, чтобы отправить заявку.",
        reply_markup=keyboard
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("customorder:"))
def submit_custom_order(call):
    try:
        amount = int(call.data.split(":", 1)[1])
    except ValueError:
        bot.answer_callback_query(call.id, "Некорректное количество.")
        return

    if amount < 50:
        bot.answer_callback_query(call.id, "Минимум 50 звёзд.")
        return

    bot.answer_callback_query(call.id, "Заявка отправляется…")
    create_order(
        user=call.from_user,
        chat_id=call.message.chat.id,
        amount=amount,
        price_text="уточнить у администратора"
    )


if __name__ == "__main__":
    print("TON KARTEL bot is starting...")
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)
