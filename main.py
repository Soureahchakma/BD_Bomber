from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import threading
import time
import json
import os
from dotenv import load_dotenv
import sys
import asyncio
from datetime import datetime, timedelta
from api import BomberAPI

load_dotenv()

# ================ CONFIGURATION ================
#BOT_TOKEN = "8555780861:AAEwCwQV35xiw9eF8s_FCun4Fw40lYl6KcU"
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    print("❌ BOT_TOKEN not found in environment variables!")
    sys.exit(1)
ADMIN_IDS = [1919672730,8123992755]
MAX_DAILY_ATTACKS = 10
COOLDOWN_MINUTES = 1
MAX_WORKERS = 60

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
    "🏷": "6069076479042395698",
    "💗": "5389078268689265131",
    "🕐": "6069092224392502975",
    "🔔": "6210630466450498145"
}

# APK FILE ID - একবার সেট করে নিলে পরবর্তীতে ফাস্ট ডেলিভারি হবে
APK_FILE_ID = None
APK_FILE_ID_SAVE_FILE = "apk_file_id.json"

def load_apk_file_id():
    global APK_FILE_ID
    try:
        if os.path.exists(APK_FILE_ID_SAVE_FILE):
            with open(APK_FILE_ID_SAVE_FILE, 'r') as f:
                data = json.load(f)
                APK_FILE_ID = data.get("file_id")
                if APK_FILE_ID:
                    print(f"✅ APK File ID loaded: {APK_FILE_ID[:20]}...")
    except Exception as e:
        print(f"Error loading APK file ID: {e}")

def save_apk_file_id(file_id):
    global APK_FILE_ID
    APK_FILE_ID = file_id
    try:
        with open(APK_FILE_ID_SAVE_FILE, 'w') as f:
            json.dump({"file_id": file_id}, f)
        print(f"✅ APK File ID saved: {file_id[:20]}...")
    except Exception as e:
        print(f"Error saving APK file ID: {e}")

# লোড APK File ID
load_apk_file_id()

# ================ HELPER FUNCTIONS ================
def emoji(emoji_char):
    if emoji_char in CUSTOM_EMOJI:
        return f'<tg-emoji emoji-id="{CUSTOM_EMOJI[emoji_char]}">{emoji_char}</tg-emoji>'
    return emoji_char

# ================ KEYBOARD MARKUPS ================

# MAIN MENU BUTTONS
MAIN_MENU = [
    [
        KeyboardButton(f"LAUNCH ATTACK", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["💣"]),
        KeyboardButton(f"BUY BOT CODE", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["💰"])
    ],
    [
        KeyboardButton(f"REFERRAL", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["👽"]),
        KeyboardButton(f"MY STATS", style="success", icon_custom_emoji_id=CUSTOM_EMOJI["☢️"])
    ],
    [
        KeyboardButton(f"TEAM X BOMBER APK", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["🤖"])
    ]
]

# BOMBING BUTTONS (Attack Mode)
BOMBING_BUTTONS = [
    [
        KeyboardButton(f"NORMAL (1x)", style="success", icon_custom_emoji_id=CUSTOM_EMOJI["⚡"]),
        KeyboardButton(f"HEAVY (5x)", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["🔥"])
    ],
    [
        KeyboardButton(f"EXTREME (10x)", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["💀"]),
        KeyboardButton(f"CUSTOM", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["👻"])
    ],
    [
        KeyboardButton(f"BACK TO MENU", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["🔒"])
    ]
]

# BACK BUTTON
BACK_BUTTON = [
    [KeyboardButton(f"BACK TO MENU", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["🔒"])]
]

# CANCEL BROADCAST BUTTON
CANCEL_BROADCAST_BUTTON = [
    [KeyboardButton(f"CANCEL BROADCAST", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["❌"])]
]

def get_main_menu_keyboard():
    return ReplyKeyboardMarkup(MAIN_MENU, resize_keyboard=True)

def get_attack_mode_keyboard():
    return ReplyKeyboardMarkup(BOMBING_BUTTONS, resize_keyboard=True)

def get_back_keyboard():
    return ReplyKeyboardMarkup(BACK_BUTTON, resize_keyboard=True)

def get_cancel_broadcast_keyboard():
    return ReplyKeyboardMarkup(CANCEL_BROADCAST_BUTTON, resize_keyboard=True)

def get_buy_code_inline_keyboard():
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"Contact Admin", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["👑"], url="https://t.me/Sadhan_chakma"),
         InlineKeyboardButton(f"Developer", style="success", icon_custom_emoji_id=CUSTOM_EMOJI["👑👑"], url="https://t.me/Souresh_Chakma")],
        [InlineKeyboardButton(f"Close", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["❌"], callback_data="close_buy")]
    ])
    return keyboard

