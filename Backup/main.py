import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton
import threading
import time
import json
import os
from datetime import datetime, timedelta
from api import BomberAPI

# ================ CONFIGURATION ================
BOT_TOKEN = "8555780861:AAEwCwQV35xiw9eF8s_FCun4Fw40lYl6KcU"
ADMIN_IDS = [1919672730,8424251981,8258825648]
MAX_DAILY_ATTACKS = 10
COOLDOWN_MINUTES = 1
MAX_WORKERS = 50

bot = telebot.TeleBot(BOT_TOKEN)

# ================ DATABASE SYSTEM ================
class Database:
    def __init__(self):
        self.db_file = "bomber_db.json"
        self.load_database()
    
    def load_database(self):
        if os.path.exists(self.db_file):
            with open(self.db_file, 'r') as f:
                self.data = json.load(f)
                # 🔧 ফিক্স: পুরাতন ফাইলে attack_logs না থাকলে যোগ করা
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
        if user_id in ADMIN_IDS:
            return True, "OK"
        
        user = self.get_user(user_id)
        
        if user["banned"]:
            return False, "⛔ YOU ARE BANNED!\n\nContact admin for appeal."
        
        today = datetime.now().strftime("%Y-%m-%d")
        if user["last_attack"].startswith(today):
            if user["attacks"] >= MAX_DAILY_ATTACKS:
                return False, f"🚫 DAILY LIMIT REACHED!\n\nMax {MAX_DAILY_ATTACKS} attacks per day.\nCome back tomorrow!"
        
        if user["last_attack"]:
            last = datetime.strptime(user["last_attack"], "%Y-%m-%d %H:%M:%S")
            if datetime.now() - last < timedelta(minutes=COOLDOWN_MINUTES):
                remaining = COOLDOWN_MINUTES - int((datetime.now() - last).total_seconds() / 60)
                return False, f"⏳ COOLDOWN ACTIVE!\n\nWait {remaining} more minute(s)."
        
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
        # 🔧 ফিক্স: অ্যারো না থাকলে তৈরি করা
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

# ================ HACKER EMOJIS ================
E = {
    "skull": "💀", "warning": "⚠️", "fire": "🔥", "target": "🎯",
    "bomb": "💣", "cross": "❌", "check": "✅", "shield": "🛡️",
    "key": "🔑", "globe": "🌐", "zap": "⚡", "lock": "🔒",
    "unlock": "🔓", "ghost": "👻", "alien": "👽", "robot": "🤖",
    "satellite": "📡", "biohazard": "☣️", "radioactive": "☢️",
    "pentagram": "⛧", "star": "⭐", "crown": "👑", "diamond": "💎",
    "money": "💰", "chart": "📊", "link": "🔗", "phone": "📱",
    "loop": "🔄", "rocket": "🚀", "hourglass": "⏳", "stop": "🚫",
}

# ================ KEYBOARD MARKUPS ================
def main_menu_keyboard():
    markup = ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn_attack = KeyboardButton(f"{E['bomb']} LAUNCH ATTACK", style='danger')   # লাল
    btn_info = KeyboardButton(f"{E['biohazard']} SYSTEM INFO", style='primary')  # নীল
    btn_referral = KeyboardButton(f"{E['alien']} REFERRAL", style='primary')
    btn_stats = KeyboardButton(f"{E['radioactive']} MY STATS", style="success")
    markup.add(btn_attack, btn_info, btn_referral, btn_stats)
    return markup

def attack_mode_keyboard():
    markup = ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn_normal = KeyboardButton(f"{E['zap']} NORMAL (1x)", style='success')    # সবুজ
    btn_heavy = KeyboardButton(f"{E['fire']} HEAVY (5x)", style='danger')      # লাল
    btn_extreme = KeyboardButton(f"{E['skull']} EXTREME (10x)", style='danger')
    btn_custom = KeyboardButton(f"{E['ghost']} CUSTOM", style='primary')
    btn_back = KeyboardButton(f"{E['lock']} BACK TO MENU", style='primary')
    markup.add(btn_normal, btn_heavy, btn_extreme, btn_custom)
    markup.add(btn_back)
    return markup

