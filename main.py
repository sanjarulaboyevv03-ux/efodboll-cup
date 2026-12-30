
import os
import json
import random
import re

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

import firebase_admin
from firebase_admin import credentials, db

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
DATABASE_URL = os.environ["FIREBASE_DATABASE_URL"]
SERVICE_ACCOUNT_JSON = os.environ["FIREBASE_SERVICE_ACCOUNT_JSON"]

cred = credentials.Certificate(json.loads(SERVICE_ACCOUNT_JSON))
firebase_admin.initialize_app(cred, {"databaseURL": DATABASE_URL})

ROOT = db.reference("tournament")


def get_data():
    return ROOT.get() or {
        "players": {},
        "matches": {},
        "tournament": {"status": "registration"}
    }


def username_of(user):
    return user.username or f"user{user.id}"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = [
        [InlineKeyboardButton("⚽ Turnirga qo‘shilish", callback_data="join")],
        [InlineKeyboardButton("👤 Mening raqibim", callback_data="my")],
        [InlineKeyboardButton(
            "🌐 Turnir setkasi",
            url="https://sanjarulaboyevv03-ux.github.io/efodboll-cup/"
        )]
    ]

    await update.message.reply_text(
        "🏆 EFOOTBALL CUP\n64 o‘yinchilik turnirga xush kelibsiz!",
        reply_markup=InlineKeyboardMarkup(kb)
    )


async def join_user(user, message):
    data = get_data()
    players = data.get("players", {})
    uid = str(user.id)

    if uid in players:
        await message.reply_text("Siz turnir ro‘yxatidasiz.")
        return

    if data.get("tournament", {}).get("status") != "registration":
        await message.reply_text("Ro‘yxatdan o‘tish yopilgan.")
        return

    if len(players) >= 64:
        await message.reply_text("64 ta joy to‘ldi.")
        return

    players[uid] = {
        "id": user.id,
        "username": username_of(user),
        "fullName": user.full_name,
        "joined": True
    }

    ROOT.child("players").set(players)

    await message.reply_text(
        f"✅ Ro‘yxatdan o‘tdingiz! Joy: {len(players)}/64"
    )


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    if q.data == "join":
        await join_user(q.from_user, q.message)

    elif q.data == "my":
        data = get_data()
        uid = str(q.from_user.id)

        found = [
            m for m in data.get("matches", {}).values()
            if uid in (
                str(m.get("player1Id")),
                str(m.get("player2Id"))
            )
        ]

        if not found:
            await q.message.reply_text(
                "Sizga hali raqib biriktirilmagan."
            )
        else:
            m = found[0]
            other = (
                m.get("player2Username")
                if str(m.get("player1Id")) == uid
                else m.get("player1Username")
            )

            await q.message.reply_text(
                f"Raqibingiz: @{other or 'noma’lum'}\n"
                "O‘yin tugagach, natija skrinshotini botga yuboring."
            )


async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = get_data()
    uid = str(user.id)

    match = next(
        (
            m for m in data.get("matches", {}).values()
            if uid in (
                str(m.get("player1Id")),
                str(m.get("player2Id"))
            ) and m.get("status") != "approved"
        ),
        None
    )

    if not match:
        await update.message.reply_text(
            "Sizda faol o‘yin topilmadi."
        )
        return

    file_id = update.message.photo[-1].file_id
    key = match["id"]

    ROOT.child(f"reports/{key}").set({
        "fromId": user.id,
        "fromUsername": username_of(user),
        "fileId": file_id,
        "status": "pending"
    })

    p1 = match["player1Username"]
    p2 = match["player2Username"]

    kb = [
        [
            InlineKeyboardButton(
                f"🏆 @{p1} g‘olib",
                callback_data=f"win:{key}:{match['player1Id']}"
            ),
            InlineKeyboardButton(
                f"🏆 @{p2} g‘olib",
                callback_data=f"win:{key}:{match['player2Id']}"
            )
        ],
        [
            InlineKeyboardButton(
                "❌ Rad etish",
                callback_data=f"reject:{key}"
            )
        ]
    ]

    await context.bot.send_photo(
        ADMIN_ID,
        file_id,
        caption=f"Yangi natija: @{p1} — @{p2}",
        reply_markup=InlineKeyboardMarkup(kb)
    )

    await update.message.reply_text(
        "📨 Skrinshot sudyaga yuborildi."
    )


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    data = get_data()
    players = data.get("players", {})

    if len(players) != 64:
        await update.message.reply_text(
            f"Hozir {len(players)}/64 o‘yinchi bor."
        )
        return

    if data.get("matches"):
        await update.message.reply_text(
            "Qur’a allaqachon tashlangan."
        )
        return

    ids = list(players.keys())
    random.SystemRandom().shuffle(ids)

    matches = {}

    for i in range(0, 64, 2):
        a, b = ids[i], ids[i + 1]
        number = i // 2 + 1
        mid = f"r1_m{number}"

        matches[mid] = {
            "id": mid,
            "round": 1,
            "number": number,
            "player1Id": int(a),
            "player2Id": int(b),
            "player1Username": players[a].get("username", a),
            "player2Username": players[b].get("username", b),
            "status": "waiting"
        }

    ROOT.child("matches").set(matches)
    ROOT.child("tournament").update({"status": "started"})

    await update.message.reply_text(
        "✅ Qur’a tashlandi: 32 ta juftlik."
    )


