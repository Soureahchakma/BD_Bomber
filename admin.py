# admin.py
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes
from datetime import datetime
import asyncio
import json
import os

# ================ CONFIGURATION ================
MAIN_ADMIN_ID = 1919672730  # যে কাউকে রিমুভ করতে দেবেন না
# ================ CUSTOM EMOJI ================
CUSTOM_EMOJI = {
    "💀": "5370971163310693562",
    "⚠️": "6213182012031769286",
    "🔥": "6068817556938956484",
    "🎥": "6212863995473304174",
    "🎵": "5332757031096958807",
    "🍓": "6068628909090415033",
    "📲": "6068678180955232992",
    "🍒": "6068862933268438405",
    "🎯": "6068685778752380388",
    "💣": "6068867468753905889",
    "❌": "6068933649904967139",
    "✅": "6212845728977394533",
    "🛡": "6233021655677935260",
    "🔑": "5330115548900501467",
    "🌐": "6068816487492100842",
    "⚡": "6066849525614518693",
    "🔒": "5870704313440932932",
    "👻": "6068919901714652412",
    "👽": "5371018382181145040",
    "🖼": "5895654525787705071",
    "🤖": "6066861199335629380",
    "📡": "6066421171346220453",
    "🫶": "6233184726996229549",
    "☣️": "6068651530683162029",
    "☢️": "6066511692076949747",
    "⛧": "6068997640622710558",
    "⭐": "6230884510016216671",
    "👑": "6210615958050971849",
    "👑👑": "6210598417404534865",
    "💎": "6230898013393396414",
    "💰": "6066790126216814198",
    "📊": "6068925614021156935",
    "🔗": "6233297242254482467",
    "📱": "5407025283456835913",
    "📝": "6068897636604191602",
    "🔄": "6233525120334306978",
    "🥳": "6068792736322952705",
    "🚀": "6068764024466579010",
    "⏳": "6068683476649911076",
    "🚫": "6231208230291249701",
    "🔱": "6069011470417402710",
    "📢": "6068643877051440205",
    "📤": "6069037893056208851",
    "⚖️": "6069150696077270927",
    "👥": "5372926953978341366",
    "📨": "6066735296664315449",
    "🏢": "5264733042710181045",
    "📚": "5373098009640836781",
    "🎬": "5375464961822695044",
    "💊": "6068985472980360298",
    "🔢": "6068680663446330552",
    "🤨": "6066400705827052816",
    "😔": "6068784704734109670",
    "🏷": "6069076479042395698",
    "💗": "5389078268689265131",
    "🔧": "6068714447659080664",
    "🕐": "6069092224392502975",
    "🔔": "6210630466450498145"
}

def emoji(emoji_char):
    if emoji_char in CUSTOM_EMOJI:
        return f'<tg-emoji emoji-id="{CUSTOM_EMOJI[emoji_char]}">{emoji_char}</tg-emoji>'
    return emoji_char

# গ্লোবাল ভেরিয়েবল
awaiting_broadcast = {}
awaiting_ban = {}
awaiting_unban = {}
awaiting_promote = {}
awaiting_limit_promote = {}
awaiting_reset_user = {}
awaiting_remove_admin = {}
awaiting_remove_limit = {}

# ================ অ্যাডমিন রিপ্লাই কিবোর্ড ================
def get_admin_reply_keyboard():
    admin_keyboard = [
        [
            KeyboardButton(f"BROADCAST", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["📢"]),
            KeyboardButton(f"STATS", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["📊"])
        ],
        [
            KeyboardButton(f"BAN USER", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["🚫"]),
            KeyboardButton(f"UNBAN USER", style="success", icon_custom_emoji_id=CUSTOM_EMOJI["✅"])
        ],
        [
            KeyboardButton(f"PROMOTE ADMIN", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["👑"]),
            KeyboardButton(f"REMOVE ADMIN", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["👑"])
        ],
        [
            KeyboardButton(f"ADMIN LIST", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["👥"]),
            KeyboardButton(f"USER LIMIT PROMOTE", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["💰"])
        ],
        [
            KeyboardButton(f"REMOVE LIMIT PROMOTE", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["💰"]),
            KeyboardButton(f"RESET USER LIMIT", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["🔄"])
        ],
        [
            KeyboardButton(f"ATTACK LOGS", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["🔧"]),
            KeyboardButton(f"TOTAL SMS STATS", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["🔑"])
        ],
        [
            KeyboardButton(f"CLOSE PANEL", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["❌"])
        ]
    ]
    return ReplyKeyboardMarkup(admin_keyboard, resize_keyboard=True)

