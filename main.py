# main.py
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

# admin.py থেকে ইম্পোর্ট
from admin import (
    admin_panel, handle_admin_messages, handle_broadcast,
    awaiting_broadcast, emoji, CUSTOM_EMOJI, get_admin_reply_keyboard,
    broadcast_command as admin_broadcast_command,
    cancel_broadcast as admin_cancel_broadcast,
    show_stats, ban_user_start, unban_user_start,
    promote_admin_start, show_admin_list, attack_logs,
    total_sms_stats, close_admin_panel
)

load_dotenv()

# ================ CONFIGURATION ================
#BOT_TOKEN = "8970483234:AAEUcr6_SbfQoMC2pTwzKZ9fjYUH9GxiEXU"
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    print("❌ BOT_TOKEN not found in environment variables!")
    sys.exit(1)

ADMIN_IDS = [1919672730]

# আগের অ্যাডমিন IDs লোড করা
if os.path.exists("admin_ids.json"):
    try:
        with open("admin_ids.json", "r") as f:
            saved_admins = json.load(f)
            for aid in saved_admins:
                if aid not in ADMIN_IDS:
                    ADMIN_IDS.append(aid)
    except:
        pass

MAX_DAILY_ATTACKS = 5
COOLDOWN_MINUTES = 1
MAX_WORKERS = 60

# ================ ACTIVE ATTACKS TRACKING ================
active_attacks = set()

# ================ APK FILE ID ================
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

load_apk_file_id()

# ================ KEYBOARD MARKUPS ================

