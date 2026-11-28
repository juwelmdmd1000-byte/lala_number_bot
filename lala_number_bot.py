import telebot
from telebot import types
import requests
import sqlite3
import time
import threading
import os
from flask import Flask

# ================= কনফিগারেশন (নিজের তথ্য বসাও) =================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9025768785:AAEMRPDKgr_CR-AGm3OKy1Ocz4WCZ3MVvs4")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "123456789"))

# mknetworkbd API তথ্য
API_KEY = os.environ.get("API_KEY", "YOUR_MKNETWORK_API_KEY")
BASE_URL = "https://mknetworkbd.com/stubs/handler_api.php"

# চ্যানেল ও গ্রুপ তথ্য (বটকে অবশ্যই চ্যানেল ও গ্রুপে এডমিন বানাতে হবে)
CHANNEL_NAME = "Lala Method"
CHANNEL_USERNAME = "@lalamethod_77"
CHANNEL_LINK = "https://t.me/lalamethod_77"
OTP_GROUP_ID = int(os.environ.get("OTP_GROUP_ID", "-1001234567890"))
OTP_GROUP_LINK = "https://t.me/your_otp_group"
SUPPORT_LINK = "https://t.me/your_support_username"

# রিওয়ার্ড ও উইথড্র নিয়ম
OTP_REWARD = 0.20
MIN_WITHDRAW = 20.00
# =================================================================

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# ডাটাবেস সেটআপ
conn = sqlite3.connect("lala_number_bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    balance REAL DEFAULT 0.0,
    total_otp INTEGER DEFAULT 0,
    is_banned INTEGER DEFAULT 0
)""")

cursor.execute("""CREATE TABLE IF NOT EXISTS active_orders (
    order_id TEXT PRIMARY KEY,
    user_id INTEGER,
    number TEXT,
    country TEXT,
    service TEXT,
    created_at REAL
)""")

cursor.execute("""CREATE TABLE IF NOT EXISTS withdrawals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    amount REAL,
    method TEXT,
    number TEXT,
    status TEXT DEFAULT 'Pending'
)""")
conn.commit()

# ================= হেল্পার ফাংশন =================
def get_user(user_id, name="User"):
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        cursor.execute(
            "INSERT INTO users (user_id, name, balance, total_otp, is_banned) VALUES (?, ?, 0.0, 0, 0)",
            (user_id, name)
        )
        conn.commit()
        return (user_id, name, 0.0, 0, 0)
    return user

def is_user_banned(user_id):
    user = get_user(user_id)
    return user[4] == 1

def check_channel_membership(user_id):
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ["member", "administrator", "creator"]
    except Exception:
        return False

def send_force_join(chat_id, name):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton(f"📢 {CHANNEL_NAME}", url=CHANNEL_LINK),
        types.InlineKeyboardButton("✅ Verify", callback_data="verify_join")
    )
    bot.send_message(
        chat_id,
        f"👋 স্বাগতম <b>{name}</b>!\n\n"
        f"বটটি স্টার্ট করতে হলে আপনাকে অবশ্যই আমাদের <b>{CHANNEL_NAME}</b> চ্যানেলে জয়েন করতে হবে।\n"
        f"নিচের চ্যানেল বাটনে ক্লিক করে জয়েন করুন এবং তারপর <b>Verify</b> বাটনে চাপ দিন 👇",
        reply_markup=markup
    )

def send_welcome_menu(chat_id, name):
    bot.send_message(
        chat_id,
        f"🎉 স্বাগতম <b>{name}</b>!\n\n"
        f"✅ বটটি সম্পূর্ণ <b>FREE</b>! আনলিমিটেড নম্বর নিন।\n"
        f"💸 প্রতিটি সফল OTP রিসিভে পাবেন <b>{OTP_REWARD:.2f} টাকা</b> (সর্বনিম্ন উইথড্র <b>{MIN_WITHDRAW:.0f} টাকা</b>)।\n\n"
        f"নিচের মেনু ব্যবহার করুন 👇",
        reply_markup=main_menu()
    )

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("🟢 GET NUMBER"),
        types.KeyboardButton("👤 MY ACCOUNT"),
        types.KeyboardButton("📊 LIVE TRAFFIC"),
        types.KeyboardButton("🎧 LIVE SUPPORT"),
        types.KeyboardButton("💰 WITHDRAW"),
        types.KeyboardButton("⚙️ SET CHECKER")
    )
    markup.add(types.KeyboardButton("📢 JOIN CHANNEL"))
    return markup

# ================= /start ও চ্যানেল ভেরিফিকেশন =================
@bot.message_handler(commands=["start"])
def start_cmd(message):
    user_id = message.from_user.id
    name = message.from_user.first_name or "User"
    get_user(user_id, name)

    if is_user_banned(user_id):
        bot.send_message(user_id, "🚫 আপনাকে এই বট ব্যবহার করা থেকে ব্যান করা হয়েছে।")
        return

    if not check_channel_membership(user_id):
        send_force_join(user_id, name)
        return

    send_welcome_menu(user_id, name)

@bot.callback_query_handler(func=lambda call: call.data == "verify_join")
def verify_join_cb(call):
    user_id = call.from_user.id
    name = call.from_user.first_name or "User"

    if is_user_banned(user_id):
        bot.answer_callback_query(call.id, "🚫 আপনি ব্যান হয়েছেন!", show_alert=True)
        return

    if check_channel_membership(user_id):
        bot.answer_callback_query(call.id, "✅ চ্যানেল জয়েন ভেরিফাইড!")
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass
        send_welcome_menu(call.message.chat.id, name)
    else:
        bot.answer_callback_query(
            call.id,
            f"❌ আপনি এখনো {CHANNEL_NAME} চ্যানেলে জয়েন করেননি! আগে জয়েন করে Verify চাপুন।",
            show_alert=True
        )

# ================= GET NUMBER (৩টি করে আনলিমিটেড নম্বর) =================
@bot.message_handler(func=lambda m: m.text == "🟢 GET NUMBER")
def select_country(message):
    if is_user_banned(message.from_user.id):
        return
    if not check_channel_membership(message.from_user.id):
        return send_force_join(message.chat.id, message.from_user.first_name or "User")

    markup = types.InlineKeyboardMarkup(row_width=2)
    countries = [
        ("🇨🇮 Côte d'Ivoire (CI)", "ci"),
        ("🇹🇬 Togo (TG)", "tg"),
        ("🇲🇱 Mali (ML)", "ml"),
        ("🇬🇳 Guinea (GN)", "gn"),
        ("🇧🇯 Benin (BJ)", "bj"),
        ("🇲🇬 Madagascar (MG)", "mg")
    ]
    markup.add(*[types.InlineKeyboardButton(label, callback_data=f"getnum_{code}") for label, code in countries])
    bot.send_message(message.chat.id, "🌍 <b>দেশের নাম সিলেক্ট করুন (সম্পূর্ণ ফ্রি):</b>", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("getnum_"))
def get_three_numbers(call):
    user_id = call.from_user.id
    if is_user_banned(user_id):
        return
    if not check_channel_membership(user_id):
        return send_force_join(call.message.chat.id, call.from_user.first_name or "User")

    code = call.data.split("_")[1]
    country_map = {
        "ci": "🇨🇮 CÔTE D'IVOIRE (CI)",
        "tg": "🇹🇬 TOGO (TG)",
        "ml": "🇲🇱 MALI (ML)",
        "gn": "🇬🇳 GUINEA (GN)",
        "bj": "🇧🇯 BENIN (BJ)",
        "mg": "🇲🇬 MADAGASCAR (MG)"
    }
    country_label = country_map.get(code, code.upper())

    bot.answer_callback_query(call.id, "⏳ ৩টি নম্বর আনা হচ্ছে...")

    fetched = []
    for _ in range(3):
        try:
            url = f"{BASE_URL}?api_key={API_KEY}&action=getNumber&service=wa&country={code}"
            resp = requests.get(url, timeout=10).text.strip()
            if "ACCESS_NUMBER" in resp:
                parts = resp.split(":")
                order_id, phone = parts[1], parts[2]
                fetched.append((order_id, phone))
                cursor.execute(
                    "INSERT OR REPLACE INTO active_orders (order_id, user_id, number, country, service, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (order_id, user_id, phone, country_label, "WhatsApp", time.time())
                )
        except Exception:
            pass
    conn.commit()

    if not fetched:
        bot.send_message(user_id, "⚠️ এই মুহূর্তে এই দেশের নম্বর পাওয়া যাচ্ছে না। অন্য দেশ বা `Change Number` চেষ্টা করুন।")
        return

    text = (
        f"<b>GET NUMBER (FREE)</b>\n"
        f"{country_label} | 🟢 <b>WHATSAPP</b>\n"
        f"💰 প্রতি OTP বোনাস: <b>{OTP_REWARD:.2f} TK</b>\n\n"
        f"👇 <i>নম্বরে ক্লিক করলে কপি করার অপশন পাবেন:</i>"
    )

    markup = types.InlineKeyboardMarkup(row_width=1)
    for _, phone in fetched:
        markup.add(types.InlineKeyboardButton(f"📋 +{phone}", callback_data=f"copy_{phone}"))
    markup.add(types.InlineKeyboardButton("🔄 Change Number", callback_data=f"getnum_{code}"))

    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)
    except Exception:
        bot.send_message(user_id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("copy_"))
def copy_phone(call):
    phone = call.data.split("_")[1]
    bot.answer_callback_query(call.id, f"+{phone}")
    bot.send_message(call.from_user.id, f"<code>+{phone}</code>")

# ================= অন্যান্য মেনু বাটন =================
@bot.message_handler(func=lambda m: m.text == "👤 MY ACCOUNT")
def my_account(message):
    if is_user_banned(message.from_user.id):
        return
    user = get_user(message.from_user.id, message.from_user.first_name or "User")
    bot.send_message(
        message.chat.id,
        f"👤 <b>আপনার একাউন্ট</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🆔 <b>ID:</b> <code>{user[0]}</code>\n"
        f"📛 <b>Name:</b> {user[1]}\n"
        f"💰 <b>Balance:</b> <code>{user[2]:.2f} TK</code>\n"
        f"📩 <b>Total OTPs:</b> {user[3]}\n"
        f"━━━━━━━━━━━━━━━━━━"
    )

@bot.message_handler(func=lambda m: m.text == "📊 LIVE TRAFFIC")
def live_traffic(message):
    if is_user_banned(message.from_user.id):
        return
    bot.send_message(
        message.chat.id,
        "📊 <b>লাইভ ট্রাফিক আপডেট</b>\n\n"
        "🟢 <b>WhatsApp</b>\n"
        "🇨🇮 Côte d'Ivoire (CI) — সক্রিয় 🔥\n"
        "🇹🇬 Togo (TG) — সক্রিয় 🔥\n"
        "🇲🇱 Mali (ML) — সক্রিয়\n"
        "🇬🇳 Guinea (GN) — সক্রিয়"
    )

@bot.message_handler(func=lambda m: m.text == "🎧 LIVE SUPPORT")
def live_support(message):
    if is_user_banned(message.from_user.id):
        return
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("💬 Contact Support", url=SUPPORT_LINK))
    bot.send_message(message.chat.id, "🎧 সাহায্যের জন্য নিচের বাটনে ক্লিক করুন:", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text == "⚙️ SET CHECKER")
def set_checker(message):
    if is_user_banned(message.from_user.id):
        return
    bot.send_message(message.chat.id, "⚙️ অটো OTP চেকার সক্রিয় আছে। কোড এলেই ব্যালেন্সে ০.২০ টাকা যোগ হবে।")

@bot.message_handler(func=lambda m: m.text == "📢 JOIN CHANNEL")
def join_channel(message):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton(f"📢 {CHANNEL_NAME}", url=CHANNEL_LINK),
        types.InlineKeyboardButton("💬 OTP Group", url=OTP_GROUP_LINK)
    )
    bot.send_message(message.chat.id, "👇 চ্যানেল ও OTP গ্রুপের লিংক:", reply_markup=markup)

# ================= WITHDRAW (সর্বনিম্ন ২০ টাকা) =================
@bot.message_handler(func=lambda m: m.text == "💰 WITHDRAW")
def withdraw_req(message):
    if is_user_banned(message.from_user.id):
        return
    user = get_user(message.from_user.id)
    if user[2] < MIN_WITHDRAW:
        bot.send_message(
            message.chat.id,
            f"❌ উইথড্র করতে কমপক্ষে <b>{MIN_WITHDRAW:.2f} TK</b> থাকতে হবে।\n"
            f"💰 আপনার বর্তমান ব্যালেন্স: <b>{user[2]:.2f} TK</b>"
        )
        return

    msg = bot.send_message(
        message.chat.id,
        f"💰 আপনার ব্যালেন্স: <b>{user[2]:.2f} TK</b>\n\n"
        f"লিখুন: <code>মাধ্যম নাম্বার পরিমাণ</code>\n"
        f"উদাহরণ: <code>Bkash 01700000000 20</code>"
    )
    bot.register_next_step_handler(msg, save_withdraw)

def save_withdraw(message):
    try:
        method, number, amount_str = message.text.split()
        amount = float(amount_str)
        user = get_user(message.from_user.id)

        if amount < MIN_WITHDRAW or amount > user[2]:
            bot.send_message(message.chat.id, "❌ পরিমাণ সঠিক নয় বা ব্যালেন্সের চেয়ে বেশি।")
            return

        cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (amount, message.from_user.id))
        cursor.execute(
            "INSERT INTO withdrawals (user_id, amount, method, number, status) VALUES (?, ?, ?, ?, 'Pending')",
            (message.from_user.id, amount, method, number)
        )
        wid = cursor.lastrowid
        conn.commit()

        bot.send_message(message.chat.id, "✅ উইথড্র রিকোয়েস্ট জমা হয়েছে। এডমিন অনুমোদনের অপেক্ষায় থাকুন।")

        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("✅ Approve", callback_data=f"wapp_{wid}"),
            types.InlineKeyboardButton("❌ Reject", callback_data=f"wrej_{wid}")
        )
        bot.send_message(
            ADMIN_ID,
            f"🔔 <b>নতুন উইথড্র রিকোয়েস্ট (#{wid})</b>\n"
            f"👤 User ID: <code>{message.from_user.id}</code>\n"
            f"💳 Method: <b>{method}</b>\n"
            f"📱 Number: <code>{number}</code>\n"
            f"💵 Amount: <b>{amount:.2f} TK</b>",
            reply_markup=markup
        )
    except Exception:
        bot.send_message(message.chat.id, "❌ ভুল ফরম্যাট! আবার <b>💰 WITHDRAW</b> চাপুন।")

# ================= অটো OTP চেকার ও গ্রুপ লগ =================
def otp_watcher():
    while True:
        try:
            cursor.execute("SELECT order_id, user_id, number, country, service, created_at FROM active_orders")
            orders = cursor.fetchall()
            for order_id, user_id, number, country, service, created_at in orders:
                if time.time() - created_at > 900:
                    cursor.execute("DELETE FROM active_orders WHERE order_id = ?", (order_id,))
                    conn.commit()
                    continue

                url = f"{BASE_URL}?api_key={API_KEY}&action=getStatus&id={order_id}"
                resp = requests.get(url, timeout=10).text.strip()
                if "STATUS_OK" in resp:
                    otp = resp.split(":", 1)[1]
                    cursor.execute(
                        "UPDATE users SET balance = balance + ?, total_otp = total_otp + 1 WHERE user_id = ?",
                        (OTP_REWARD, user_id)
                    )
                    cursor.execute("DELETE FROM active_orders WHERE order_id = ?", (order_id,))
                    conn.commit()

                    bot.send_message(
                        user_id,
                        f"🎉 <b>OTP এসেছে!</b>\n"
                        f"🌍 Country: {country}\n"
                        f"📱 Number: <code>+{number}</code>\n"
                        f"🔑 Code: <code>{otp}</code>\n"
                        f"💰 যোগ হয়েছে: <b>+{OTP_REWARD:.2f} TK</b>"
                    )

                    masked = f"+{number[:-3]}XXX" if len(number) > 3 else f"+{number}"
                    bot.send_message(
                        OTP_GROUP_ID,
                        f"📩 <b>NEW OTP LOG</b>\n"
                        f"🌍 Country: {country}\n"
                        f"📱 Number: <code>{masked}</code>\n"
                        f"🔑 OTP: <code>{otp}</code>\n"
                        f"💸 Reward: <b>{OTP_REWARD:.2f} TK</b>"
                    )
        except Exception:
            pass
        time.sleep(5)

# ================= এডমিন কন্ট্রোল প্যানেল (/admin) =================
@bot.message_handler(commands=["admin"])
def admin_cmd(message):
    if message.from_user.id != ADMIN_ID:
        return

    cursor.execute("SELECT COUNT(*), COALESCE(SUM(balance), 0), COALESCE(SUM(total_otp), 0) FROM users")
    total_users, total_bal, total_otps = cursor.fetchone()

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📢 Broadcast", callback_data="adm_bcast"),
        types.InlineKeyboardButton("💳 API Balance", callback_data="adm_apibal"),
        types.InlineKeyboardButton("➕ Add Balance", callback_data="adm_add"),
        types.InlineKeyboardButton("➖ Cut Balance", callback_data="adm_cut"),
        types.InlineKeyboardButton("🚫 Ban User", callback_data="adm_ban"),
        types.InlineKeyboardButton("✅ Unban User", callback_data="adm_unban")
    )

    bot.send_message(
        ADMIN_ID,
        f"👑 <b>ADMIN PANEL</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👥 Total Users: <b>{total_users}</b>\n"
        f"📩 Total OTPs: <b>{total_otps}</b>\n"
        f"💰 Total User Balance: <b>{total_bal:.2f} TK</b>\n"
        f"━━━━━━━━━━━━━━━━━━",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith(("adm_", "wapp_", "wrej_")))
def admin_actions(call):
    if call.from_user.id != ADMIN_ID:
        return

    data = call.data
    if data == "adm_apibal":
        try:
            resp = requests.get(f"{BASE_URL}?api_key={API_KEY}&action=getBalance", timeout=10).text.strip()
            bot.answer_callback_query(call.id, f"API: {resp}", show_alert=True)
        except Exception:
            bot.answer_callback_query(call.id, "❌ API চেক করা যায়নি", show_alert=True)

    elif data == "adm_bcast":
        msg = bot.send_message(ADMIN_ID, "📢 ব্রডকাস্ট মেসেজটি লিখুন:")
        bot.register_next_step_handler(msg, run_broadcast)

    elif data == "adm_add":
        msg = bot.send_message(ADMIN_ID, "লিখুন: <code>UserID Amount</code>")
        bot.register_next_step_handler(msg, lambda m: change_bal(m, "add"))

    elif data == "adm_cut":
        msg = bot.send_message(ADMIN_ID, "লিখুন: <code>UserID Amount</code>")
        bot.register_next_step_handler(msg, lambda m: change_bal(m, "cut"))

    elif data == "adm_ban":
        msg = bot.send_message(ADMIN_ID, "ব্যান করতে <code>UserID</code> লিখুন:")
        bot.register_next_step_handler(msg, lambda m: set_ban(m, 1))

    elif data == "adm_unban":
        msg = bot.send_message(ADMIN_ID, "আনব্যান করতে <code>UserID</code> লিখুন:")
        bot.register_next_step_handler(msg, lambda m: set_ban(m, 0))

    elif data.startswith("wapp_"):
        wid = int(data.split("_")[1])
        cursor.execute("SELECT user_id, amount FROM withdrawals WHERE id = ? AND status = 'Pending'", (wid,))
        row = cursor.fetchone()
        if row:
            cursor.execute("UPDATE withdrawals SET status = 'Approved' WHERE id = ?", (wid,))
            conn.commit()
            bot.edit_message_text(f"✅ উইথড্র #{wid} Approved হয়েছে।", ADMIN_ID, call.message.message_id)
            bot.send_message(row[0], f"🎉 আপনার <b>{row[1]:.2f} TK</b> উইথড্র সফল হয়েছে।")

    elif data.startswith("wrej_"):
        wid = int(data.split("_")[1])
        cursor.execute("SELECT user_id, amount FROM withdrawals WHERE id = ? AND status = 'Pending'", (wid,))
        row = cursor.fetchone()
        if row:
            cursor.execute("UPDATE withdrawals SET status = 'Rejected' WHERE id = ?", (wid,))
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (row[1], row[0]))
            conn.commit()
            bot.edit_message_text(f"❌ উইথড্র #{wid} Rejected এবং ব্যালেন্স ফেরত দেওয়া হয়েছে।", ADMIN_ID, call.message.message_id)
            bot.send_message(row[0], f"⚠️ আপনার <b>{row[1]:.2f} TK</b> উইথড্র বাতিল হয়ে ব্যালেন্স ফেরত এসেছে।")

def run_broadcast(message):
    cursor.execute("SELECT user_id FROM users WHERE is_banned = 0")
    users = cursor.fetchall()
    sent = 0
    for (uid,) in users:
        try:
            bot.send_message(uid, f"📢 <b>নোটিশ:</b>\n\n{message.text}")
            sent += 1
        except Exception:
            pass
    bot.send_message(ADMIN_ID, f"✅ {sent} জন ইউজারের কাছে মেসেজ পৌঁছেছে।")

def change_bal(message, mode):
    try:
        uid_str, amt_str = message.text.split()
        uid, amt = int(uid_str), float(amt_str)
        get_user(uid)
        if mode == "add":
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amt, uid))
            bot.send_message(ADMIN_ID, f"✅ {uid} এর ব্যালেন্সে {amt:.2f} TK যোগ হয়েছে।")
            bot.send_message(uid, f"🎁 আপনার ব্যালেন্সে <b>+{amt:.2f} TK</b> যোগ হয়েছে।")
        else:
            cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (amt, uid))
            bot.send_message(ADMIN_ID, f"✅ {uid} এর ব্যালেন্স থেকে {amt:.2f} TK কাটা হয়েছে।")
        conn.commit()
    except Exception:
        bot.send_message(ADMIN_ID, "❌ ভুল ফরম্যাট!")

def set_ban(message, status):
    try:
        uid = int(message.text.strip())
        get_user(uid)
        cursor.execute("UPDATE users SET is_banned = ? WHERE user_id = ?", (status, uid))
        conn.commit()
        if status == 1:
            bot.send_message(ADMIN_ID, f"🚫 ইউজার <code>{uid}</code> ব্যান করা হয়েছে।")
        else:
            bot.send_message(ADMIN_ID, f"✅ ইউজার <code>{uid}</code> আনব্যান করা হয়েছে।")
    except Exception:
        bot.send_message(ADMIN_ID, "❌ সঠিক User ID দিন।")

# ================= Render ২৪/৭ ওয়েব সার্ভার ও পোলিং =================
web_app = Flask(__name__)

@web_app.route("/")
def index():
    return "LALA NUMBER BOT is alive!"

def run_bot():
    threading.Thread(target=otp_watcher, daemon=True).start()
    bot.infinity_polling(skip_pending=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)