def get_cancel_broadcast_keyboard():
    return ReplyKeyboardMarkup([
        [KeyboardButton(f"CANCEL BROADCAST", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["❌"])]
    ], resize_keyboard=True)

def get_back_to_admin_keyboard():
    return ReplyKeyboardMarkup([
        [KeyboardButton(f"BACK TO ADMIN", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["🔒"])]
    ], resize_keyboard=True)

# ================ অ্যাডমিন প্যানেল ================
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        await update.message.reply_text(f'{emoji("🔒")} ACCESS DENIED', parse_mode="HTML")
        return
    
    stats = db.get_stats()
    admin_text = (
        f'{emoji("👑")} <b>ADMIN CONTROL PANEL</b>\n\n'
        f'{emoji("📊")} <b>System Stats:</b>\n'
        f"├ {emoji('👥')} Total Users: {stats['total_users']}\n"
        f"├ {emoji('💣')} Total Attacks: {stats['total_attacks']}\n"
        f"├ {emoji('📨')} Total SMS: {stats['total_sms']}\n"
        f"└ {emoji('🚫')} Banned: {stats['banned_users']}"
    )
    await update.message.reply_text(admin_text, reply_markup=get_admin_reply_keyboard(), parse_mode="HTML")

# ================ REMOVE ADMIN ================
async def remove_admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    awaiting_remove_admin[chat_id] = True
    await update.message.reply_text(
        f'{emoji("👑")} <b>REMOVE ADMIN</b>\n\n'
        f'Send the User ID of the admin you want to remove:\n\n'
        f'<code>1919672730</code>\n\n'
        f'{emoji("⚠️")} <b>Warning:</b> You cannot remove yourself!\n\n'
        f'{emoji("❌")} <b>To cancel:</b> Click "BACK TO ADMIN" button',
        parse_mode="HTML",
        reply_markup=get_back_to_admin_keyboard()
    )