# সাধারণ ইউজারের জন্য মেনু (অ্যাডমিন বাটন ছাড়া)
USER_MAIN_MENU = [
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

# অ্যাডমিনদের জন্য মেনু (অ্যাডমিন বাটন সহ)
ADMIN_MAIN_MENU = [
    [
        KeyboardButton(f"ADMIN", style="success", icon_custom_emoji_id=CUSTOM_EMOJI["👑"])
    ],
    [
        KeyboardButton(f"LAUNCH ATTACK", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["💣"]),
        KeyboardButton(f"BUY BOT CODE", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["💰"])
    ],
    [
        KeyboardButton(f"REFERRAL", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["👽"]),
        KeyboardButton(f"MY STATS", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["☢️"])
    ],
    [
        KeyboardButton(f"TEAM X BOMBER APK", style="success", icon_custom_emoji_id=CUSTOM_EMOJI["🤖"])
    ]
]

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

BACK_BUTTON = [
    [KeyboardButton(f"BACK TO MENU", style="primary", icon_custom_emoji_id=CUSTOM_EMOJI["🔒"])]
]

CANCEL_BROADCAST_BUTTON = [
    [KeyboardButton(f"CANCEL BROADCAST", style="danger", icon_custom_emoji_id=CUSTOM_EMOJI["❌"])]
]

def get_main_menu_keyboard(chat_id):
    """ইউজার অ্যাডমিন কিনা চেক করে সঠিক মেনু রিটার্ন করে"""
    if chat_id in ADMIN_IDS:
        return ReplyKeyboardMarkup(ADMIN_MAIN_MENU, resize_keyboard=True)
    return ReplyKeyboardMarkup(USER_MAIN_MENU, resize_keyboard=True)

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
                if "custom_limit" not in self.data:
                    self.data["custom_limit"] = {}
                    self.save_database()
        else:
            self.data = {
                "users": {},
                "banned_users": [],
                "total_attacks": 0,
                "total_sms_sent": 0,
                "attack_logs": [],
                "custom_limit": {}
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
        if user_id in ADMIN_IDS:
            return True, "OK"
        
        user = self.get_user(user_id)
        
        if user["banned"]:
            return False, f'{emoji("⚠️")} YOU ARE BANNED!\n\nContact admin for appeal.'
        
        custom_limit = MAX_DAILY_ATTACKS
        if "custom_limit" in self.data:
            if str(user_id) in self.data["custom_limit"]:
                custom_limit = self.data["custom_limit"][str(user_id)]
        
        today = datetime.now().strftime("%Y-%m-%d")
        if user["last_attack"].startswith(today):
            if user["attacks"] >= custom_limit:
                return False, f'{emoji("🚫")} DAILY LIMIT REACHED!\n\nMax {custom_limit} attacks per day.\nCome back tomorrow!'
        
        if user["last_attack"]:
            last = datetime.strptime(user["last_attack"], "%Y-%m-%d %H:%M:%S")
            if datetime.now() - last < timedelta(minutes=COOLDOWN_MINUTES):
                remaining = COOLDOWN_MINUTES - int((datetime.now() - last).total_seconds() / 60)
                return False, f'{emoji("⏳")} COOLDOWN ACTIVE!\n\nWait {remaining} more minute(s).'
        
        return True, "OK"
    
    def record_attack(self, user_id, sms_count):
        if user_id in ADMIN_IDS:
            return
        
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
    
    await update.message.reply_text(combined_msg, reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")

# ================ MESSAGE HANDLERS ================
async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global APK_FILE_ID
    
    chat_id = update.effective_chat.id
    text = update.message.text.strip()
    
    # প্রথমে চেক করি এটি অ্যাডমিন মেসেজ কিনা
    is_admin_handled = await handle_admin_messages(update, context, db, ADMIN_IDS, lambda: get_main_menu_keyboard(chat_id))
    if is_admin_handled:
        return
    
    if "CANCEL BROADCAST" in text:
        await admin_cancel_broadcast(update, context, ADMIN_IDS, lambda: get_main_menu_keyboard(chat_id))
        return
    
    if "BACK TO MENU" in text:
        context.user_data['waiting_for_phone'] = False
        context.user_data['waiting_for_custom'] = False
        await start_command(update, context)
        return
    
    if context.user_data.get('waiting_for_phone'):
        phone = text
        if len(phone) < 10 or len(phone) > 14:
            await update.message.reply_text(f'{emoji("❌")} Invalid number! Use 01XXXXXXXXX format', reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")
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
    
    if context.user_data.get('waiting_for_custom'):
        try:
            loop_count = int(text)
            
            if chat_id in ADMIN_IDS:
                if loop_count < 1:
                    await update.message.reply_text(f'{emoji("❌")} Enter at least 1!', reply_markup=get_attack_mode_keyboard(), parse_mode="HTML")
                    return
            else:
                if loop_count < 1 or loop_count > 250:
                    await update.message.reply_text(f'{emoji("❌")} Enter between 1-250!', reply_markup=get_attack_mode_keyboard(), parse_mode="HTML")
                    return
            
            context.user_data['waiting_for_custom'] = False
            await start_attack(update, context, loop_count, "CUSTOM")
        except ValueError:
            await update.message.reply_text(f'{emoji("❌")} Invalid number! Please enter digits only.', reply_markup=get_attack_mode_keyboard(), parse_mode="HTML")
        return
    
    if "LAUNCH ATTACK" in text:
        can_attack, msg = db.can_attack(chat_id)
        if not can_attack:
            await update.message.reply_text(msg, reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")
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
    
    elif "TEAM X BOMBER APK" in text:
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
        await update.message.reply_text(ref_text, reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")
    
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
        await update.message.reply_text(stats_text, reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")
    
    elif "ADMIN" in text:
        if chat_id in ADMIN_IDS:
            await admin_panel(update, context, db, ADMIN_IDS)
        else:
            await update.message.reply_text(f'{emoji("🔒")} ACCESS DENIED', parse_mode="HTML")
    
    # Attack Mode Selection
    elif "NORMAL (1x)" in text:
        if chat_id in active_attacks and chat_id not in ADMIN_IDS:
            await update.message.reply_text(f'{emoji("⚠️")} <b>ATTACK ALREADY IN PROGRESS!</b>\n\nPlease wait.', parse_mode="HTML")
            return
        
        if chat_id in user_data and "phone" in user_data[chat_id]:
            await start_attack(update, context, 1, "NORMAL")
        else:
            await update.message.reply_text(f'{emoji("❌")} Enter phone number first!', reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")
    
    elif "HEAVY (5x)" in text:
        if chat_id in active_attacks and chat_id not in ADMIN_IDS:
            await update.message.reply_text(f'{emoji("⚠️")} <b>ATTACK ALREADY IN PROGRESS!</b>\n\nPlease wait.', parse_mode="HTML")
            return
        
        if chat_id in user_data and "phone" in user_data[chat_id]:
            await start_attack(update, context, 5, "HEAVY")
        else:
            await update.message.reply_text(f'{emoji("❌")} Enter phone number first!', reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")
    
    elif "EXTREME (10x)" in text:
        if chat_id in active_attacks and chat_id not in ADMIN_IDS:
            await update.message.reply_text(f'{emoji("⚠️")} <b>ATTACK ALREADY IN PROGRESS!</b>\n\nPlease wait.', parse_mode="HTML")
            return
        
        if chat_id in user_data and "phone" in user_data[chat_id]:
            await start_attack(update, context, 10, "EXTREME")
        else:
            await update.message.reply_text(f'{emoji("❌")} Enter phone number first!', reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")
    
    elif "CUSTOM" in text:
        if chat_id in active_attacks and chat_id not in ADMIN_IDS:
            await update.message.reply_text(f'{emoji("⚠️")} <b>ATTACK ALREADY IN PROGRESS!</b>\n\nPlease wait.', parse_mode="HTML")
            return
        
        if chat_id in user_data and "phone" in user_data[chat_id]:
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
                    f"Enter number of loops (1-250):\n"
                    f"Expected SMS: 60+ × loops"
                )
            await update.message.reply_text(custom_prompt, reply_markup=get_back_keyboard(), parse_mode="HTML")
            context.user_data['waiting_for_custom'] = True
        else:
            await update.message.reply_text(f'{emoji("❌")} Enter phone number first!', reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")

async def start_attack(update: Update, context: ContextTypes.DEFAULT_TYPE, loop_count, mode_name):
    chat_id = update.effective_chat.id
    phone = user_data.get(chat_id, {}).get("phone")
    
    if not phone:
        await update.message.reply_text(f'{emoji("❌")} Error! Start over with /start', reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML")
        return
    
    is_admin = chat_id in ADMIN_IDS
    
    if not is_admin:
        active_attacks.add(chat_id)
    
    user = update.effective_user
    username = user.username or "N/A"
    first_name = user.first_name or "N/A"
    
    db.log_attack(chat_id, username, first_name, phone, mode_name, loop_count)
    await send_attack_notification_to_admin(chat_id, username, first_name, phone, mode_name, loop_count, context.bot)
    
    if not is_admin:
        db.record_attack(chat_id, 1)
    
    user_stats = db.get_user(chat_id)
    today_attacks = user_stats.get("attacks", 0)
    
    if is_admin:
        attack_msg = (
            f'{emoji("💣")} <b>ATTACK INITIATED!</b>\n\n'
            f'{emoji("📱")} <b>Target:</b> <code>{phone}</code>\n'
            f'{emoji("🔄")} <b>Loops:</b> {loop_count}x\n'
            f'{emoji("📊")} <b>Expected:</b> ~{60 * loop_count} SMS\n'
            f'{emoji("👑")} <b>Admin Mode:</b> UNLIMITED\n'
            f'{emoji("⏳")} <b>Status:</b> PROCESSING...\n\n'
            f"{progress_bar(0)}"
        )
    else:
        attack_msg = (
            f'{emoji("💣")} <b>ATTACK INITIATED!</b>\n\n'
            f'{emoji("📱")} <b>Target:</b> <code>{phone}</code>\n'
            f'{emoji("🔄")} <b>Loops:</b> {loop_count}x\n'
            f'{emoji("📊")} <b>Expected:</b> ~{60 * loop_count} SMS\n'
            f'{emoji("📊")} <b>Today\'s Attacks:</b> {today_attacks}/{MAX_DAILY_ATTACKS}\n'
            f'{emoji("⏳")} <b>Status:</b> PROCESSING...\n\n'
            f"{progress_bar(0)}"
        )
    
    msg = await update.message.reply_text(attack_msg, parse_mode="HTML")
    
    main_loop = asyncio.get_running_loop()
    
    attack_completed = False
    countdown_msg = None
    
    if not is_admin:
        def countdown_timer():
            nonlocal countdown_msg
            
            for remaining in range(60, -1, -1):
                if remaining == 0:
                    countdown_text = f'{emoji("✅")} <b>READY FOR NEXT ATTACK!</b>\n\n{emoji("💣")} Click LAUNCH ATTACK to start new bombing.'
                else:
                    countdown_text = (
                        f'{emoji("⏳")} <b>COOLDOWN ACTIVE!</b>\n\n'
                        f'{remaining} seconds remaining...\n\n'
                        f'<i>Please wait before next attack!</i>'
                    )
                
                if countdown_msg is None:
                    future = asyncio.run_coroutine_threadsafe(
                        context.bot.send_message(chat_id, countdown_text, parse_mode="HTML"),
                        main_loop
                    )
                    try:
                        result = future.result(timeout=3)
                        countdown_msg = result
                    except:
                        pass
                else:
                    future = asyncio.run_coroutine_threadsafe(
                        context.bot.edit_message_text(countdown_text, chat_id=chat_id, message_id=countdown_msg.message_id, parse_mode="HTML"),
                        main_loop
                    )
                    try:
                        future.result(timeout=3)
                    except:
                        pass
                
                if remaining == 0:
                    break
                time.sleep(1)
            
            if countdown_msg:
                future = asyncio.run_coroutine_threadsafe(countdown_msg.delete(), main_loop)
                try:
                    future.result(timeout=2)
                except:
                    pass
            
            if attack_completed:
                future = asyncio.run_coroutine_threadsafe(
                    context.bot.send_message(chat_id, f'{emoji("👻")} What\'s next?\n\nAre you ready for New bombing?', reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML"),
                    main_loop
                )
                future.result(timeout=3)
        
        countdown_thread = threading.Thread(target=countdown_timer)
        countdown_thread.daemon = True
        countdown_thread.start()
    else:
        def admin_complete():
            nonlocal attack_completed
            while not attack_completed:
                time.sleep(1)
            future = asyncio.run_coroutine_threadsafe(
                context.bot.send_message(chat_id, f'{emoji("👑")} <b>ADMIN ATTACK COMPLETED!</b>\n\n{emoji("💣")} Ready for next attack.', reply_markup=get_main_menu_keyboard(chat_id), parse_mode="HTML"),
                main_loop
            )
            future.result(timeout=3)
        
        admin_thread = threading.Thread(target=admin_complete)
        admin_thread.daemon = True
        admin_thread.start()
    
    def attack_thread():
        nonlocal attack_completed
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
        
        user_info = db.get_user(chat_id)
        user_info["total_sms"] = user_info.get("total_sms", 0) + total
        db.save_database()
        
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
        
        if not is_admin:
            active_attacks.discard(chat_id)
        attack_completed = True
    
    thread = threading.Thread(target=attack_thread)
    thread.daemon = True
    thread.start()

# ================ CALLBACK QUERY HANDLER ================
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "close_buy":
        await query.delete_message()

# ================ MAIN ================
def main():
    print("=" * 50)
    print("🤖 BOT IS STARTING...")
    print("=" * 50)
    print(f"\nBot Token: {BOT_TOKEN[:10]}...{BOT_TOKEN[-5:]}")
    print(f"Admins: {ADMIN_IDS}")
    print("\nWaiting for commands...\n")
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start_command))
    
    # ব্রডকাস্ট হ্যান্ডলার প্রথমে (গ্রুপ 0)
    application.add_handler(MessageHandler(
        filters.ALL, 
        lambda u, c: handle_broadcast(u, c, db, lambda: get_main_menu_keyboard(u.effective_chat.id))
    ), group=0)
    
    # টেক্সট হ্যান্ডলার (গ্রুপ 1)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_all_messages), group=1)
    
    application.add_handler(CallbackQueryHandler(handle_callback))
    
    async def error_handler(update, context):
        print(f"❌ Error: {context.error}")
    
    application.add_error_handler(error_handler)
    
    print("✅ Bot is running! Press Ctrl+C to stop.\n")
    application.run_polling()

if __name__ == "__main__":
    main()