async def admin_decision(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query

    if q.from_user.id != ADMIN_ID:
        await q.answer("Faqat bosh admin.")
        return

    await q.answer()
    parts = q.data.split(":")
    action, key = parts[0], parts[1]

    data = get_data()
    match = data.get("matches", {}).get(key)

    if not match:
        await q.message.reply_text("O‘yin topilmadi.")
        return

    if action == "reject":
        ROOT.child(f"reports/{key}/status").set("rejected")
        await q.edit_message_caption(
            (q.message.caption or "") + "\n❌ Rad etildi."
        )
        return

    winner = int(parts[2])

    context.user_data["await_score_match"] = {
        "key": key,
        "winner": winner
    }

    await q.message.reply_text(
        "Hisobni yuboring. Masalan: 3-1"
    )


def create_next_round(data, round_no):
    matches = data.get("matches", {})

    current = sorted(
        [
            m for m in matches.values()
            if m.get("round") == round_no
        ],
        key=lambda x: x["number"]
    )

    if not current or any(
        m.get("status") != "approved" for m in current
    ):
        return

    winners = [str(m["winnerId"]) for m in current]
    players = data.get("players", {})
    next_round = round_no + 1

    for i in range(0, len(winners), 2):
        a, b = winners[i], winners[i + 1]
        pa, pb = players[a], players[b]

        mid = f"r{next_round}_m{i // 2 + 1}"

        matches[mid] = {
            "id": mid,
            "round": next_round,
            "number": i // 2 + 1,
            "player1Id": int(a),
            "player2Id": int(b),
            "player1Username": pa.get("username", a),
            "player2Username": pb.get("username", b),
            "status": "waiting"
        }

    ROOT.child("matches").set(matches)


async def admin_score(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    pending = context.user_data.get("await_score_match")

    if not pending:
        return

    raw = (update.message.text or "").strip().replace(" ", "")
    found = re.fullmatch(r"(\d+)[-:](\d+)", raw)

    if not found:
        await update.message.reply_text("Hisob formati: 3-1")
        return

    score1, score2 = map(int, found.groups())

    if score1 == score2:
        await update.message.reply_text("Durang bo‘lmasligi kerak.")
        return

    key = pending["key"]
    winner = pending["winner"]

    data = get_data()
    match = data.get("matches", {}).get(key)

    if not match:
        await update.message.reply_text("O‘yin topilmadi.")
        return

    score_winner = (
        match["player1Id"] if score1 > score2
        else match["player2Id"]
    )

    if score_winner != winner:
        await update.message.reply_text(
            "Hisob tanlangan g‘olibga mos emas."
        )
        return

    match["score1"] = score1
    match["score2"] = score2
    match["winnerId"] = winner
    match["winnerUsername"] = (
        match["player1Username"]
        if winner == match["player1Id"]
        else match["player2Username"]
    )
    match["status"] = "approved"

    ROOT.child(f"matches/{key}").set(match)
    ROOT.child(f"reports/{key}/status").set("approved")

    context.user_data.pop("await_score_match", None)

    if match["round"] == 6:
        ROOT.child("tournament").update({
            "status": "finished",
            "championId": winner,
            "championUsername": match["winnerUsername"]
        })
    else:
        create_next_round(get_data(), match["round"])

    await update.message.reply_text(
        f"✅ Natija tasdiqlandi: {score1}-{score2}"
    )


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("draw", admin_command))
    app.add_handler(
        CallbackQueryHandler(
            admin_decision,
            pattern=r"^(win|reject):"
        )
    )
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.PHOTO, photo))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, admin_score)
    )

    port = int(os.environ.get("PORT", "10000"))
    base_url = os.environ.get("RENDER_EXTERNAL_URL")

    if not base_url:
        raise RuntimeError("Render URL topilmadi")

    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path="telegram",
        webhook_url=f"{base_url.rstrip('/')}/telegram",
        secret_token=os.environ["WEBHOOK_SECRET"],
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