def back_keyboard():
    markup = ReplyKeyboardMarkup(row_width=1, resize_keyboard=True)
    btn_back = KeyboardButton(f"{E['lock']} BACK TO MENU", style='primary')
    markup.add(btn_back)
    return markup

# ================ PROGRESS BAR ================
def progress_bar(percentage, length=15):
    filled = int(length * percentage / 100)
    bar = "█" * filled + "░" * (length - filled)
    return f"[{bar}] {percentage:.1f}%"

# ================ KEYBOARD KEYWORDS CHECK ================
# 🔧 ফিক্স: কীবোর্ড বাটন চেক করার জন্য লিস্ট
MAIN_MENU_BUTTONS = ["LAUNCH ATTACK", "SYSTEM INFO", "REFERRAL", "MY STATS"]
ATTACK_MODE_BUTTONS = ["NORMAL (1x)", "HEAVY (5x)", "EXTREME (10x)", "CUSTOM", "BACK TO MENU"]

def is_keyboard_button(text):
    """চেক করে এটি কীবোর্ড বাটন কিনা"""
    for btn in MAIN_MENU_BUTTONS + ATTACK_MODE_BUTTONS:
        if btn in text:
            return True
    return False

# ================ ADMIN NOTIFICATION ================
def send_attack_notification_to_admin(user_id, username, first_name, target, mode, loop_count):
    for admin_id in ADMIN_IDS:
        try:
            notification = (
                f"🔔 <b>ATTACK ALERT!</b>\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 <b>User ID:</b> <code>{user_id}</code>\n"
                f"📛 <b>Name:</b> {first_name}\n"
                f"🏷️ <b>Username:</b> @{username if username else 'N/A'}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🎯 <b>Target:</b> <code>{target}</code>\n"
                f"⚡ <b>Mode:</b> {mode}\n"
                f"🔄 <b>Loops:</b> {loop_count}x\n"
                f"📊 <b>Expected SMS:</b> ~{60 * loop_count}\n"
                f"🕐 <b>Time:</b> {datetime.now().strftime('%H:%M:%S')}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{E['bomb']} <i>Attack in progress...</i>"
            )
            bot.send_message(admin_id, notification, parse_mode="HTML")
        except:
            pass

