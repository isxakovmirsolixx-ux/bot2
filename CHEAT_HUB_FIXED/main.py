import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

import database as db
from admin import router as admin_router, is_admin
from translations import TEXT

load_dotenv()

DEFAULT_TOKEN = "9238884166:AAGO5bHj1PD0DdtGN02QupNAnP-T-B9wVyY"
TOKEN = (os.getenv("BOT_TOKEN") or DEFAULT_TOKEN).strip()

logging.basicConfig(level=logging.INFO)
dp = Dispatcher()
dp.include_router(admin_router)

# Раскладка каталога как на 2-й картинке: широкие кнопки в ряд / сетка
GAMES = ["roblox_pc", "minecraft", "roblox_android", "cs16", "cs2"]
GAME_NAMES = {
    "roblox_pc": {"ru": "🎮 Roblox ПК", "en": "🎮 Roblox PC", "kz": "🎮 Roblox ДБ"},
    "minecraft": {"ru": "⛏️ Minecraft ПК", "en": "⛏️ Minecraft PC", "kz": "⛏️ Minecraft ДБ"},
    "roblox_android": {"ru": "📱 Roblox Android", "en": "📱 Roblox Android", "kz": "📱 Roblox Android"},
    "cs16": {"ru": "🔫 CS 1.6", "en": "🔫 CS 1.6", "kz": "🔫 CS 1.6"},
    "cs2": {"ru": "🎯 CS2", "en": "🎯 CS2", "kz": "🎯 CS2"},
}
LANGS = {
    "ru": "🇷🇺 Русский",
    "en": "🇬🇧 English",
    "kz": "🇰🇿 Қазақша",
}

def tr(lang: str | None, key: str) -> str:
    safe_lang = lang if lang in TEXT else "ru"
    return TEXT[safe_lang].get(key, TEXT["ru"].get(key, key))

def language_keyboard(include_back: bool = False):
    kb = InlineKeyboardBuilder()
    for code, name in LANGS.items():
        kb.button(text=name, callback_data=f"lang:{code}")
    if include_back:
        kb.button(text=tr("ru", "back"), callback_data="home")
    kb.adjust(1)
    return kb.as_markup()

def main_menu(lang: str, user_id: int | None):
    kb = InlineKeyboardBuilder()
    kb.button(text=tr(lang, "catalog"), callback_data="catalog")
    kb.button(text=tr(lang, "favorites"), callback_data="favorites")
    kb.button(text=tr(lang, "language"), callback_data="language")
    if is_admin(user_id):
        kb.button(text="⚙️ Admin panel", callback_data="admin_home")
    kb.adjust(1)
    return kb.as_markup()

def games_menu(lang: str):
    # Стиль крупных кнопок в столбик / парные строки, как на 2-й картинке
    kb = InlineKeyboardBuilder()
    kb.button(text=GAME_NAMES["roblox_pc"][lang], callback_data="game:roblox_pc")
    kb.button(text=GAME_NAMES["minecraft"][lang], callback_data="game:minecraft")
    kb.button(text=GAME_NAMES["roblox_android"][lang], callback_data="game:roblox_android")
    kb.button(text=GAME_NAMES["cs16"][lang], callback_data="game:cs16")
    kb.button(text=GAME_NAMES["cs2"][lang], callback_data="game:cs2")
    kb.button(text=tr(lang, "back"), callback_data="home")
    kb.adjust(1, 1, 2, 1, 1)
    return kb.as_markup()

