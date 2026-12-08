import html
import logging
import os
import re
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def build_main_menu() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Format Post", callback_data="mode_format"),
            InlineKeyboardButton("Make Hashtags", callback_data="mode_tags"),
        ],
        [
            InlineKeyboardButton("Text Stats", callback_data="mode_stats"),
            InlineKeyboardButton("Help", callback_data="mode_help"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def text_to_hashtags(text: str) -> str:
    words = re.findall(r"[A-Za-z0-9_]+", text.lower())
    unique_words = list(dict.fromkeys(w for w in words if len(w) > 2))[:10]
    if not unique_words:
        return "No valid keywords found to convert into hashtags."
    return " ".join(f"#{word}" for word in unique_words)


def format_channel_post(text: str) -> str:
    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    if not lines:
        return "Send some text to format."
    title = html.escape(lines[0])
    body = "\n".join(html.escape(line) for line in lines[1:])
    if body:
        return f"<b>{title}</b>\n\n{body}\n\n<i>— Shared via Creative Bot</i>"
    return f"<b>{title}</b>\n\n<i>— Shared via Creative Bot</i>"


def analyze_text(text: str) -> str:
    chars = len(text)
    words = len(text.split())
    lines = len(text.splitlines())
    return (
        f"Characters: {chars}\n"
        f"Words: {words}\n"
        f"Lines: {lines}"
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["mode"] = "format"
    await update.message.reply_text(
        "Welcome to Telegram Creative Bot!\n\n"
        "Choose a tool below, then send any text to process it.",
        reply_markup=build_main_menu(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Available commands:\n"
        "/start - Open the tool menu\n"
        "/help - Show usage instructions\n\n"
        "Select a mode from the menu and send your message."
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    mode_map = {
        "mode_format": ("format", "Mode set to: Channel Post Formatter. Send your text."),
        "mode_tags": ("tags", "Mode set to: Hashtag Generator. Send keywords or a sentence."),
        "mode_stats": ("stats", "Mode set to: Text Stats. Send any text to analyze."),
    }

    if query.data == "mode_help":
        await query.edit_message_text(
            "Select a mode, then send text:\n"
            "- Format Post: formats first line as bold title + body\n"
            "- Make Hashtags: extracts keywords as #hashtags\n"
            "- Text Stats: counts characters, words, and lines",
            reply_markup=build_main_menu(),
        )
        return

    mode, message = mode_map.get(query.data, ("format", "Send your text."))
    context.user_data["mode"] = mode
    await query.edit_message_text(message, reply_markup=build_main_menu())


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text or ""
    mode = context.user_data.get("mode", "format")

    if mode == "tags":
        await update.message.reply_text(text_to_hashtags(text))
    elif mode == "stats":
        await update.message.reply_text(analyze_text(text))
    else:
        await update.message.reply_text(
            format_channel_post(text),
            parse_mode=ParseMode.HTML,
        )


def main() -> None:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("BOT_TOKEN environment variable is not set.")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()