def send_attack_complete_to_admin(user_id, username, first_name, target, mode, loop_count, total, success_rate):
    for admin_id in ADMIN_IDS:
        try:
            report = (
                f"✅ <b>ATTACK COMPLETED!</b>\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 <b>User ID:</b> <code>{user_id}</code>\n"
                f"📛 <b>Name:</b> {first_name}\n"
                f"🏷️ <b>Username:</b> @{username if username else 'N/A'}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🎯 <b>Target:</b> <code>{target}</code>\n"
                f"⚡ <b>Mode:</b> {mode}\n"
                f"🔄 <b>Loops:</b> {loop_count}x\n"
                f"💣 <b>Total SMS:</b> {total}\n"
                f"📊 <b>Success Rate:</b> {success_rate:.1f}%\n"
                f"🕐 <b>Time:</b> {datetime.now().strftime('%H:%M:%S')}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            bot.send_message(admin_id, report, parse_mode="HTML")
        except:
            pass

# ================ BOT COMMANDS ================

@bot.message_handler(commands=['start'])
def start_command(message):
    chat_id = message.chat.id
    user = db.get_user(chat_id)
    
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("ref_"):
        ref_code = args[1].replace("ref_", "")
        success, referrer_id = db.process_referral(chat_id, ref_code)
        if success:
            try:
                bot.send_message(
                    referrer_id,
                    f"{E['alien']} *NEW REFERRAL!*\n\nSomeone used your referral code!\n+1 Referral Point",
                    parse_mode="Markdown"
                )
            except:
                pass
    
    combined_msg = (
        f"🔱 <b>TEAM X BOMBER v3.0</b> 🔱\n\n"
        f"{E['zap']} <b>Version:</b> 3.0 | <b>Status:</b> ACTIVE\n"
        f"{E['shield']} <b>Protection:</b> ENABLED\n"
        f"{E['satellite']} <b>APIs:</b> 60+ Connected\n"
        f"{E['robot']} <b>Workers:</b> {MAX_WORKERS} Threads\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{E['lock']} <b>YOUR STATS:</b>\n"
        f"├ {E['bomb']} Attacks Today: {user['attacks']}/{MAX_DAILY_ATTACKS}\n"
        f"├ {E['phone']} Total SMS Sent: {user['total_sms']}\n"
        f"├ {E['alien']} Referrals: {user['referrals']}\n"
        f"├ {E['key']} Code: <code>{user['referral_code']}</code>\n"
        f"└ {E['star']} Joined: {user['join_date']}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{E['warning']} <b>LEGAL DISCLAIMER</b>\n\n"
        f"⚖️ This tool is for <b>EDUCATIONAL PURPOSES ONLY</b>\n"
        f"🛡️ Use only on your own numbers\n"
        f"🚫 Misuse may result in legal consequences\n"
        f"🔒 All activities are logged\n\n"
        f"{E['ghost']} <i>Use responsibly...</i>"
    )

    bot.send_message(chat_id, combined_msg, reply_markup=main_menu_keyboard(), parse_mode="HTML")

@bot.message_handler(commands=['admin'])
def admin_panel(message):
    chat_id = message.chat.id
    if chat_id not in ADMIN_IDS:
        bot.send_message(chat_id, f"{E['lock']} ACCESS DENIED", parse_mode="Markdown")
        return
    
    stats = db.get_stats()
    admin_text = (
        f"👑 <b>ADMIN CONTROL PANEL</b>\n\n"
        f"📊 <b>System Stats:</b>\n"
        f"├ 👥 Total Users: {stats['total_users']}\n"
        f"├ 💣 Total Attacks: {stats['total_attacks']}\n"
        f"├ 📨 Total SMS: {stats['total_sms']}\n"
        f"└ ⛔ Banned: {stats['banned_users']}\n\n"
        f"🔧 <b>Commands:</b>\n"
        f"/ban [user_id] - Ban user\n"
        f"/unban [user_id] - Unban user\n"
        f"/broadcast - Send message to all users"
    )
    bot.send_message(chat_id, admin_text, parse_mode="HTML")

@bot.message_handler(commands=['ban'])
def ban_user(message):
    chat_id = message.chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    try:
        target_id = int(message.text.split()[1])
        db.ban_user(target_id)
        bot.send_message(chat_id, f"{E['check']} User {target_id} banned!")
        try:
            bot.send_message(target_id, f"{E['skull']} YOU HAVE BEEN BANNED!\nContact admin for appeal.")
        except:
            pass
    except:
        bot.send_message(chat_id, f"{E['cross']} Usage: /ban [user_id]")

@bot.message_handler(commands=['unban'])
def unban_user(message):
    chat_id = message.chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    try:
        target_id = int(message.text.split()[1])
        db.unban_user(target_id)
        bot.send_message(chat_id, f"{E['check']} User {target_id} unbanned!")
    except:
        bot.send_message(chat_id, f"{E['cross']} Usage: /unban [user_id]")

@bot.message_handler(commands=['broadcast'])
def broadcast(message):
    chat_id = message.chat.id
    if chat_id not in ADMIN_IDS:
        return
    
    if message.text.strip() == '/broadcast':
        msg = bot.send_message(
            chat_id,
            f"📢 <b>BROADCAST MODE</b>\n\n"
            f"এখন তুমি যে মেসেজ পাঠাবে, সেটাই সব ইউজারের কাছে চলে যাবে!\n"
            f"মেসেজ লিখে পাঠাও:",
            parse_mode="HTML"
        )
        bot.register_next_step_handler(msg, process_broadcast_message)
    else:
        msg_text = message.text.replace('/broadcast ', '', 1)
        if msg_text:
            send_broadcast_to_all(chat_id, msg_text)
        else:
            msg = bot.send_message(
                chat_id,
                f"📢 <b>BROADCAST MODE</b>\n\n"
                f"এখন তুমি যে মেসেজ পাঠাবে, সেটাই সব ইউজারের কাছে চলে যাবে!\n"
                f"মেসেজ লিখে পাঠাও:",
                parse_mode="HTML"
            )
            bot.register_next_step_handler(msg, process_broadcast_message)

def process_broadcast_message(message):
    chat_id = message.chat.id
    if chat_id not in ADMIN_IDS:
        return
    msg_text = message.text.strip()
    send_broadcast_to_all(chat_id, msg_text)

def send_broadcast_to_all(admin_chat_id, message_text):
    users = db.data["users"]
    count = 0
    failed = 0
    
    status_msg = bot.send_message(
        admin_chat_id,
        f"📤 <b>Broadcasting...</b>\n\n"
        f"⏳ Sending to {len(users)} users...\n"
        f"{progress_bar(0)}",
        parse_mode="HTML"
    )
    
    total_users = len(users)
    for i, user_id in enumerate(users):
        try:
            broadcast_msg = (
                f"📢 <b>BROADCAST MESSAGE</b>\n\n"
                f"{message_text}\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🔱 <b>Team X Bomber</b>"
            )
            bot.send_message(user_id, broadcast_msg, parse_mode="HTML")
            count += 1
        except:
            failed += 1
        
        if (i + 1) % 5 == 0 or i == total_users - 1:
            progress = ((i + 1) / total_users) * 100
            try:
                bot.edit_message_text(
                    f"📤 <b>Broadcasting...</b>\n\n"
                    f"⏳ Sent: {count} | Failed: {failed}\n"
                    f"{progress_bar(progress)}",
                    chat_id=admin_chat_id,
                    message_id=status_msg.message_id,
                    parse_mode="HTML"
                )
            except:
                pass
        
        time.sleep(0.05)
    
    bot.edit_message_text(
        f"✅ <b>BROADCAST COMPLETED!</b>\n\n"
        f"📤 <b>Message:</b> {message_text[:50]}...\n"
        f"✅ <b>Sent:</b> {count} users\n"
        f"❌ <b>Failed:</b> {failed} users\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🔱 <b>Team X Bomber</b>",
        chat_id=admin_chat_id,
        message_id=status_msg.message_id,
        parse_mode="HTML"
    )

# ================ MAIN MESSAGE HANDLER ================
@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    chat_id = message.chat.id
    text = message.text.strip()
    
    # 🔧 ফিক্স: কীবোর্ড বাটন না হলে ইগনোর (নাম্বার ইনপুট ইত্যাদির জন্য)
    
    # Main Menu Options
    if "LAUNCH ATTACK" in text:
        can_attack, msg = db.can_attack(chat_id)
        if not can_attack:
            bot.send_message(chat_id, msg, reply_markup=main_menu_keyboard())
            return
        
        attack_prompt = (
            f"🎯 <b>TARGET ACQUISITION</b>\n\n"
            f"Enter target phone number:\n"
            f"Format: <code>01XXXXXXXXX</code>\n"
            f"Example: <code>01912345678</code>\n\n"
            f"{E['warning']} <i>Educational Use Only!</i>"
        )
        msg = bot.send_message(chat_id, attack_prompt, reply_markup=back_keyboard(), parse_mode="HTML")
        bot.register_next_step_handler(msg, process_phone_number)
    
    elif "SYSTEM INFO" in text:
        info_text = (
            f"📡 <b>SYSTEM SPECIFICATIONS</b>\n\n"
            f"⚡ <b>Total APIs:</b> 60+\n"
            f"🏢 <b>Platforms:</b> E-commerce, Telecom, Education\n"
            f"💻 <b>Thread Workers:</b> {MAX_WORKERS}\n"
            f"🔄 <b>Attack Modes:</b> Normal/Heavy/Extreme\n"
            f"🛡️ <b>Protection:</b> Rate Limiting + Cooldown\n"
            f"👥 <b>Referral System:</b> Active\n\n"
            f"📡 <b>Connected Services:</b>\n"
            f"├ 🛒 Daraz, Foodpanda, Pathao\n"
            f"├ 🏪 Chaldal, Shwapno, Meena Bazar\n"
            f"├ 📱 Robi, Airtel, Grameenphone\n"
            f"├ 📚 Rokomari, Shikho, Ghoori\n"
            f"├ 🎬 Bioscope, Chorki, Deepto Play\n"
            f"└ 💊 Lazz Pharma, Medeasy, Osudpotro\n\n"
            f"⛧ <i>Powered by Team X</i>"
        )
        bot.send_message(chat_id, info_text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    
    elif "REFERRAL" in text:
        user = db.get_user(chat_id)
        ref_link = f"https://t.me/SMS_BOMBER_TEAM_xBot?start=ref_{user['referral_code']}"
        
        ref_text = (
            f"👽 <b>REFERRAL PROGRAM</b>\n\n"
            f"🔑 <b>Your Code:</b> <code>{user['referral_code']}</code>\n"
            f"👥 <b>Total Referrals:</b> {user['referrals']}\n"
            f"🔗 <b>Your Link:</b>\n{ref_link}\n\n"
            f"💰 <b>REWARDS:</b>\n"
            f"├ {E['star']} 1 Referrals = +10 Daily Attacks\n"
            f"├ {E['diamond']} 5 Referrals = Remove Cooldown\n"
            f"└ {E['crown']} 10 Referrals = Premium Access\n\n"
            f"<i>Share your code and earn rewards!</i>"
        )
        bot.send_message(chat_id, ref_text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    
    elif "MY STATS" in text:
        user = db.get_user(chat_id)
        stats = db.get_stats()
        
        stats_text = (
            f"📊 <b>STATISTICS</b>\n\n"
            f"🌐 <b>GLOBAL:</b>\n"
            f"├ 👥 Users: {stats['total_users']}\n"
            f"├ 💣 Attacks: {stats['total_attacks']}\n"
            f"├ 📨 SMS Sent: {stats['total_sms']}\n"
            f"└ ⛔ Banned: {stats['banned_users']}\n\n"
            f"📊 <b>YOUR STATS:</b>\n"
            f"├ 📨 SMS Sent: {user['total_sms']}\n"
            f"├ 👥 Referrals: {user['referrals']}\n"
            f"├ 💣 Attacks Today: {user['attacks']}/{MAX_DAILY_ATTACKS}\n"
            f"└ 📅 Joined: {user['join_date']}"
        )
        bot.send_message(chat_id, stats_text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    
    elif "BACK TO MENU" in text:
        start_command(message)
    
    # 🔧 ফিক্স: Attack Mode Selection - শুধু কীবোর্ড বাটন চেক
    elif text == f"{E['zap']} NORMAL (1x)":
        if "phone" in user_data.get(chat_id, {}):
            start_attack(chat_id, 1, "NORMAL")
        else:
            bot.send_message(chat_id, f"{E['cross']} Enter phone number first!", reply_markup=main_menu_keyboard())
    
    elif text == f"{E['fire']} HEAVY (5x)":
        if "phone" in user_data.get(chat_id, {}):
            start_attack(chat_id, 5, "HEAVY")
        else:
            bot.send_message(chat_id, f"{E['cross']} Enter phone number first!", reply_markup=main_menu_keyboard())
    
    elif text == f"{E['skull']} EXTREME (10x)":
        if "phone" in user_data.get(chat_id, {}):
            start_attack(chat_id, 10, "EXTREME")
        else:
            bot.send_message(chat_id, f"{E['cross']} Enter phone number first!", reply_markup=main_menu_keyboard())
    
    elif text == f"{E['ghost']} CUSTOM":
        if "phone" in user_data.get(chat_id, {}):
            custom_prompt = (
                f"🔢 <b>CUSTOM LOOPS</b>\n\n"
                f"Enter number of loops (1-100):\n"
                f"Expected SMS: 60+ × loops"
            )
            msg = bot.send_message(chat_id, custom_prompt, reply_markup=back_keyboard(), parse_mode="HTML")
            bot.register_next_step_handler(msg, process_custom_loops)
        else:
            bot.send_message(chat_id, f"{E['cross']} Enter phone number first!", reply_markup=main_menu_keyboard())

# Store user data temporarily
user_data = {}

def process_phone_number(message):
    chat_id = message.chat.id
    text = message.text.strip()
    
    # 🔧 ফিক্স: "BACK TO MENU" চেক
    if "BACK TO MENU" in text:
        start_command(message)
        return
    
    phone = text
    
    if len(phone) < 10 or len(phone) > 14:
        bot.send_message(chat_id, f"{E['cross']} Invalid number! Use 01XXXXXXXXX format", reply_markup=main_menu_keyboard())
        return
    
    user_data[chat_id] = {"phone": phone}
    
    mode_msg = (
        f"🎯 <b>TARGET:</b> <code>{phone}</code>\n\n"
        f"<b>SELECT ATTACK MODE:</b>\n\n"
        f"{E['zap']} <b>NORMAL (1x)</b> = 60+ SMS\n"
        f"{E['fire']} <b>HEAVY (5x)</b> = 300+ SMS\n"
        f"{E['skull']} <b>EXTREME (10x)</b> = 600+ SMS\n"
        f"{E['ghost']} <b>CUSTOM</b> = Your Choice"
    )
    bot.send_message(chat_id, mode_msg, reply_markup=attack_mode_keyboard(), parse_mode="HTML")

def process_custom_loops(message):
    chat_id = message.chat.id
    text = message.text.strip()
    
    # 🔧 ফিক্স: "BACK TO MENU" এবং কীবোর্ড বাটন চেক
    if "BACK TO MENU" in text:
        start_command(message)
        return
    
    # 🔧 ফিক্স: যদি কীবোর্ড বাটন প্রেস করে তাহলে ইগনোর
    if is_keyboard_button(text):
        bot.send_message(chat_id, f"{E['cross']} Please enter a number, not a button!", reply_markup=attack_mode_keyboard())
        # আবার জিজ্ঞাসা
        msg = bot.send_message(chat_id, "Enter number of loops (1-100):", reply_markup=back_keyboard())
        bot.register_next_step_handler(msg, process_custom_loops)
        return
    
    try:
        loop_count = int(text)
        if loop_count < 1 or loop_count > 100:
            bot.send_message(chat_id, f"{E['cross']} Enter between 1-100!", reply_markup=attack_mode_keyboard())
            return
        start_attack(chat_id, loop_count, "CUSTOM")
    except ValueError:
        bot.send_message(chat_id, f"{E['cross']} Invalid number! Please enter digits only.", reply_markup=attack_mode_keyboard())

def start_attack(chat_id, loop_count, mode_name):
    phone = user_data.get(chat_id, {}).get("phone")
    if not phone:
        bot.send_message(chat_id, f"{E['cross']} Error! Start over with /start", reply_markup=main_menu_keyboard())
        return
    
    try:
        user_info = bot.get_chat(chat_id)
        username = user_info.username or "N/A"
        first_name = user_info.first_name or "N/A"
    except:
        username = "N/A"
        first_name = "N/A"
    
    db.log_attack(chat_id, username, first_name, phone, mode_name, loop_count)
    send_attack_notification_to_admin(chat_id, username, first_name, phone, mode_name, loop_count)
    
    attack_msg = (
        f"💣 <b>ATTACK INITIATED!</b>\n\n"
        f"📱 <b>Target:</b> <code>{phone}</code>\n"
        f"🔄 <b>Loops:</b> {loop_count}x\n"
        f"📊 <b>Expected:</b> ~{60 * loop_count} SMS\n"
        f"⏳ <b>Status:</b> PROCESSING...\n\n"
        f"{progress_bar(0)}"
    )
    
    msg = bot.send_message(chat_id, attack_msg, parse_mode="HTML")
    progress_msg_id = msg.message_id
    
    def attack_thread():
        bomber = BomberAPI(phone, loop_count=loop_count, max_workers=MAX_WORKERS)
        total_success = 0
        total_fail = 0
        
        for i in range(loop_count):
            success, fail = bomber.run_batch(i+1)
            total_success += success
            total_fail += fail
            progress = ((i+1) / loop_count) * 100
            
            progress_msg = (
                f"💣 <b>ATTACK IN PROGRESS...</b>\n\n"
                f"📱 <b>Target:</b> <code>{phone}</code>\n"
                f"🔄 <b>Batch:</b> {i+1}/{loop_count}\n"
                f"✅ <b>Success:</b> {total_success}\n"
                f"❌ <b>Failed:</b> {total_fail}\n"
                f"📊 <b>Progress:</b> {progress_bar(progress)}"
            )
            
            try:
                bot.edit_message_text(progress_msg, chat_id=chat_id, message_id=progress_msg_id, parse_mode="HTML")
            except:
                pass
            
            if i < loop_count - 1:
                time.sleep(0.5)
        
        total = total_success + total_fail
        success_rate = (total_success / total * 100) if total > 0 else 0
        
        db.record_attack(chat_id, total)
        send_attack_complete_to_admin(chat_id, username, first_name, phone, mode_name, loop_count, total, success_rate)
        
        final_msg = (
            f"✅ <b>ATTACK COMPLETED!</b>\n\n"
            f"📱 <b>Target:</b> <code>{phone}</code>\n"
            f"🔄 <b>Total Loops:</b> {loop_count}\n"
            f"✅ <b>Total Success:</b> {total_success}\n"
            f"❌ <b>Total Failed:</b> {total_fail}\n"
            f"📊 <b>Success Rate:</b> {success_rate:.1f}%\n"
            f"💣 <b>Total SMS Sent:</b> {total}\n\n"
            f"🔱 <b>TEAM X BOMBER - MISSION ACCOMPLISHED!</b>"
        )
        
        try:
            bot.edit_message_text(final_msg, chat_id=chat_id, message_id=progress_msg_id, parse_mode="HTML")
        except:
            bot.send_message(chat_id, final_msg, parse_mode="HTML")
        
        bot.send_message(
            chat_id,
            f"{E['ghost']} What's next?",
            reply_markup=main_menu_keyboard()
        )
    
    thread = threading.Thread(target=attack_thread)
    thread.start()

# ================ MAIN ================
def main():
    print("""
╔══════════════════════════════════════╗
║     ☠️  TEAM X BOMBER v3.0  ☠️      ║
║     Telegram SMS Bomber Bot         ║
║     Sadhan Chakma Bombing Zone      ║
╚══════════════════════════════════════╝
    
    ⚡ Features:
    ├─ 60+ APIs Connected
    ├─ Multi-threaded Attack
    ├─ Referral System
    ├─ Rate Limiting Protection
    └─ Hacker-themed UI
    
    ⚠️  For Educational Purposes Only!
    """)
    
    print(f"\n✅ Bot Token: {BOT_TOKEN[:10]}...{BOT_TOKEN[-5:]}")
    print("🤖 Bot is starting...")
    print("📡 Waiting for commands...\n")
    
    try:
        bot.infinity_polling(timeout=10, long_polling_timeout=5)
    except Exception as e:
        print(f"❌ Error: {e}")
        time.sleep(5)
        bot.polling()

if __name__ == "__main__":
    main()
