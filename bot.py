import os, json, random, asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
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
    return ROOT.get() or {"players": {}, "matches": {}, "tournament": {"status":"registration"}}

def username_of(user):
    return user.username or f"user{user.id}"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = [[InlineKeyboardButton("⚽ Turnirga qo‘shilish", callback_data="join")],
          [InlineKeyboardButton("👤 Mening raqibim", callback_data="my")],
          [InlineKeyboardButton("🌐 Turnir setkasi", url=os.getenv("SITE_URL","https://YOUR_GITHUB_NAME.github.io/efootball-cup/"))]]
    await update.message.reply_text("🏆 EFOOTBALL CUP\\n64 o‘yinchilik turnirga xush kelibsiz!", reply_markup=InlineKeyboardMarkup(kb))

async def join_user(user, message):
    data=get_data(); players=data.get("players",{})
    uid=str(user.id)
    if uid in players:
        await message.reply_text("Siz turnir ro‘yxatidasiz.")
        return
    if data.get("tournament",{}).get("status") != "registration":
        await message.reply_text("Ro‘yxatdan o‘tish yopilgan.")
        return
    if len(players)>=64:
        await message.reply_text("64 ta joy to‘ldi.")
        return
    players[uid]={"id":user.id,"username":username_of(user),"joined":True}
    ROOT.child("players").set(players)
    await message.reply_text(f"✅ Ro‘yxatdan o‘tdingiz: @{username_of(user)}. Joy: {len(players)}/64")

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query; await q.answer()
    if q.data=="join":
        await join_user(q.from_user,q.message)
    elif q.data=="my":
        data=get_data(); uid=str(q.from_user.id)
        found=[m for m in data.get("matches",{}).values() if uid in (str(m.get("player1Id")),str(m.get("player2Id")))]
        if not found: await q.message.reply_text("Sizga hali raqib biriktirilmagan.")
        else:
            m=found[0]; other=m.get("player2Username") if str(m.get("player1Id"))==uid else m.get("player1Username")
            await q.message.reply_text(f"Raqibingiz: @{other or 'hali aniqlanmagan'}\\nO‘yin tugagach, natija skrinshotini shu botga yuboring.")

async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user=update.effective_user; data=get_data(); uid=str(user.id)
    match=next((m for m in data.get("matches",{}).values() if uid in (str(m.get("player1Id")),str(m.get("player2Id"))) and m.get("status")!="approved"),None)
    if not match:
        await update.message.reply_text("Sizda natija yuborish mumkin bo‘lgan faol o‘yin topilmadi.")
        return
    file=await update.message.photo[-1].get_file()
    file_id=file.file_id
    key=match["id"]
    ROOT.child(f"reports/{key}").set({"fromId":user.id,"fromUsername":username_of(user),"fileId":file_id,"caption":update.message.caption or "","status":"pending"})
    p1=match.get("player1Username",""); p2=match.get("player2Username","")
    kb=[[InlineKeyboardButton(f"🏆 @{p1} g‘olib",callback_data=f"win:{key}:{match['player1Id']}"),
         InlineKeyboardButton(f"🏆 @{p2} g‘olib",callback_data=f"win:{key}:{match['player2Id']}")],
        [InlineKeyboardButton("❌ Rad etish",callback_data=f"reject:{key}")]]
    await context.bot.send_photo(ADMIN_ID,file_id,caption=f"Yangi natija skrinshoti\\nO‘yin: @{p1} — @{p2}\\nYubordi: @{username_of(user)}\\nIzoh: {update.message.caption or 'yo‘q'}",reply_markup=InlineKeyboardMarkup(kb))
    await update.message.reply_text("📨 Skrinshot sudyaga yuborildi. Tasdiqlanishini kuting.")