@dp.message(CommandStart())
async def start(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    payload = parts[1].strip() if len(parts) > 1 else ""
    ref_source = payload[4:] if payload.startswith("ref_") else None

    is_new = await db.add_user(message.from_user.id, message.from_user.username, ref_source)
    if is_new and ref_source:
        await db.count_referral(ref_source, message.from_user.id)

    lang = await db.get_language(message.from_user.id)
    if not lang:
        # Сначала пользователь ОБЯЗАТЕЛЬНО выбирает язык
        await message.answer(
            tr("ru", "choose_lang"),
            reply_markup=language_keyboard(include_back=False)
        )
        return

    await message.answer(
        tr(lang, "welcome") + "\n\n" + tr(lang, "safety_note"),
        reply_markup=main_menu(lang, message.from_user.id)
    )

@dp.message(Command("help"))
async def help_cmd(message: Message):
    lang = await db.get_language(message.from_user.id) or "ru"
    await message.answer(tr(lang, "help"))

@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery):
    lang = await db.get_language(call.from_user.id) or "ru"
    await call.message.edit_text(
        tr(lang, "welcome") + "\n\n" + tr(lang, "safety_note"),
        reply_markup=main_menu(lang, call.from_user.id)
    )
    await call.answer()

@dp.callback_query(F.data == "catalog")
async def catalog(call: CallbackQuery):
    lang = await db.get_language(call.from_user.id) or "ru"
    await call.message.edit_text(tr(lang, "choose_game"), reply_markup=games_menu(lang))
    await call.answer()

@dp.callback_query(F.data.startswith("game:"))
async def game_resources(call: CallbackQuery):
    lang = await db.get_language(call.from_user.id) or "ru"
    game = call.data.split(":", 1)[1]
    resources = await db.get_resources(game)
    kb = InlineKeyboardBuilder()
    lines = [f"<b>{GAME_NAMES.get(game, {}).get(lang, game)}</b>", ""]
    if not resources:
        lines.append(tr(lang, "empty"))
    for item in resources:
        lines.append(
            f"• <b>{item['title']}</b>\n"
            f"{item['description']}\n"
            f"<a href=\"{item['url']}\">{tr(lang, 'open_link')}</a>"
        )
        kb.button(text=f"⭐ {item['title'][:32]}", callback_data=f"fav:{item['id']}")
    kb.button(text=tr(lang, "back"), callback_data="catalog")
    kb.adjust(1)
    await call.message.edit_text(
        "\n\n".join(lines),
        reply_markup=kb.as_markup(),
        disable_web_page_preview=True
    )
    await call.answer()

@dp.callback_query(F.data.startswith("fav:"))
async def favorite(call: CallbackQuery):
    rid = int(call.data.split(":")[1])
    await db.toggle_favorite(call.from_user.id, rid)
    lang = await db.get_language(call.from_user.id) or "ru"
    await call.answer(tr(lang, "fav_saved"), show_alert=False)

@dp.callback_query(F.data == "favorites")
async def favorites(call: CallbackQuery):
    lang = await db.get_language(call.from_user.id) or "ru"
    items = await db.get_favorites(call.from_user.id)
    lines = [f"<b>{tr(lang, 'favorites')}</b>"]
    if not items:
        lines.append(tr(lang, "empty"))
    for item in items:
        lines.append(
            f"• <b>{item['title']}</b>\n"
            f"<a href=\"{item['url']}\">{tr(lang, 'open_link')}</a>"
        )
    kb = InlineKeyboardBuilder()
    kb.button(text=tr(lang, "back"), callback_data="home")
    await call.message.edit_text(
        "\n\n".join(lines),
        reply_markup=kb.as_markup(),
        disable_web_page_preview=True
    )
    await call.answer()

@dp.callback_query(F.data == "language")
async def language_menu(call: CallbackQuery):
    await call.message.edit_text(
        tr("ru", "choose_lang"),
        reply_markup=language_keyboard(include_back=True)
    )
    await call.answer()

@dp.callback_query(F.data.startswith("lang:"))
async def set_language_cb(call: CallbackQuery):
    lang = call.data.split(":", 1)[1]
    if lang not in LANGS:
        await call.answer()
        return
    await db.set_language(call.from_user.id, lang)
    await call.message.edit_text(
        tr(lang, "language_saved") + "\n\n" + tr(lang, "welcome") + "\n\n" + tr(lang, "safety_note"),
        reply_markup=main_menu(lang, call.from_user.id)
    )
    await call.answer()

async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing.")
    await db.init_db()
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