async def process_remove_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id not in awaiting_remove_admin or not awaiting_remove_admin.get(chat_id):
        return
    
    try:
        target_id = int(update.message.text.strip())
        
        # ✅ মেইন এডমিন চেক (প্রথম এডমিন যিনি সেটা)
        MAIN_ADMIN_ID = 1919672730  # আপনার মেইন এডমিন আইডি
        
        if target_id == MAIN_ADMIN_ID:
            await update.message.reply_text(
                f'{emoji("⚠️")} <b>Cannot Remove Main Admin!</b>\n\n'
                f'মেইন অ্যাডমিনকে রিমুভ করা সম্ভব নয়।\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
            del awaiting_remove_admin[chat_id]
            return
        
        if target_id == chat_id:
            await update.message.reply_text(
                f'{emoji("⚠️")} <b>You cannot remove yourself!</b>\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
        elif target_id not in ADMIN_IDS:
            await update.message.reply_text(
                f'{emoji("⚠️")} <b>User {target_id} is not an Admin!</b>\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
        else:
            ADMIN_IDS.remove(target_id)
            
            with open("admin_ids.json", "w") as f:
                json.dump(ADMIN_IDS, f)
            
            del awaiting_remove_admin[chat_id]
            
            await update.message.reply_text(
                f'{emoji("✅")} <b>User {target_id} has been REMOVED from ADMIN!</b>\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
            
            try:
                await context.bot.send_message(
                    target_id,
                    f'{emoji("😔")} <b>You are no longer an Admin!</b>\n\n'
                    f'আপনার অ্যাডমিন সুবিধা প্রত্যাহার করা হয়েছে।',
                    parse_mode="HTML"
                )
            except:
                pass
    except ValueError:
        await update.message.reply_text(
            f'{emoji("❌")} Invalid User ID! Please send a number.',
            parse_mode="HTML"
        )
        del awaiting_remove_admin[chat_id]


# ================ REMOVE LIMIT PROMOTE ================
async def remove_limit_start(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    awaiting_remove_limit[chat_id] = True
    await update.message.reply_text(
        f'{emoji("💰")} <b>REMOVE LIMIT PROMOTE</b>\n\n'
        f'যে ইউজারের Custom Daily Limit রিমুভ করতে চান তার ইউজার আইডি পাঠান:\n\n'
        f'<code>1919672730</code>\n\n'
        f'{emoji("✅")} রিমুভ করলে ইউজার আবার ডিফল্ট 10 লিমিটে ফিরে যাবে।\n\n'
        f'{emoji("❌")} <b>বাতিল করতে:</b> "BACK TO ADMIN" বাটনে ক্লিক করুন',
        parse_mode="HTML",
        reply_markup=get_back_to_admin_keyboard()
    )

async def process_remove_limit(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id not in awaiting_remove_limit or not awaiting_remove_limit.get(chat_id):
        return
    
    try:
        target_id = int(update.message.text.strip())
        
        if "custom_limit" in db.data and str(target_id) in db.data["custom_limit"]:
            del db.data["custom_limit"][str(target_id)]
            db.save_database()
            
            await update.message.reply_text(
                f'{emoji("✅")} <b>User {target_id} Custom Limit REMOVED!</b>\n\n'
                f'এই ইউজার এখন ডিফল্ট 10 attacks/day লিমিট ব্যবহার করবে।\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
            
            try:
                await context.bot.send_message(
                    target_id,
                    f'{emoji("🔄")} <b>Your Custom Limit Has Been Removed!</b>\n\n'
                    f'আপনি এখন ডিফল্ট 10 attacks/day লিমিটে ফিরে গেছেন।',
                    parse_mode="HTML"
                )
            except:
                pass
        else:
            await update.message.reply_text(
                f'{emoji("⚠️")} <b>User {target_id} has no Custom Limit!</b>\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
        
        del awaiting_remove_limit[chat_id]
    except ValueError:
        await update.message.reply_text(
            f'{emoji("❌")} Invalid User ID! Please send a number.',
            parse_mode="HTML"
        )
        del awaiting_remove_limit[chat_id]

# ================ BROADCAST ================
# admin.py - broadcast_command ফাংশনের শুরুতে
async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        await update.message.reply_text(f'{emoji("🔒")} ACCESS DENIED', parse_mode="HTML")
        return
    
    # 🔴 আগে থেকে awaiting_broadcast এ থাকলে return করুন
    if chat_id in awaiting_broadcast and awaiting_broadcast.get(chat_id):
        return
    
    awaiting_broadcast[chat_id] = True
    await update.message.reply_text(
        f'{emoji("📢")} <b>BROADCAST MODE ACTIVATED</b>\n\n'
        f'এখন আপনার মেসেজ পাঠান (যেকোনো কিছু পাঠাতে পারেন):\n'
        f'• {emoji("📝")} Text Message\n'
        f'• {emoji("🖼")} Photo\n'
        f'• {emoji("🎥")} Video\n'
        f'• {emoji("📱")} Document (APK, PDF, etc.)\n'
        f'• {emoji("🎵")} Audio\n\n'
        f'{emoji("❌")} <b>বাতিল করতে:</b> "CANCEL BROADCAST" বাটনে ক্লিক করুন\n\n'
        f'<i>সব ইউজারের কাছে ফরওয়ার্ড করা হবে...</i>',
        parse_mode="HTML",
        reply_markup=get_cancel_broadcast_keyboard()
    )

async def cancel_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS, get_main_menu_keyboard_func):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id in awaiting_broadcast and awaiting_broadcast.get(chat_id):
        del awaiting_broadcast[chat_id]
        await update.message.reply_text(
            f'{emoji("✅")} Broadcast cancelled!',
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard_func()
        
        )

async def handle_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE, db, get_main_menu_keyboard_func):
    chat_id = update.effective_chat.id
    
    if chat_id not in awaiting_broadcast or not awaiting_broadcast.get(chat_id):
        return
    
    if update.message and update.message.text and update.message.text.startswith('/'):
        return
    
    if update.message and update.message.text and "CANCEL BROADCAST" in update.message.text:
        if chat_id in awaiting_broadcast:
            del awaiting_broadcast[chat_id]
        await update.message.reply_text(
            f'{emoji("✅")} Broadcast cancelled!',
            parse_mode="HTML",
            reply_markup=get_admin_reply_keyboard()
        )
        return
    
    if chat_id in awaiting_broadcast:
        del awaiting_broadcast[chat_id]
    
    users = list(db.data["users"].keys())
    success_count = 0
    fail_count = 0
    
    status_msg = await update.message.reply_text(
        f'{emoji("📤")} <b>Broadcasting started...</b>\n\n'
        f'{emoji("👥")} Total users: {len(users)}\n'
        f'{emoji("⏳")} Please wait...',
        parse_mode="HTML"
    )
    
    # 🔥 একসাথে 100 জন করে পাঠানো হবে (সেকেন্ডে 1000+ ইউজার)
    batch_size = 2500
    
    for i in range(0, len(users), batch_size):
        batch = users[i:i+batch_size]
        
        # এক ব্যাচের সব ইউজারকে একসাথে পাঠানো
        tasks = []
        for user_id in batch:
            try:
                tasks.append(update.message.copy(chat_id=int(user_id)))
            except:
                fail_count += 1
        
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, Exception):
                    fail_count += 1
                else:
                    success_count += 1
        
        # প্রতি ব্যাচের পর স্ট্যাটাস আপডেট
        await status_msg.edit_text(
            f'{emoji("📤")} <b>Broadcasting...</b>\n\n'
            f'{emoji("👥")} Progress: {min(i+batch_size, len(users))}/{len(users)}\n'
            f'{emoji("✅")} Sent: {success_count}\n'
            f'{emoji("❌")} Failed: {fail_count}',
            parse_mode="HTML"
        )
        
        # ছোট্ট বিরতি (টেলিগ্রাম লিমিট এড়াতে)
        await asyncio.sleep(0.5)
    
    await status_msg.edit_text(
        f'{emoji("✅")} <b>Broadcast Completed!</b>\n\n'
        f'{emoji("📤")} Sent: {success_count}\n'
        f'{emoji("❌")} Failed: {fail_count}\n'
        f'{emoji("👥")} Total: {len(users)}',
        parse_mode="HTML"
    )
    
    await update.message.reply_text(
        f'{emoji("👑")} Back to Admin Panel?',
        reply_markup=get_back_to_admin_keyboard(),
        parse_mode="HTML"
    )

# ================ STATS ================
async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    stats = db.get_stats()
    stats_text = (
        f'{emoji("📊")} <b>SYSTEM STATISTICS</b>\n\n'
        f'{emoji("👥")} Total Users: {stats["total_users"]}\n'
        f'{emoji("💣")} Total Attacks: {stats["total_attacks"]}\n'
        f'{emoji("📨")} Total SMS: {stats["total_sms"]}\n'
        f'{emoji("🚫")} Banned Users: {stats["banned_users"]}\n'
        f'{emoji("✅")} Active Users: {stats["total_users"] - stats["banned_users"]}'
    )
    await update.message.reply_text(stats_text, parse_mode="HTML")

# ================ BAN ================
async def ban_user_start(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    awaiting_ban[chat_id] = True
    await update.message.reply_text(
        f'{emoji("🚫")} <b>BAN USER</b>\n\n'
        f'যে ইউজারকে বান করতে চান তার ইউজার আইডি পাঠান:\n\n'
        f'<code>1919672730</code>\n\n'
        f'{emoji("❌")} <b>বাতিল করতে:</b> "BACK TO ADMIN" বাটনে ক্লিক করুন',
        parse_mode="HTML",
        reply_markup=get_back_to_admin_keyboard()
    )

async def process_ban(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id not in awaiting_ban or not awaiting_ban.get(chat_id):
        return
    
    try:
        target_id = int(update.message.text.strip())
        db.ban_user(target_id)
        del awaiting_ban[chat_id]
        
        await update.message.reply_text(
            f'{emoji("✅")} <b>User {target_id} has been BANNED!</b>',
            parse_mode="HTML"
        )
        
        try:
            await context.bot.send_message(
                target_id,
                f'{emoji("💀")} <b>YOU HAVE BEEN BANNED!</b>\n\nContact admin for appeal.',
                parse_mode="HTML"
            )
        except:
            pass
        
        await update.message.reply_text(
            f'{emoji("👑")} Back to Admin Panel?',
            reply_markup=get_back_to_admin_keyboard(),
            parse_mode="HTML"
        )
    except ValueError:
        await update.message.reply_text(
            f'{emoji("❌")} Invalid User ID! Please send a number.',
            parse_mode="HTML"
        )

# ================ UNBAN ================
async def unban_user_start(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    awaiting_unban[chat_id] = True
    await update.message.reply_text(
        f'{emoji("✅")} <b>UNBAN USER</b>\n\n'
        f'যে ইউজারকে আনবান করতে চান তার ইউজার আইডি পাঠান:\n\n'
        f'<code>1919672730</code>\n\n'
        f'{emoji("❌")} <b>বাতিল করতে:</b> "BACK TO ADMIN" বাটনে ক্লিক করুন',
        parse_mode="HTML",
        reply_markup=get_back_to_admin_keyboard()
    )

async def process_unban(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id not in awaiting_unban or not awaiting_unban.get(chat_id):
        return
    
    try:
        target_id = int(update.message.text.strip())
        db.unban_user(target_id)
        del awaiting_unban[chat_id]
        
        await update.message.reply_text(
            f'{emoji("✅")} <b>User {target_id} has been UNBANNED!</b>',
            parse_mode="HTML"
        )
        
        await update.message.reply_text(
            f'{emoji("👑")} Back to Admin Panel?',
            reply_markup=get_back_to_admin_keyboard(),
            parse_mode="HTML"
        )
    except ValueError:
        await update.message.reply_text(
            f'{emoji("❌")} Invalid User ID! Please send a number.',
            parse_mode="HTML"
        )

# ================ PROMOTE ADMIN ================
async def promote_admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    awaiting_promote[chat_id] = True
    await update.message.reply_text(
        f'{emoji("👑")} <b>PROMOTE ADMIN</b>\n\n'
        f'যে ইউজারকে অ্যাডমিন করতে চান তার ইউজার আইডি পাঠান:\n\n'
        f'<code>1919672730</code>\n\n'
        f'{emoji("❌")} <b>বাতিল করতে:</b> "BACK TO ADMIN" বাটনে ক্লিক করুন',
        parse_mode="HTML",
        reply_markup=get_back_to_admin_keyboard()
    )

async def process_promote(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id not in awaiting_promote or not awaiting_promote.get(chat_id):
        return
    
    try:
        target_id = int(update.message.text.strip())
        
        if target_id in ADMIN_IDS:
            await update.message.reply_text(
                f'{emoji("⚠️")} <b>User {target_id} is already an Admin!</b>\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
        else:
            ADMIN_IDS.append(target_id)
            
            with open("admin_ids.json", "w") as f:
                json.dump(ADMIN_IDS, f)
            
            del awaiting_promote[chat_id]
            
            await update.message.reply_text(
                f'{emoji("✅")} <b>User {target_id} has been PROMOTED to ADMIN!</b>\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
            
            try:
                await context.bot.send_message(
                    target_id,
                    f'{emoji("👑")} <b>CONGRATULATIONS!</b>\n\nআপনি এখন অ্যাডমিন হয়েছেন!',
                    parse_mode="HTML"
                )
            except:
                pass
    except ValueError:
        await update.message.reply_text(
            f'{emoji("❌")} Invalid User ID! Please send a number.',
            parse_mode="HTML"
        )

# ================ ADMIN LIST ================
async def show_admin_list(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    MAIN_ADMIN_ID = 1919672730  # আপনার মেইন অ্যাডমিন আইডি
    
    admin_list_text = f'{emoji("👑")} <b>ADMIN LIST</b>\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n'
    
    # প্রথমে মেইন অ্যাডমিন দেখানো
    if MAIN_ADMIN_ID in ADMIN_IDS:
        try:
            user = await context.bot.get_chat(MAIN_ADMIN_ID)
            username = user.username if user.username else "N/A"
            first_name = user.first_name if user.first_name else "N/A"
            last_name = user.last_name if user.last_name else ""
            
            if last_name:
                full_name = f"{first_name} {last_name}"
            else:
                full_name = first_name
            
            admin_list_text += (
                f'\n{emoji("👑")} <b>MAIN ADMIN</b>\n'
                f'├ {emoji("🔑")} <b>ID:</b> <code>{MAIN_ADMIN_ID}</code>\n'
                f'├ {emoji("👥")} <b>Name:</b> {full_name}\n'
                f'└ {emoji("📱")} <b>Username:</b> @{username}\n'
                f'━━━━━━━━━━━━━━━━━━━━━━━━\n'
            )
        except:
            admin_list_text += (
                f'\n{emoji("👑")} <b>MAIN ADMIN</b>\n'
                f'├ {emoji("🔑")} <b>ID:</b> <code>{MAIN_ADMIN_ID}</code>\n'
                f'├ {emoji("👥")} <b>Name:</b> Unknown\n'
                f'└ {emoji("📱")} <b>Username:</b> N/A\n'
                f'━━━━━━━━━━━━━━━━━━━━━━━━\n'
            )
    
    # বাকি অ্যাডমিনদের দেখানো (মেইন অ্যাডমিন বাদে)
    for i, admin_id in enumerate(ADMIN_IDS, 1):
        if admin_id == MAIN_ADMIN_ID:
            continue
        
        try:
            user = await context.bot.get_chat(admin_id)
            username = user.username if user.username else "N/A"
            first_name = user.first_name if user.first_name else "N/A"
            last_name = user.last_name if user.last_name else ""
            
            if last_name:
                full_name = f"{first_name} {last_name}"
            else:
                full_name = first_name
            
            admin_list_text += (
                f'\n{emoji("🫶")} <b>Admin {i}</b>\n'
                f'├ {emoji("🔑")} <b>ID:</b> <code>{admin_id}</code>\n'
                f'├ {emoji("👥")} <b>Name:</b> {full_name}\n'
                f'└ {emoji("📱")} <b>Username:</b> @{username}\n'
                f'━━━━━━━━━━━━━━━━━━━━━━━━\n'
            )
        except:
            admin_list_text += (
                f'\n{emoji("🫶")} <b>Admin {i}</b>\n'
                f'├ {emoji("🔑")} <b>ID:</b> <code>{admin_id}</code>\n'
                f'├ {emoji("👥")} <b>Name:</b> Unknown\n'
                f'└ {emoji("📱")} <b>Username:</b> N/A\n'
                f'━━━━━━━━━━━━━━━━━━━━━━━━\n'
            )
    
    admin_list_text += f'\n{emoji("📊")} <b>Total Admins:</b> {len(ADMIN_IDS)}'
    
    await update.message.reply_text(admin_list_text, parse_mode="HTML")
# ================ ATTACK LOGS ================
async def attack_logs(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    logs = db.data.get("attack_logs", [])
    
    if not logs:
        await update.message.reply_text(
            f'{emoji("📝")} <b>No attack logs found!</b>',
            parse_mode="HTML"
        )
        return
    
    recent_logs = logs[-10:]
    
    log_text = f'{emoji("🔧")} <b>RECENT ATTACK LOGS</b>\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n'
    
    for log in reversed(recent_logs):
        log_text += (
            f'{emoji("👥")} <b>User:</b> {log["name"]}\n'
            f'{emoji("🎯")} <b>Target:</b> <code>{log["target"]}</code>\n'
            f'{emoji("⚡")} <b>Mode:</b> {log["mode"]} ({log["loop"]}x)\n'
            f'{emoji("🕐")} <b>Time:</b> {log["time"]}\n'
            f'━━━━━━━━━━━━━━━━━━━━━━━━\n'
        )
    
    await update.message.reply_text(log_text, parse_mode="HTML")

# ================ TOTAL SMS STATS ================
async def total_sms_stats(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    users = db.data["users"]
    
    total_sms = 0
    user_stats = []
    
    for user_id, user_data in users.items():
        sms_count = user_data.get("total_sms", 0)
        total_sms += sms_count
        user_stats.append({
            "id": user_id,
            "name": user_data.get("name", "Unknown"),
            "sms": sms_count
        })
    
    top_users = sorted(user_stats, key=lambda x: x["sms"], reverse=True)[:10]
    
    stats_text = f'{emoji("🔑")} <b>TOTAL SMS STATISTICS</b>\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n'
    stats_text += f'{emoji("📨")} <b>Overall Total SMS:</b> {total_sms}\n'
    stats_text += f'{emoji("👥")} <b>Total Users:</b> {len(users)}\n'
    stats_text += f'{emoji("📊")} <b>Average SMS/User:</b> {total_sms // len(users) if users else 0}\n'
    stats_text += f'━━━━━━━━━━━━━━━━━━━━━━━━\n\n'
    stats_text += f'{emoji("🏆")} <b>TOP 10 USERS</b>\n'
    
    for i, user in enumerate(top_users, 1):
        stats_text += f'{i}. <code>{user["id"]}</code> - {user["sms"]} SMS\n'
    
    await update.message.reply_text(stats_text, parse_mode="HTML")

# ================ USER LIMIT PROMOTE (সংশোধিত) ================
async def limit_promote_start(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    awaiting_limit_promote[chat_id] = {"step": "waiting_user"}
    await update.message.reply_text(
        f'{emoji("💰")} <b>USER LIMIT PROMOTE</b>\n\n'
        f'যে ইউজারের Daily Attack Limit বাড়াতে চান তার ইউজার আইডি পাঠান:\n\n'
        f'<code>1919672730</code>\n\n'
        f'{emoji("❌")} <b>বাতিল করতে:</b> "BACK TO ADMIN" বাটনে ক্লিক করুন',
        parse_mode="HTML",
        reply_markup=get_back_to_admin_keyboard()
    )

async def process_limit_promote(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id not in awaiting_limit_promote:
        return
    
    current_step = awaiting_limit_promote[chat_id].get("step") if isinstance(awaiting_limit_promote[chat_id], dict) else "waiting_user"
    
    if current_step == "waiting_user":
        try:
            target_id = int(update.message.text.strip())
            awaiting_limit_promote[chat_id] = {"step": "waiting_limit", "target_id": target_id}
            await update.message.reply_text(
                f'{emoji("💰")} <b>Enter New Daily Limit for User {target_id}</b>\n\n'
                f'নতুন Limit সংখ্যা দিন (যেমন: 20, 50, 100):\n\n'
                f'{emoji("❌")} <b>বাতিল করতে:</b> "BACK TO ADMIN" বাটনে ক্লিক করুন',
                parse_mode="HTML",
                reply_markup=get_back_to_admin_keyboard()
            )
            return
        except ValueError:
            await update.message.reply_text(
                f'{emoji("❌")} Invalid User ID! Please send a number.',
                parse_mode="HTML"
            )
            del awaiting_limit_promote[chat_id]
            return
    
    elif current_step == "waiting_limit":
        try:
            new_limit = int(update.message.text.strip())
            target_id = awaiting_limit_promote[chat_id]["target_id"]
            
            if new_limit < 1:
                await update.message.reply_text(
                    f'{emoji("❌")} Limit must be at least 1!',
                    parse_mode="HTML"
                )
                return
            
            if "custom_limit" not in db.data:
                db.data["custom_limit"] = {}
            db.data["custom_limit"][str(target_id)] = new_limit
            db.save_database()
            
            del awaiting_limit_promote[chat_id]
            
            await update.message.reply_text(
                f'{emoji("✅")} <b>User {target_id} Daily Limit Updated!</b>\n\n'
                f'নতুন Limit: {new_limit} attacks/day\n\n'
                f'{emoji("👑")} Back to Admin Panel?',
                reply_markup=get_back_to_admin_keyboard(),
                parse_mode="HTML"
            )
            
            try:
                await context.bot.send_message(
                    target_id,
                    f'{emoji("🎉")} <b>Congratulations!</b>\n\n'
                    f'আপনার Daily Attack Limit বাড়ানো হয়েছে!\n'
                    f'নতুন Limit: {new_limit} attacks/day',
                    parse_mode="HTML"
                )
            except:
                pass
        except ValueError:
            await update.message.reply_text(
                f'{emoji("❌")} Invalid Limit! Please send a number.',
                parse_mode="HTML"
            )
            del awaiting_limit_promote[chat_id]

# ================ RESET USER LIMIT (সংশোধিত) ================
async def reset_limit_start(update: Update, context: ContextTypes.DEFAULT_TYPE, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    awaiting_reset_user[chat_id] = True
    await update.message.reply_text(
        f'{emoji("🔄")} <b>RESET USER LIMIT</b>\n\n'
        f'যে ইউজারের আজকের Attack Count রিসেট করতে চান তার ইউজার আইডি পাঠান:\n\n'
        f'<code>1919672730</code>\n\n'
        f'{emoji("✅")} রিসেট করলে ইউজার আবার নতুন করে আজকের জন্য আক্রমণ করতে পারবে।\n\n'
        f'{emoji("❌")} <b>বাতিল করতে:</b> "BACK TO ADMIN" বাটনে ক্লিক করুন',
        parse_mode="HTML",
        reply_markup=get_back_to_admin_keyboard()
    )

async def process_reset_limit(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id not in awaiting_reset_user or not awaiting_reset_user.get(chat_id):
        return
    
    try:
        target_id = int(update.message.text.strip())
        user = db.get_user(target_id)
        
        user["attacks"] = 0
        user["last_attack"] = ""
        db.save_database()
        
        del awaiting_reset_user[chat_id]
        
        await update.message.reply_text(
            f'{emoji("✅")} <b>User {target_id} Today\'s Attack Count RESET!</b>\n\n'
            f'এই ইউজার এখন আবার নতুন করে আক্রমণ করতে পারবে।\n\n'
            f'{emoji("👑")} Back to Admin Panel?',
            reply_markup=get_back_to_admin_keyboard(),
            parse_mode="HTML"
        )
        
        try:
            await context.bot.send_message(
                target_id,
                f'{emoji("🔄")} <b>Your Attack Count Has Been Reset!</b>\n\n'
                f'আপনি আজকের জন্য আবার নতুন করে আক্রমণ করতে পারবেন।',
                parse_mode="HTML"
            )
        except:
            pass
    except ValueError:
        await update.message.reply_text(
            f'{emoji("❌")} Invalid User ID! Please send a number.',
            parse_mode="HTML"
        )
        del awaiting_reset_user[chat_id]

# ================ CLOSE PANEL ================
async def close_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE, get_main_menu_keyboard_func):
    chat_id = update.effective_chat.id
    
    # সব awaiting ক্লিয়ার করা
    if chat_id in awaiting_broadcast:
        del awaiting_broadcast[chat_id]
    if chat_id in awaiting_promote:
        del awaiting_promote[chat_id]
    if chat_id in awaiting_ban:
        del awaiting_ban[chat_id]
    if chat_id in awaiting_unban:
        del awaiting_unban[chat_id]
    
    await update.message.reply_text(
        f'{emoji("👻")} <b>Admin Panel Closed!</b>\n\nমেইন মেনুতে ফিরে যাচ্ছেন...',
        reply_markup=get_main_menu_keyboard_func(),
        parse_mode="HTML"
    )

# ================ অ্যাডমিন মেসেজ হ্যান্ডলার (সঠিকভাবে ঠিক করা) ================
async def handle_admin_messages(update: Update, context: ContextTypes.DEFAULT_TYPE, db, ADMIN_IDS, get_main_menu_keyboard_func):
    chat_id = update.effective_chat.id
    text = update.message.text.strip()
    
    if chat_id not in ADMIN_IDS:
        return False
    
    # BACK TO ADMIN চেক
    if text == "BACK TO ADMIN":
        if chat_id in awaiting_ban:
            del awaiting_ban[chat_id]
        if chat_id in awaiting_unban:
            del awaiting_unban[chat_id]
        if chat_id in awaiting_promote:
            del awaiting_promote[chat_id]
        if chat_id in awaiting_broadcast:
            del awaiting_broadcast[chat_id]
        if chat_id in awaiting_limit_promote:
            del awaiting_limit_promote[chat_id]
        if chat_id in awaiting_reset_user:
            del awaiting_reset_user[chat_id]
        if chat_id in awaiting_remove_admin:
            del awaiting_remove_admin[chat_id]
        if chat_id in awaiting_remove_limit:
            del awaiting_remove_limit[chat_id]
        
        await admin_panel(update, context, db, ADMIN_IDS)
        return True
    
    
    # ব্রডকাস্ট হ্যান্ডলিং
    if chat_id in awaiting_broadcast and awaiting_broadcast.get(chat_id):
        return False
    
    # REMOVE ADMIN হ্যান্ডলিং
    if chat_id in awaiting_remove_admin and awaiting_remove_admin.get(chat_id):
        await process_remove_admin(update, context, ADMIN_IDS)
        return True
    
    # REMOVE LIMIT PROMOTE হ্যান্ডলিং
    if chat_id in awaiting_remove_limit and awaiting_remove_limit.get(chat_id):
        await process_remove_limit(update, context, db, ADMIN_IDS)
        return True
    
    # USER LIMIT PROMOTE হ্যান্ডলিং
    if chat_id in awaiting_limit_promote and awaiting_limit_promote.get(chat_id):
        await process_limit_promote(update, context, db, ADMIN_IDS)
        return True
    
    # RESET USER LIMIT হ্যান্ডলিং
    if chat_id in awaiting_reset_user and awaiting_reset_user.get(chat_id):
        await process_reset_limit(update, context, db, ADMIN_IDS)
        return True
    
    # ব্যান হ্যান্ডলিং
    if chat_id in awaiting_ban and awaiting_ban.get(chat_id):
        await process_ban(update, context, db, ADMIN_IDS)
        return True
    
    # আনব্যান হ্যান্ডলিং
    if chat_id in awaiting_unban and awaiting_unban.get(chat_id):
        await process_unban(update, context, db, ADMIN_IDS)
        return True
    
    # প্রোমোট হ্যান্ডলিং
    if chat_id in awaiting_promote and awaiting_promote.get(chat_id):
        await process_promote(update, context, ADMIN_IDS)
        return True
    
    # অ্যাডমিন বাটন হ্যান্ডলিং
    if text == "BROADCAST":
        await broadcast_command(update, context, ADMIN_IDS)
    elif text == "STATS":
        await show_stats(update, context, db, ADMIN_IDS)
    elif text == "BAN USER":
        await ban_user_start(update, context, ADMIN_IDS)
    elif text == "UNBAN USER":
        await unban_user_start(update, context, ADMIN_IDS)
    elif text == "PROMOTE ADMIN":
        await promote_admin_start(update, context, ADMIN_IDS)
    elif text == "REMOVE ADMIN":
        await remove_admin_start(update, context, ADMIN_IDS)
    elif text == "ADMIN LIST":
        await show_admin_list(update, context, ADMIN_IDS)
    elif text == "ATTACK LOGS":
        await attack_logs(update, context, db, ADMIN_IDS)
    elif text == "TOTAL SMS STATS":
        await total_sms_stats(update, context, db, ADMIN_IDS)
    elif text == "USER LIMIT PROMOTE":
        await limit_promote_start(update, context, ADMIN_IDS)
    elif text == "REMOVE LIMIT PROMOTE":
        await remove_limit_start(update, context, ADMIN_IDS)
    elif text == "RESET USER LIMIT":
        await reset_limit_start(update, context, ADMIN_IDS)
    elif text == "CLOSE PANEL":
        await close_admin_panel(update, context, get_main_menu_keyboard_func)
    else:
        return False
    
    return True
