import os
import requests
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

API = "https://apis.prexzyvilla.site/download/aio?url="

ADMIN_ID = 7804028677

# JOIN FORCE GROUP
CHANNEL = "@CodeNestup"

users = set()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user
    user_id = user.id
    users.add(user_id)

    photos = await context.bot.get_user_profile_photos(user_id)

    profile = None
    if photos.total_count > 0:
        profile = photos.photos[0][-1].file_id

    text = f"""
👤 Name : {user.first_name}

🆔 User ID : {user.id}

🔗 Username : @{user.username if user.username else "None"}
"""

    keyboard = [
        [InlineKeyboardButton("📢 Join Group", url=f"https://t.me/{CHANNEL.replace('@','')}")],
        [InlineKeyboardButton("✅ Verify", callback_data="verify")]
    ]

    if profile:
        await update.message.reply_photo(
            photo=profile,
            caption=text + "\n⚠️ First join the group then click verify",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await update.message.reply_text(
            text + "\n⚠️ First join the group then click verify",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def verify(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    user_id = query.from_user.id

    member = await context.bot.get_chat_member(CHANNEL, user_id)

    if member.status in ["member", "administrator", "creator"]:

        keyboard = [
            ["📥 Download Video"]
        ]

        if user_id == ADMIN_ID:
            keyboard.append(["👥 User Count", "📢 Broadcast"])

        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

        await query.message.reply_text(
            "👋 Welcome to Advanced Video Downloader Bot\n\n"
            "Send any video link or press Download button.",
            reply_markup=reply_markup
        )

        await query.answer("Verified Successfully")

    else:
        await query.answer("❌ You must join the group first", show_alert=True)


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id
    text = update.message.text

    users.add(user_id)

    if text == "📥 Download Video":
        context.user_data["wait_link"] = True
        await update.message.reply_text("📎 Send Video Link")
        return

    if text == "👥 User Count" and user_id == ADMIN_ID:
        await update.message.reply_text(f"👥 Total Users: {len(users)}")
        return

    if text == "📢 Broadcast" and user_id == ADMIN_ID:
        context.user_data["broadcast"] = True
        await update.message.reply_text("📢 Send message to broadcast")
        return

    if context.user_data.get("broadcast") and user_id == ADMIN_ID:

        success = 0

        for user in users:
            try:
                await context.bot.send_message(user, text)
                success += 1
            except:
                pass

        await update.message.reply_text(f"✅ Broadcast sent to {success} users")

        context.user_data["broadcast"] = False
        return

    if context.user_data.get("wait_link"):
        await download_video(update, context)
        return


async def download_video(update: Update, context: ContextTypes.DEFAULT_TYPE):

    url = update.message.text

    msg = await update.message.reply_text("⏳ Fetching video...")

    try:

        r = requests.get(API + url)
        data = r.json()

        medias = data["medias"]

        video_url = None

        for m in medias:
            if m["type"] == "video":
                video_url = m["url"]
                break

        if not video_url:
            await msg.edit_text("❌ Video not found")
            return

        await update.message.reply_video(video_url)

        await msg.delete()

    except Exception as e:
        await msg.edit_text(f"❌ Error: {e}")

    context.user_data["wait_link"] = False


app = ApplicationBuilder().token(BOT_TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(verify, pattern="verify"))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))

print("Bot Running...")

app.run_polling()