def get_admin_inline_keyboard():
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(f"BAN USER", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["🚫"], callback_data="admin_ban"),
            InlineKeyboardButton(f"UNBAN USER", style="success", icon_custom_emoji_id=CUSTOM_EMOJI["✅"], callback_data="admin_unban")
        ],
        [
            InlineKeyboardButton(f"BROADCAST", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["📢"], callback_data="admin_broadcast"),
            InlineKeyboardButton(f"STATS", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["📊"], callback_data="admin_stats")
        ]
    ])
    return keyboard

# ================ PROGRESS BAR ================
def progress_bar(percentage, length=15):
    filled = int(length * percentage / 100)
    bar = "█" * filled + "░" * (length - filled)
    return f"[{bar}] {percentage:.1f}%"

# ================ DATABASE SYSTEM ================
class Database:
    def __init__(self):
        self.db_file = "bomber_db.json"
        self.load_database()
    
    def load_database(self):
        if os.path.exists(self.db_file):
            with open(self.db_file, 'r') as f:
                self.data = json.load(f)
                if "attack_logs" not in self.data:
                    self.data["attack_logs"] = []
                    self.save_database()
        else:
            self.data = {
                "users": {},
                "banned_users": [],
                "total_attacks": 0,
                "total_sms_sent": 0,
                "attack_logs": []
            }
            self.save_database()
    
    def save_database(self):
        with open(self.db_file, 'w') as f:
            json.dump(self.data, f, indent=2)
    
    def get_user(self, user_id):
        user_id = str(user_id)
        if user_id not in self.data["users"]:
            self.data["users"][user_id] = {
                "attacks": 0,
                "last_attack": "",
                "referral_code": self.generate_referral_code(user_id),
                "referred_by": "",
                "referrals": 0,
                "banned": False,
                "total_sms": 0,
                "join_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            self.save_database()
        return self.data["users"][user_id]
    
    def generate_referral_code(self, user_id):
        import hashlib
        hash_obj = hashlib.md5(str(user_id).encode())
        return f"XB{hash_obj.hexdigest()[:6].upper()}"
    
    def can_attack(self, user_id):
        # ✅ এডমিনদের জন্য সব লিমিট বাদ
        if user_id in ADMIN_IDS:
            return True, "OK"
        
        user = self.get_user(user_id)
        
        if user["banned"]:
            return False, f'{emoji("⚠️")} YOU ARE BANNED!\n\nContact admin for appeal.'
        
        today = datetime.now().strftime("%Y-%m-%d")
        if user["last_attack"].startswith(today):
            if user["attacks"] >= MAX_DAILY_ATTACKS:
                return False, f'{emoji("🚫")} DAILY LIMIT REACHED!\n\nMax {MAX_DAILY_ATTACKS} attacks per day.\nCome back tomorrow!'
        
        if user["last_attack"]:
            last = datetime.strptime(user["last_attack"], "%Y-%m-%d %H:%M:%S")
            if datetime.now() - last < timedelta(minutes=COOLDOWN_MINUTES):
                remaining = COOLDOWN_MINUTES - int((datetime.now() - last).total_seconds() / 60)
                return False, f'{emoji("⏳")} COOLDOWN ACTIVE!\n\nWait {remaining} more minute(s).'
        
        return True, "OK"
    
    def record_attack(self, user_id, sms_count):
        user = self.get_user(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        
        if not user["last_attack"].startswith(today):
            user["attacks"] = 0
        
        user["attacks"] += 1
        user["last_attack"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        user["total_sms"] += sms_count
        self.data["total_attacks"] += 1
        self.data["total_sms_sent"] += sms_count
        self.save_database()
    
    def log_attack(self, user_id, username, first_name, target, mode, loop_count):
        log = {
            "user_id": user_id,
            "username": username,
            "name": first_name,
            "target": target,
            "mode": mode,
            "loop": loop_count,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        if "attack_logs" not in self.data:
            self.data["attack_logs"] = []
        self.data["attack_logs"].append(log)
        self.save_database()
    
    def ban_user(self, user_id):
        user_id = str(user_id)
        if user_id not in self.data["banned_users"]:
            self.data["banned_users"].append(user_id)
        if user_id in self.data["users"]:
            self.data["users"][user_id]["banned"] = True
        self.save_database()
    
    def unban_user(self, user_id):
        user_id = str(user_id)
        if user_id in self.data["banned_users"]:
            self.data["banned_users"].remove(user_id)
        if user_id in self.data["users"]:
            self.data["users"][user_id]["banned"] = False
        self.save_database()
    
    def process_referral(self, referred_user_id, referral_code):
        for user_id, user_data in self.data["users"].items():
            if user_data["referral_code"] == referral_code:
                referred_user = self.get_user(referred_user_id)
                if not referred_user["referred_by"]:
                    referred_user["referred_by"] = user_id
                    self.data["users"][user_id]["referrals"] += 1
                    self.save_database()
                    return True, user_id
        return False, None
    
    def get_stats(self):
        return {
            "total_users": len(self.data["users"]),
            "total_attacks": self.data["total_attacks"],
            "total_sms": self.data["total_sms_sent"],
            "banned_users": len(self.data["banned_users"])
        }

db = Database()
user_data = {}

# Broadcast state
awaiting_broadcast = {}

# ================ ADMIN NOTIFICATION ================
async def send_attack_notification_to_admin(user_id, username, first_name, target, mode, loop_count, bot):
    for admin_id in ADMIN_IDS:
        try:
            notification = (
                f'{emoji("🔔")} <b>ATTACK ALERT!</b>\n\n\n'
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f'{emoji("👥")} <b>User ID:</b> <code>{user_id}</code>\n\n'
                f'{emoji("🏷")} <b>Name:</b> {first_name}\n\n'
                f'{emoji("🏷")} <b>Username:</b> @{username if username else "N/A"}\n\n'
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f'{emoji("🎯")} <b>Target:</b> <code>{target}</code>\n\n'
                f'{emoji("⚡")} <b>Mode:</b> {mode}\n\n'
                f'{emoji("🔄")} <b>Loops:</b> {loop_count}x\n\n'
                f'{emoji("📊")} <b>Expected SMS:</b> ~{60 * loop_count}\n\n'
                f'{emoji("🕐")} <b>Time:</b> {datetime.now().strftime("%H:%M:%S")}\n\n'
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f'{emoji("💣")} <i>Attack in progress...</i>'
            )
            await bot.send_message(admin_id, notification, parse_mode="HTML")
        except:
            pass

async def send_attack_complete_to_admin(user_id, username, first_name, target, mode, loop_count, total, success_rate, bot):
    for admin_id in ADMIN_IDS:
        try:
            report = (
                f'{emoji("✅")} <b>ATTACK COMPLETED!</b>\n\n\n'
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f'{emoji("👥")} <b>User ID:</b> <code>{user_id}</code>\n\n'
                f'{emoji("🏷")} <b>Name:</b> {first_name}\n\n'
                f'{emoji("🏷")} <b>Username:</b> @{username if username else "N/A"}\n\n'
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f'{emoji("🎯")} <b>Target:</b> <code>{target}</code>\n\n'
                f'{emoji("⚡")} <b>Mode:</b> {mode}\n\n'
                f'{emoji("🔄")} <b>Loops:</b> {loop_count}x\n\n'
                f'{emoji("💣")} <b>Total SMS:</b> {total}\n\n'
                f'{emoji("📊")} <b>Success Rate:</b> {success_rate:.1f}%\n\n'
                f'{emoji("🕐")} <b>Time:</b> {datetime.now().strftime("%H:%M:%S")}\n\n'
                f"━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            await bot.send_message(admin_id, report, parse_mode="HTML")
        except:
            pass

# ================ BOT COMMANDS ================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = db.get_user(chat_id)
    
    args = context.args
    if args and args[0].startswith("ref_"):
        ref_code = args[0].replace("ref_", "")
        success, referrer_id = db.process_referral(chat_id, ref_code)
        if success:
            try:
                await context.bot.send_message(
                    chat_id=referrer_id,
                    text=f'{emoji("👽")} <b>NEW REFERRAL!</b>\n\nSomeone used your referral code!\n+1 Referral Point',
                    parse_mode="HTML"
                )
            except:
                pass
    
    combined_msg = (
        f'{emoji("🔱")} <b>TEAM X BOMBER v4.0</b>\n\n'
        f'{emoji("⚡")} <b>Version:</b> 4.0 | <b>Status:</b> ACTIVE\n'
        f'{emoji("🛡")} <b>Protection:</b> ENABLED\n'
        f'{emoji("📡")} <b>APIs:</b> 150+ Connected\n'
        f'{emoji("🤖")} <b>Workers:</b> {MAX_WORKERS} Threads\n\n'
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f'{emoji("🔒")} <b>YOUR STATS:</b>\n'
        f"├ {emoji('💣')} Attacks Today: {user['attacks']}/{MAX_DAILY_ATTACKS}\n"
        f"├ {emoji('📱')} Total SMS Sent: {user['total_sms']}\n"
        f"├ {emoji('👽')} Referrals: {user['referrals']}\n"
        f"├ {emoji('🔑')} Code: <code>{user['referral_code']}</code>\n"
        f"└ {emoji('⭐')} Joined: {user['join_date']}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f'{emoji("⚠️")} <b>LEGAL DISCLAIMER</b>\n\n'
        f'{emoji("⚖️")} This tool is for <b>EDUCATIONAL PURPOSES ONLY</b>\n'
        f'{emoji("🛡")} Use only on your own numbers\n'
        f'{emoji("🚫")} Misuse may result in legal consequences\n'
        f'{emoji("🔒")} All activities are logged\n\n'
        f'{emoji("👻")} <i>Use responsibly...</i>'
    )
    
    await update.message.reply_text(combined_msg, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
        f"└ {emoji('🚫')} Banned: {stats['banned_users']}\n\n"
        f'{emoji("🔧")} <b>Commands:</b>\n'
        f"/ban [user_id] - Ban user\n"
        f"/unban [user_id] - Unban user\n"
        f"/broadcast - Send message to all users"
    )
    await update.message.reply_text(admin_text, reply_markup=get_admin_inline_keyboard(), parse_mode="HTML")

async def ban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    try:
        target_id = int(context.args[0])
        db.ban_user(target_id)
        await update.message.reply_text(f'{emoji("✅")} User {target_id} banned!', parse_mode="HTML")
        try:
            await context.bot.send_message(target_id, f'{emoji("💀")} YOU HAVE BEEN BANNED!\nContact admin for appeal.', parse_mode="HTML")
        except:
            pass
    except:
        await update.message.reply_text(f'{emoji("❌")} Usage: /ban [user_id]', parse_mode="HTML")

async def unban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    try:
        target_id = int(context.args[0])
        db.unban_user(target_id)
        await update.message.reply_text(f'{emoji("✅")} User {target_id} unbanned!', parse_mode="HTML")
    except:
        await update.message.reply_text(f'{emoji("❌")} Usage: /unban [user_id]', parse_mode="HTML")

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        await update.message.reply_text(f'{emoji("🔒")} ACCESS DENIED', parse_mode="HTML")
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
        f'{emoji("❌")} <b>বাতিল করতে:</b> "{emoji("❌")} CANCEL BROADCAST" বাটনে ক্লিক করুন\n\n'
        f'<i>সব ইউজারের কাছে ফরওয়ার্ড করা হবে...</i>',
        parse_mode="HTML",
        reply_markup=get_cancel_broadcast_keyboard()
    )

async def cancel_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if chat_id in awaiting_broadcast and awaiting_broadcast.get(chat_id):
        del awaiting_broadcast[chat_id]
        await update.message.reply_text(
            f'{emoji("✅")} Broadcast cancelled!',
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        await update.message.reply_text(
            f'{emoji("❌")} No active broadcast!',
            parse_mode="HTML"
        )

# ================ MESSAGE HANDLERS ================

async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global APK_FILE_ID
    
    chat_id = update.effective_chat.id
    text = update.message.text.strip()
    
    # Check for CANCEL BROADCAST
    if "CANCEL BROADCAST" in text:
        await cancel_broadcast(update, context)
        return
    
    # Check for BACK TO MENU
    if "BACK TO MENU" in text:
        context.user_data['waiting_for_phone'] = False
        context.user_data['waiting_for_custom'] = False
        await start_command(update, context)
        return
    
    # Phone number input
    if context.user_data.get('waiting_for_phone'):
        phone = text
        if len(phone) < 10 or len(phone) > 14:
            await update.message.reply_text(f'{emoji("❌")} Invalid number! Use 01XXXXXXXXX format', reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
            return 
        
        user_data[chat_id] = {"phone": phone}
        context.user_data['waiting_for_phone'] = False
        
        mode_msg = (
            f'{emoji("🎯")} <b>TARGET:</b> <code>{phone}</code>\n\n\n'
            f"<b>SELECT ATTACK MODE:</b>\n\n\n"
            f'{emoji("⚡")} <b>NORMAL (1x)</b> = 60+ SMS\n\n'
            f'{emoji("🔥")} <b>HEAVY (5x)</b> = 300+ SMS\n\n'
            f'{emoji("💀")} <b>EXTREME (10x)</b> = 600+ SMS\n\n'
            f'{emoji("👻")} <b>CUSTOM</b> = Your Choice'
        )
        await update.message.reply_text(mode_msg, reply_markup=get_attack_mode_keyboard(), parse_mode="HTML")
        return
    
    # Custom loops input - এডমিনদের জন্য Unlimited
    if context.user_data.get('waiting_for_custom'):
        try:
            loop_count = int(text)
            
            # ✅ এডমিন চেক - Unlimited এর জন্য
            if chat_id in ADMIN_IDS:
                # এডমিনদের জন্য কোনো লিমিট নেই
                if loop_count < 1:
                    await update.message.reply_text(f'{emoji("❌")} Enter at least 1!', reply_markup=get_attack_mode_keyboard(), parse_mode="HTML")
                    return
            else:
                # সাধারণ ইউজারদের জন্য লিমিট 1-500
                if loop_count < 1 or loop_count > 500:
                    await update.message.reply_text(f'{emoji("❌")} Enter between 1-500!', reply_markup=get_attack_mode_keyboard(), parse_mode="HTML")
                    return
            
            context.user_data['waiting_for_custom'] = False
            await start_attack(update, context, loop_count, "CUSTOM")
        except ValueError:
            await update.message.reply_text(f'{emoji("❌")} Invalid number! Please enter digits only.', reply_markup=get_attack_mode_keyboard(), parse_mode="HTML")
        return
    
    # Main Menu Options
    if "LAUNCH ATTACK" in text:
        can_attack, msg = db.can_attack(chat_id)
        if not can_attack:
            await update.message.reply_text(msg, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
            return
        
        attack_prompt = (
            f'{emoji("🎯")} <b>TARGET ACQUISITION</b>\n\n\n'
            f"{emoji('📲')} Enter target phone number:\n\n"
            f"{emoji('🍓')} Format: <code>01XXXXXXXXX</code>\n\n"
            f"{emoji('🍒')} Example: <code>01912345678</code>\n\n\n"
            f'{emoji("⚠️")} <i>Educational Use Only!</i>'
        )
        await update.message.reply_text(attack_prompt, reply_markup=get_back_keyboard(), parse_mode="HTML")
        context.user_data['waiting_for_phone'] = True
    
    # BUY BOT CODE
    elif "BUY BOT CODE" in text:
        buy_msg = (
            f'{emoji("💰")} <b>BUY BOT CODE / API</b>\n\n'
            f'আপনি যদি এই BOT এর সম্পূর্ণ কোড বা API BUY করতে চান তাহলে:\n\n\n'
            f'{emoji("👑")} <b>নিচের Contact Admin বাটনে ক্লিক করুন</b>\n\n'
            f'{emoji("⚠️")} <b>সাবধান:</b> অযথা সময় নষ্ট করবেন না!\n\n\n'
            f'{emoji("💗")} <b>যারা কিনবেন তাঁরাই মেসেজ দিবেন</b>\n\n'
            f'<i>Powered by Team X  <b>BOMBER</b></i> {emoji("🤨")}'
        )
        await update.message.reply_text(buy_msg, reply_markup=get_buy_code_inline_keyboard(), parse_mode="HTML")
    
    # TEAM X BOMBER APK - ফাস্ট ডেলিভারি (File ID ব্যবহার করে)
    elif "TEAM X BOMBER APK" in text:
        # ✅ যদি APK_FILE_ID থাকে - ফাস্ট ডেলিভারি (Telegram Server থেকে)
        if APK_FILE_ID:
            try:
                await update.message.reply_document(
                    document=APK_FILE_ID,
                    filename="Team_X_Bomber_v4.0.apk",
                    caption=f'{emoji("🤖")} <b>TEAM X BOMBER APK</b>\n\n'
                           f'{emoji("📱")} <b>Version:</b> 4.0\n\n'
                           f'{emoji("⚡")} <b>APIs:</b> 150+\n\n'
                           f'{emoji("🔧")} <b>Workers:</b> 60 Threads\n\n'
                           f'{emoji("⚠️")} <i>Educational Purpose Only!</i>\n\n'
                           f'{emoji("🔱")} <b>Powered by Team X</b>',
                    parse_mode="HTML"
                )
            except Exception as e:
                print(f"Error sending APK via file_id: {e}")
                # যদি error হয়, তাহলে লোকাল ফাইল থেকে পাঠান
                try:
                    with open("Bomber.apk", 'rb') as apk_file:
                        msg = await update.message.reply_document(
                            document=apk_file,
                            filename="Team_X_Bomber_v4.0.apk",
                            caption=f'{emoji("🤖")} <b>TEAM X BOMBER APK</b>\n\n'
                                   f'{emoji("📱")} <b>Version:</b> 4.0\n\n'
                                   f'{emoji("⚡")} <b>APIs:</b> 150+\n\n'
                                   f'{emoji("🔧")} <b>Workers:</b> 60 Threads\n\n'
                                   f'{emoji("⚠️")} <i>Educational Purpose Only!</i>\n\n'
                                   f'{emoji("🔱")} <b>Powered by Team X</b>',
                            parse_mode="HTML"
                        )
                        # নতুন file_id সেভ করুন
                        if msg and msg.document:
                            save_apk_file_id(msg.document.file_id)
                except FileNotFoundError:
                    await update.message.reply_text(
                        f'{emoji("❌")} <b>APK File Not Found!</b>\n\n'
                        f'Please upload "Bomber.apk" file to the bot directory.\n\n'
                        f'{emoji("📁")} <b>Expected path:</b> ./Bomber.apk',
                        parse_mode="HTML"
                    )
        else:
            # প্রথমবার: লোকাল ফাইল থেকে আপলোড করে file_id সেভ করুন
            try:
                with open("Bomber.apk", 'rb') as apk_file:
                    msg = await update.message.reply_document(
                        document=apk_file,
                        filename="Team_X_Bomber_v4.0.apk",
                        caption=f'{emoji("🤖")} <b>TEAM X BOMBER APK</b>\n\n'
                               f'{emoji("📱")} <b>Version:</b> 4.0\n\n'
                               f'{emoji("⚡")} <b>APIs:</b> 150+\n\n'
                               f'{emoji("🔧")} <b>Workers:</b> 60 Threads\n\n'
                               f'{emoji("⚠️")} <i>Educational Purpose Only!</i>\n\n'
                               f'{emoji("🔱")} <b>Powered by Team X</b>',
                        parse_mode="HTML"
                    )
                    # file_id সেভ করুন (পরবর্তীতে ফাস্ট ডেলিভারির জন্য)
                    if msg and msg.document:
                        save_apk_file_id(msg.document.file_id)
            except FileNotFoundError:
                await update.message.reply_text(
                    f'{emoji("❌")} <b>APK File Not Found!</b>\n\n'
                    f'Please upload "Bomber.apk" file to the bot directory.\n\n'
                    f'{emoji("📁")} <b>Expected path:</b> ./Bomber.apk',
                    parse_mode="HTML"
                )
    
    elif "REFERRAL" in text:
        user = db.get_user(chat_id)
        ref_link = f"https://t.me/SMS_BOMBER_TEAM_xBot?start=ref_{user['referral_code']}"
        
        ref_text = (
            f'{emoji("👽")} <b>REFERRAL PROGRAM</b>\n\n'
            f'{emoji("🔑")} <b>Your Code:</b> <code>{user["referral_code"]}</code>\n'
            f'{emoji("👥")} <b>Total Referrals:</b> {user["referrals"]}\n'
            f'{emoji("🔗")} <b>Your Link:</b>\n{ref_link}\n\n'
            f'{emoji("💰")} <b>REWARDS:</b>\n'
            f"├ {emoji('⭐')} 1 Referrals = +10 Daily Attacks\n"
            f"├ {emoji('💎')} 5 Referrals = Remove Cooldown\n"
            f"└ {emoji('👑')} 10 Referrals = Premium Access\n\n"
            f"<i>Share your code and earn rewards!</i>"
        )
        await update.message.reply_text(ref_text, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
    
    elif "MY STATS" in text:
        user = db.get_user(chat_id)
        stats = db.get_stats()
        
        stats_text = (
            f'{emoji("📊")} <b>STATISTICS</b>\n\n'
            f'{emoji("🌐")} <b>GLOBAL:</b>\n'
            f"├ {emoji('👥')} Users: {stats['total_users']}\n"
            f"├ {emoji('💣')} Attacks: {stats['total_attacks']}\n"
            f"├ {emoji('📨')} SMS Sent: {stats['total_sms']}\n"
            f"└ {emoji('🚫')} Banned: {stats['banned_users']}\n\n"
            f'{emoji("📊")} <b>YOUR STATS:</b>\n'
            f"├ {emoji('📨')} SMS Sent: {user['total_sms']}\n"
            f"├ {emoji('👥')} Referrals: {user['referrals']}\n"
            f"├ {emoji('💣')} Attacks Today: {user['attacks']}/{MAX_DAILY_ATTACKS}\n"
            f"└ {emoji('📅')} Joined: {user['join_date']}"
        )
        await update.message.reply_text(stats_text, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
    
    # Attack Mode Selection
    elif "NORMAL (1x)" in text:
        if chat_id in user_data and "phone" in user_data[chat_id]:
            await start_attack(update, context, 1, "NORMAL")
        else:
            await update.message.reply_text(f'{emoji("❌")} Enter phone number first!', reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
    
    elif "HEAVY (5x)" in text:
        if chat_id in user_data and "phone" in user_data[chat_id]:
            await start_attack(update, context, 5, "HEAVY")
        else:
            await update.message.reply_text(f'{emoji("❌")} Enter phone number first!', reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
    
    elif "EXTREME (10x)" in text:
        if chat_id in user_data and "phone" in user_data[chat_id]:
            await start_attack(update, context, 10, "EXTREME")
        else:
            await update.message.reply_text(f'{emoji("❌")} Enter phone number first!', reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
    
    elif "CUSTOM" in text:
        if chat_id in user_data and "phone" in user_data[chat_id]:
            # ✅ এডমিন ও সাধারণ ইউজারদের জন্য আলাদা প্রম্পট
            if chat_id in ADMIN_IDS:
                custom_prompt = (
                    f'{emoji("👑")} <b>ADMIN CUSTOM LOOPS (UNLIMITED)</b>\n\n'
                    f'Enter number of loops (minimum 1):\n\n'
                    f'{emoji("🥳")} <b>NO Warning For Admin:</b> Unlimited Bombing available for Admin!\n\n'
                    f'Expected SMS: 60+ × loops'
                )
            else:
                custom_prompt = (
                    f'{emoji("⚡")} <b>CUSTOM LOOPS</b>\n\n'
                    f"Enter number of loops (1-500):\n"
                    f"Expected SMS: 60+ × loops"
                )
            await update.message.reply_text(custom_prompt, reply_markup=get_back_keyboard(), parse_mode="HTML")
            context.user_data['waiting_for_custom'] = True
        else:
            await update.message.reply_text(f'{emoji("❌")} Enter phone number first!', reply_markup=get_main_menu_keyboard(), parse_mode="HTML")

# ✅ FIXED: handle_broadcast function - কমান্ড চেক করা হয়েছে
async def handle_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    
    # চেক করুন ব্রডকাস্ট মোডে আছেন কিনা
    if chat_id not in awaiting_broadcast or not awaiting_broadcast.get(chat_id):
        return
    
    # ✅ গুরুত্বপূর্ণ: কমান্ড চেক করুন - কমান্ড হলে ব্রডকাস্ট করবেন না
    if update.message and update.message.text and update.message.text.startswith('/'):
        return
    
    # ✅ "CANCEL BROADCAST" চেক করুন
    if update.message and update.message.text and "CANCEL BROADCAST" in update.message.text:
        return
    
    # Broadcast active, remove from awaiting
    if chat_id in awaiting_broadcast:
        del awaiting_broadcast[chat_id]
    
    users = db.data["users"]
    success_count = 0
    fail_count = 0
    
    # স্ট্যাটাস মেসেজ পাঠান
    status_msg = await update.message.reply_text(
        f'{emoji("📤")} <b>Broadcasting started...</b>\n\n'
        f'{emoji("👥")} Total users: {len(users)}\n'
        f'{emoji("⏳")} Please wait...',
        parse_mode="HTML"
    )
    
    for user_id in users:
        try:
            # ✅ copy() মেথড ব্যবহার করুন - সব এন্টিটি সহ কপি হবে
            await update.message.copy(
                chat_id=int(user_id)
            )
            success_count += 1
        except Exception as e:
            fail_count += 1
            print(f"Broadcast failed to {user_id}: {e}")
        await asyncio.sleep(0.05)
    
    # ফলাফল পাঠান
    await status_msg.edit_text(
        f'{emoji("✅")} <b>Broadcast Completed!</b>\n\n'
        f'{emoji("📤")} Sent: {success_count}\n'
        f'{emoji("❌")} Failed: {fail_count}\n'
        f'{emoji("👥")} Total: {len(users)}\n\n'
        f'<i>Broadcast finished successfully!</i>',
        parse_mode="HTML"
    )
    
    await update.message.reply_text(
        f'{emoji("👻")} What\'s next?\n\n\n'
        f' Are You ready for New bombing?',
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )

async def start_attack(update: Update, context: ContextTypes.DEFAULT_TYPE, loop_count, mode_name):
    chat_id = update.effective_chat.id
    phone = user_data.get(chat_id, {}).get("phone")
    
    if not phone:
        await update.message.reply_text(f'{emoji("❌")} Error! Start over with /start', reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
        return
    
    user = update.effective_user
    username = user.username or "N/A"
    first_name = user.first_name or "N/A"
    
    db.log_attack(chat_id, username, first_name, phone, mode_name, loop_count)
    await send_attack_notification_to_admin(chat_id, username, first_name, phone, mode_name, loop_count, context.bot)
    
    attack_msg = (
        f'{emoji("💣")} <b>ATTACK INITIATED!</b>\n\n'
        f'{emoji("📱")} <b>Target:</b> <code>{phone}</code>\n'
        f'{emoji("🔄")} <b>Loops:</b> {loop_count}x\n'
        f'{emoji("📊")} <b>Expected:</b> ~{60 * loop_count} SMS\n'
        f'{emoji("⏳")} <b>Status:</b> PROCESSING...\n\n'
        f"{progress_bar(0)}"
    )
    
    msg = await update.message.reply_text(attack_msg, parse_mode="HTML")
    
    main_loop = asyncio.get_running_loop()
    
    def attack_thread():
        total_success = 0
        total_fail = 0
        
        bomber = BomberAPI(phone, loop_count=loop_count, max_workers=MAX_WORKERS)
        
        for i in range(loop_count):
            success, fail = bomber.run_batch(i+1)
            total_success += success
            total_fail += fail
            progress = ((i+1) / loop_count) * 100
            
            progress_msg = (
                f'{emoji("💣")} <b>ATTACK IN PROGRESS...</b>\n\n'
                f'{emoji("📱")} <b>Target:</b> <code>{phone}</code>\n'
                f'{emoji("🔄")} <b>Batch:</b> {i+1}/{loop_count}\n'
                f'{emoji("✅")} <b>Success:</b> {total_success}\n'
                f'{emoji("❌")} <b>Failed:</b> {total_fail}\n'
                f'{emoji("📊")} <b>Progress:</b> {progress_bar(progress)}'
            )
            
            future = asyncio.run_coroutine_threadsafe(
                context.bot.edit_message_text(progress_msg, chat_id=chat_id, message_id=msg.message_id, parse_mode="HTML"),
                main_loop
            )
            try:
                future.result(timeout=5)
            except:
                pass
            
            if i < loop_count - 1:
                time.sleep(0.5)
        
        total = total_success + total_fail
        success_rate = (total_success / total * 100) if total > 0 else 0
        
        db.record_attack(chat_id, total)
        
        asyncio.run_coroutine_threadsafe(
            send_attack_complete_to_admin(chat_id, username, first_name, phone, mode_name, loop_count, total, success_rate, context.bot),
            main_loop
        )
        
        final_msg = (
            f'{emoji("✅")} <b>ATTACK COMPLETED!</b>\n\n'
            f'{emoji("📱")} <b>Target:</b> <code>{phone}</code>\n'
            f'{emoji("🔄")} <b>Total Loops:</b> {loop_count}\n'
            f'{emoji("✅")} <b>Total Success:</b> {total_success}\n'
            f'{emoji("❌")} <b>Total Failed:</b> {total_fail}\n'
            f'{emoji("📊")} <b>Success Rate:</b> {success_rate:.1f}%\n'
            f'{emoji("💣")} <b>Total SMS Sent:</b> {total}\n\n'
            f'{emoji("🔱")} <b>TEAM X BOMBER - MISSION ACCOMPLISHED!</b>'
        )
        
        try:
            future = asyncio.run_coroutine_threadsafe(
                context.bot.edit_message_text(final_msg, chat_id=chat_id, message_id=msg.message_id, parse_mode="HTML"),
                main_loop
            )
            future.result(timeout=5)
        except:
            future = asyncio.run_coroutine_threadsafe(
                context.bot.send_message(chat_id, final_msg, parse_mode="HTML"),
                main_loop
            )
            future.result(timeout=5)
        
        future = asyncio.run_coroutine_threadsafe(
            context.bot.send_message(chat_id,
             f'{emoji("👻")} What\'s next?\n\n'
             f' Are You ready for New bombing?', reply_markup=get_main_menu_keyboard(), parse_mode="HTML"),
            main_loop
        )
        future.result(timeout=5)
    
    thread = threading.Thread(target=attack_thread)
    thread.daemon = True
    thread.start()

# ================ CALLBACK QUERY HANDLER ================
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "close_buy":
        await query.delete_message()
    elif query.data == "admin_ban":
        await query.edit_message_text(f'{emoji("🚫")} Send user ID to ban:\n/ban [user_id]', parse_mode="HTML")
    elif query.data == "admin_unban":
        await query.edit_message_text(f'{emoji("✅")} Send user ID to unban:\n/unban [user_id]', parse_mode="HTML")
    elif query.data == "admin_broadcast":
        await query.edit_message_text(f'{emoji("📢")} Send message to broadcast:\n/broadcast', parse_mode="HTML")
    elif query.data == "admin_stats":
        stats = db.get_stats()
        stats_text = (
            f'{emoji("📊")} <b>SYSTEM STATISTICS</b>\n\n'
            f'{emoji("👥")} Total Users: {stats["total_users"]}\n'
            f'{emoji("💣")} Total Attacks: {stats["total_attacks"]}\n'
            f'{emoji("📨")} Total SMS: {stats["total_sms"]}\n'
            f'{emoji("🚫")} Banned Users: {stats["banned_users"]}'
        )
        await query.edit_message_text(stats_text, reply_markup=get_admin_inline_keyboard(), parse_mode="HTML")

# ================ MAIN ================
def main():
    print(f"\nBot Token: {BOT_TOKEN[:10]}...{BOT_TOKEN[-5:]}")
    print("Bot is starting...")
    print("Waiting for commands...\n")
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Commands
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CommandHandler("ban", ban_user))
    application.add_handler(CommandHandler("unban", unban_user))
    application.add_handler(CommandHandler("broadcast", broadcast_command))
    
    # Message handlers
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_all_messages))
    application.add_handler(MessageHandler(filters.ALL, handle_broadcast), group=1)
    
    # Callback handler
    application.add_handler(CallbackQueryHandler(handle_callback))
    
    # Error handler
    async def error_handler(update, context):
        print(f"Error: {context.error}")
    
    application.add_error_handler(error_handler)
    
    # Start bot
    application.run_polling()

if __name__ == "__main__":
    main()