def create_next_round(data, round_no):
    matches=data.get("matches",{})
    current=sorted([m for m in matches.values() if m.get("round")==round_no],key=lambda x:x["number"])
    if not current or any(m.get("status")!="approved" for m in current): return
    winners=[m["winnerId"] for m in current]
    players=data.get("players",{})
    next_round=round_no+1
    for i in range(0,len(winners),2):
        a,b=str(winners[i]),str(winners[i+1])
        pa,pb=players[a],players[b]
        mid=f"r{next_round}_m{i//2+1}"
        matches[mid]={"id":mid,"round":next_round,"number":i//2+1,"player1Id":int(a),"player2Id":int(b),
          "player1Username":pa["username"],"player2Username":pb["username"],"status":"waiting"}
    data["matches"]=matches
    ROOT.child("matches").set(matches)
    if next_round==7:
        data.setdefault("tournament",{})["status"]="finished"
    ROOT.child("tournament").update(data.get("tournament",{}))

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id!=ADMIN_ID: return
    data=get_data(); players=data.get("players",{})
    if len(players)!=64:
        await update.message.reply_text(f"Hozir {len(players)}/64 o‘yinchi bor. Qur’a uchun 64 ta kerak.")
        return
    if data.get("matches"):
        await update.message.reply_text("Qur’a allaqachon tashlangan.")
        return
    ids=list(players.keys()); random.SystemRandom().shuffle(ids)
    matches={}
    for i in range(0,64,2):
        a,b=ids[i],ids[i+1]; n=i//2+1; mid=f"r1_m{n}"
        matches[mid]={"id":mid,"round":1,"number":n,"player1Id":int(a),"player2Id":int(b),
          "player1Username":players[a]["username"],"player2Username":players[b]["username"],"status":"waiting"}
    ROOT.child("matches").set(matches)
    ROOT.child("tournament").update({"status":"started"})
    for m in matches.values():
        for pid in (m["player1Id"],m["player2Id"]):
            try: await context.bot.send_message(pid,f"🎲 Qur’a natijasi! Raqibingiz: @{m['player2Username'] if pid==m['player1Id'] else m['player1Username']}\\nO‘yin tugagach, skrinshotni botga yuboring.")
            except Exception: pass
    await update.message.reply_text("✅ Qur’a tashlandi: 32 ta juftlik.")

async def admin_decision(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query
    if q.from_user.id!=ADMIN_ID:
        await q.answer("Faqat bosh admin.")
        return
    await q.answer()
    parts=q.data.split(":"); action,key=parts[0],parts[1]
    data=get_data(); m=data.get("matches",{}).get(key)
    if not m:
        await q.message.reply_text("O‘yin topilmadi."); return
    if action=="reject":
        ROOT.child(f"reports/{key}/status").set("rejected")
        await q.edit_message_caption((q.message.caption or "")+"\\n\\n❌ Rad etildi.")
        return
    winner=int(parts[2])
    context.user_data["await_score_match"]={"key":key,"winner":winner}
    await q.message.reply_text(
        f"Tanlangan g‘olib: @{m['player1Username'] if winner==m['player1Id'] else m['player2Username']}\\n"
        "Endi hisobni yuboring. Format: 3-1 (1-o‘yinchi hisobi - 2-o‘yinchi hisobi)."
    )

async def admin_score(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    pending=context.user_data.get("await_score_match")
    if not pending:
        return
    raw=(update.message.text or "").strip().replace(" ","")
    import re
    found=re.fullmatch(r"(\\d+)[-:](\\d+)",raw)
    if not found:
        await update.message.reply_text("Hisob formati noto‘g‘ri. Masalan: 3-1")
        return
    score1,score2=map(int,found.groups())
    if score1==score2:
        await update.message.reply_text("Durang hisob bilan g‘olib aniqlanmaydi. To‘g‘ri hisobni yuboring.")
        return
    key=pending["key"]; winner=pending["winner"]
    data=get_data(); m=data.get("matches",{}).get(key)
    if not m:
        context.user_data.pop("await_score_match",None)
        await update.message.reply_text("O‘yin topilmadi.")
        return
    score_winner=m["player1Id"] if score1>score2 else m["player2Id"]
    if score_winner != winner:
        await update.message.reply_text("Siz tanlagan g‘olib hisobga mos kelmayapti. Hisobni tekshirib qayta yuboring.")
        return
    m["score1"]=score1; m["score2"]=score2
    m["winnerId"]=winner
    m["winnerUsername"]=m["player1Username"] if winner==m["player1Id"] else m["player2Username"]
    m["status"]="approved"
    ROOT.child(f"matches/{key}").set(m)
    ROOT.child(f"reports/{key}/status").set("approved")
    context.user_data.pop("await_score_match",None)
    if m["round"]==6:
        ROOT.child("tournament").update({"status":"finished","championId":winner,"championUsername":m["winnerUsername"]})
    else:
        create_next_round(get_data(),m["round"])
    await update.message.reply_text(f"✅ Natija tasdiqlandi: {score1}-{score2}. G‘olib: @{m['winnerUsername']}. Setka yangilandi.")

async def main():
    app=Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start",start))
    app.add_handler(CommandHandler("draw",admin_command))
    app.add_handler(CallbackQueryHandler(admin_decision,pattern=r"^(win|reject):"))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.PHOTO,photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,admin_score))
    await app.initialize(); await app.start(); await app.updater.start_polling()
    await asyncio.Event().wait()

if __name__=="__main__":
    asyncio.run(main())
