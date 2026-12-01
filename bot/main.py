import logging
import os
import sqlite3
import uuid
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    PreCheckoutQueryHandler,
    filters,
)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
SUPPORT_CONTACT = os.getenv("SUPPORT_CONTACT", "@wellness_support").strip()
COURSE_PRICE_STARS = int(os.getenv("COURSE_PRICE_STARS", "0") or "0")
COURSE_PDF_PATH = Path(os.getenv("COURSE_PDF_PATH", str(BASE_DIR / "course.pdf")))
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "wellness.sqlite3")))
TERMS_TEXT = os.getenv(
    "TERMS_TEXT",
    "Перед покупкой ознакомьтесь с условиями оферты и правилами возврата. "
    "Нажимая «Принимаю условия», вы подтверждаете, что прочитали условия покупки.",
)

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("wellness_bot")

PRODUCT_TITLE = "Похудение за неделю: минус 2–4 кг"
PRODUCT_DESCRIPTION = (
    "Цифровой курс Wellness: 7 коротких уроков, меню, рецепты, "
    "список покупок и трекер привычек. Материалы в PDF."
)
PAYLOAD_PREFIX = "wellness_course_v1"


def db():
    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        """CREATE TABLE IF NOT EXISTS customers (
            telegram_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS consents (
            telegram_id INTEGER PRIMARY KEY,
            accepted_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL,
            payload TEXT NOT NULL UNIQUE,
            currency TEXT NOT NULL,
            total_amount INTEGER NOT NULL,
            telegram_charge_id TEXT UNIQUE NOT NULL,
            provider_charge_id TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    connection.commit()
    return connection


def save_customer(user):
    with db() as connection:
        connection.execute(
            """INSERT INTO customers (telegram_id, username, first_name)
               VALUES (?, ?, ?)
               ON CONFLICT(telegram_id) DO UPDATE SET
               username=excluded.username, first_name=excluded.first_name""",
            (user.id, user.username or "", user.first_name or ""),
        )


def has_consent(telegram_id: int) -> bool:
    with db() as connection:
        row = connection.execute(
            "SELECT 1 FROM consents WHERE telegram_id = ?", (telegram_id,)
        ).fetchone()
    return row is not None


def accept_consent(telegram_id: int):
    with db() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO consents (telegram_id) VALUES (?)",
            (telegram_id,),
        )


def main_keyboard():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📘 О курсе", callback_data="course")],
            [InlineKeyboardButton("🧾 Программа и материалы", callback_data="program")],
            [InlineKeyboardButton("💳 Купить курс", callback_data="buy")],
            [InlineKeyboardButton("❓ Частые вопросы", callback_data="faq")],
        ]
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    save_customer(user)
    text = (
        f"Здравствуйте, {user.first_name or 'друг'}! 🌿\n\n"
        "Добро пожаловать в Wellness. Здесь можно узнать о курсе, "
        "посмотреть программу и приобрести материалы.\n\n"
        f"**{PRODUCT_TITLE}**\n"
        "Практическая программа с простыми рекомендациями по питанию "
        "и формированию привычек."
    )
    await update.effective_message.reply_text(
        text, reply_markup=main_keyboard(), parse_mode="Markdown"
    )


async def course_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        f"📘 **{PRODUCT_TITLE}**\n\n"
        "Курс помогает выстроить более понятный режим питания и повседневные "
        "привычки без экстремальных методов. Изменение веса индивидуально и "
        "не может быть гарантировано.\n\n"
        "Стоимость: **990 ₽ ориентировочно**. В Telegram цифровые материалы "
        "оплачиваются в Stars; окончательная сумма в Stars будет показана "
        "перед оплатой."
    )
    await update.effective_message.reply_text(
        text, parse_mode="Markdown", reply_markup=main_keyboard()
    )


async def program_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "В комплект входят:\n"
        "• 7 уроков по 10–15 минут в PDF-формате;\n"
        "• меню и простые рецепты;\n"
        "• список покупок;\n"
        "• трекер привычек;\n"
        "• памятка, что делать при пропуске дня.\n\n"
        "Материалы будут отправлены сюда автоматически после подтверждения оплаты."
    )


async def faq_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "❓ **Частые вопросы**\n\n"
        "• **Как получить курс?** PDF-файл придёт в этот чат после успешной оплаты.\n"
        "• **Нужны ли специальные продукты?** В программе предусмотрены простые "
        "варианты блюд и список покупок.\n"
        "• **Будет ли результат одинаковым у всех?** Нет. Результаты зависят "
        "от индивидуальных особенностей; снижение веса не гарантируется.\n"
        f"• **Куда обратиться?** {SUPPORT_CONTACT}",
        parse_mode="Markdown",
    )


async def terms_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(TERMS_TEXT)


async def support_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        f"По вопросам покупки и доступа к материалам напишите: {SUPPORT_CONTACT}\n"
        "Укажите дату покупки и Telegram ID из команды /myid. "
        "Не отправляйте данные банковских карт."
    )


async def paysupport_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "Поддержка по платежам Wellness. Если возникла проблема с оплатой, "
        f"напишите {SUPPORT_CONTACT} и приложите скриншот чека Telegram "
        "(скройте личные и платёжные данные). Мы проверим заказ."
    )


async def myid_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        f"Ваш Telegram ID: {update.effective_user.id}"
    )


async def send_invoice(chat_id: int, context: ContextTypes.DEFAULT_TYPE, user_id: int):
    if COURSE_PRICE_STARS <= 0:
        await context.bot.send_message(
            chat_id,
            "Приём оплаты ещё настраивается. Мы сообщим, когда покупка станет доступна. "
            f"По вопросам: {SUPPORT_CONTACT}",
        )
        logger.warning("COURSE_PRICE_STARS is not configured; invoice disabled")
        return

    if not COURSE_PDF_PATH.is_file():
        await context.bot.send_message(
            chat_id,
            "Продажа временно приостановлена: материалы курса ещё загружаются. "
            "Пожалуйста, попробуйте позже.",
        )
        logger.error("Course PDF is missing: %s", COURSE_PDF_PATH)
        return

    payload = f"{PAYLOAD_PREFIX}:{user_id}:{uuid.uuid4().hex}"
    await context.bot.send_invoice(
        chat_id=chat_id,
        title="Курс Wellness",
        description=PRODUCT_DESCRIPTION[:255],
        payload=payload,
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice("Доступ к PDF-курсу", COURSE_PRICE_STARS)],
    )


async def buy_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    if not has_consent(user_id):
        keyboard = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("✅ Принимаю условия", callback_data="accept_terms")],
                [InlineKeyboardButton("↩️ Назад", callback_data="home")],
            ]
        )
        await query.message.reply_text(
            f"{TERMS_TEXT}\n\nПосле ознакомления подтвердите согласие, чтобы перейти к покупке.",
            reply_markup=keyboard,
        )
        return
    await send_invoice(query.message.chat_id, context, user_id)


async def accept_terms_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Согласие сохранено")
    accept_consent(query.from_user.id)
    await query.message.reply_text(
        "Спасибо! Теперь можно перейти к покупке курса.",
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("💳 Перейти к оплате", callback_data="buy")]]
        ),
    )


async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    action = query.data
    if action == "buy":
        await buy_callback(update, context)
        return
    if action == "accept_terms":
        await accept_terms_callback(update, context)
        return

    await query.answer()
    if action == "course":
        await query.message.reply_text(
            f"{PRODUCT_TITLE}\n\n{PRODUCT_DESCRIPTION}\n\n"
            "Ожидаемая цена — 990 ₽ в рублёвом эквиваленте. "
            "В Telegram оплата цифрового курса проводится в Stars."
        )
    elif action == "program":
        await program_text(update, context)
    elif action == "faq":
        await faq_text(update, context)
    elif action == "home":
        await query.message.reply_text("Главное меню:", reply_markup=main_keyboard())


async def precheckout_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    try:
        parts = query.invoice_payload.split(":")
        valid_payload = (
            len(parts) == 3
            and parts[0] == PAYLOAD_PREFIX
            and int(parts[1]) == query.from_user.id
        )
    except (ValueError, IndexError):
        valid_payload = False

    valid = (
        valid_payload
        and query.currency == "XTR"
        and COURSE_PRICE_STARS > 0
        and query.total_amount == COURSE_PRICE_STARS
        and COURSE_PDF_PATH.is_file()
        and has_consent(query.from_user.id)
    )
    if valid:
        await query.answer(ok=True)
    else:
        await query.answer(
            ok=False,
            error_message="Не удалось подтвердить заказ. Напишите в поддержку Wellness.",
        )


async def successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    payment = message.successful_payment
    user = update.effective_user

    try:
        with db() as connection:
            cursor = connection.execute(
                """INSERT OR IGNORE INTO orders
                   (telegram_id, payload, currency, total_amount,
                    telegram_charge_id, provider_charge_id)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    user.id,
                    payment.invoice_payload,
                    payment.currency,
                    payment.total_amount,
                    payment.telegram_payment_charge_id,
                    payment.provider_payment_charge_id or "",
                ),
            )
            if cursor.rowcount == 0:
                await message.reply_text("Этот платёж уже обработан. Если материалы не пришли, напишите в поддержку.")
                return
    except sqlite3.Error:
        logger.exception("Could not save paid order for Telegram user %s", user.id)
        await message.reply_text(
            "Оплата прошла, но возникла техническая задержка с выдачей. "
            f"Пожалуйста, напишите в поддержку: {SUPPORT_CONTACT}"
        )
        return

    try:
        with COURSE_PDF_PATH.open("rb") as pdf:
            await message.reply_document(
                document=pdf,
                filename="Wellness_course.pdf",
                caption=(
                    "🎉 Спасибо за покупку! Ваш курс Wellness во вложении.\n\n"
                    "Сохраните файл, чтобы он был под рукой. Если возникнут вопросы: "
                    f"{SUPPORT_CONTACT}"
                ),
            )
    except OSError:
        logger.exception("Payment received but PDF delivery failed")
        await message.reply_text(
            "Оплата успешно подтверждена. Сейчас не удалось прикрепить PDF. "
            f"Мы поможем получить материалы: {SUPPORT_CONTACT}"
        )

    if ADMIN_CHAT_ID:
        try:
            await context.bot.send_message(
                chat_id=int(ADMIN_CHAT_ID),
                text=(
                    "Новая оплата Wellness\n"
                    f"Покупатель: {user.full_name} (@{user.username or 'без username'})\n"
                    f"Telegram ID: {user.id}\n"
                    f"Сумма: {payment.total_amount} {payment.currency}\n"
                    f"Charge ID: {payment.telegram_payment_charge_id}"
                ),
            )
        except (ValueError, Exception):
            logger.exception("Could not notify admin about order")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.exception("Unhandled bot error", exc_info=context.error)


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Set BOT_TOKEN in bot/.env before starting the bot")

    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("course", course_text))
    application.add_handler(CommandHandler("terms", terms_command))
    application.add_handler(CommandHandler("support", support_command))
    application.add_handler(CommandHandler("paysupport", paysupport_command))
    application.add_handler(CommandHandler("myid", myid_command))
    application.add_handler(CallbackQueryHandler(callback_router))
    application.add_handler(PreCheckoutQueryHandler(precheckout_callback))
    application.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment))
    application.add_error_handler(error_handler)

    logger.info("Wellness Telegram bot is starting")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
