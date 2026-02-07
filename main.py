import telebot
from telebot import types
import random
import sqlite3
import time

TOKEN = "PUT_YOUR_BOT_TOKEN_HERE"
ADMIN_ID = 123456789

bot = telebot.TeleBot(TOKEN)

# ===== DATABASE =====

conn = sqlite3.connect("data.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    balance REAL DEFAULT 0,
    ref INTEGER DEFAULT 0
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS config(
    id INTEGER PRIMARY KEY,
    bank TEXT,
    account TEXT,
    name TEXT
)""")

conn.commit()

# ===== FUNCTIONS =====

def get_user(uid):
    cur.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    if not cur.fetchone():
        cur.execute("INSERT INTO users(user_id) VALUES(?)", (uid,))
        conn.commit()

def get_balance(uid):
    cur.execute("SELECT balance FROM users WHERE user_id=?", (uid,))
    return cur.fetchone()[0]

def set_balance(uid, amount):
    cur.execute("UPDATE users SET balance=? WHERE user_id=?", (amount, uid))
    conn.commit()

# ===== START =====

@bot.message_handler(commands=['start'])
def start(msg):
    uid = msg.from_user.id
    get_user(uid)

    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("🎯 Vòng quay", "✈ Máy bay")
    kb.add("💎 Đập đá", "💰 Số dư")
    kb.add("➕ Nạp tiền", "➖ Rút tiền")

    bot.send_message(uid, "🤖 BOT GAME TELEGRAM\n\nChọn chức năng:", reply_markup=kb)

# ===== BALANCE =====

@bot.message_handler(func=lambda m: m.text == "💰 Số dư")
def balance(msg):
    uid = msg.from_user.id
    bal = get_balance(uid)
    bot.send_message(uid, f"💰 Số dư: {bal:,.0f} đ")

# ===== DEPOSIT =====

@bot.message_handler(func=lambda m: m.text == "➕ Nạp tiền")
def deposit(msg):
    cur.execute("SELECT * FROM config")
    cfg = cur.fetchone()
    if not cfg:
        bot.send_message(msg.chat.id, "❌ Chưa cấu hình ngân hàng!")
        return

    text = f"""🏦 THÔNG TIN NẠP

Ngân hàng: {cfg[1]}
Số TK: {cfg[2]}
Tên: {cfg[3]}

Nội dung: {msg.from_user.id}

Chuyển xong gửi ảnh bill cho admin!"""
    bot.send_message(msg.chat.id, text)

# ===== WITHDRAW =====

@bot.message_handler(func=lambda m: m.text == "➖ Rút tiền")
def withdraw(msg):
    msg2 = bot.send_message(msg.chat.id, "Nhập số tiền muốn rút:")
    bot.register_next_step_handler(msg2, process_withdraw)

def process_withdraw(msg):
    uid = msg.from_user.id
    try:
        amount = float(msg.text)
    except:
        bot.send_message(uid, "❌ Số không hợp lệ")
        return

    bal = get_balance(uid)
    if amount > bal:
        bot.send_message(uid, "❌ Không đủ tiền")
        return

    set_balance(uid, bal - amount)
    bot.send_message(uid, f"✅ Đã gửi yêu cầu rút {amount:,.0f}đ")
    bot.send_message(ADMIN_ID, f"💸 Yêu cầu rút:\nID: {uid}\nSố tiền: {amount:,.0f}đ")

# ===== SPIN =====

@bot.message_handler(func=lambda m: m.text == "🎯 Vòng quay")
def spin(msg):
    uid = msg.from_user.id
    prize = random.choice([0, 1000, 2000, 5000, 10000])
    bal = get_balance(uid)
    set_balance(uid, bal + prize)
    bot.send_message(uid, f"🎉 Bạn trúng: {prize:,.0f}đ")

# ===== PLANE =====

@bot.message_handler(func=lambda m: m.text == "✈ Máy bay")
def plane(msg):
    uid = msg.from_user.id
    rate = round(random.uniform(1, 5), 2)
    bot.send_message(uid, f"✈ Máy bay bay tới x{rate}")

# ===== STONE =====

@bot.message_handler(func=lambda m: m.text == "💎 Đập đá")
def stone(msg):
    uid = msg.from_user.id
    prize = random.choice([0, 500, 2000, 5000])
    bal = get_balance(uid)
    set_balance(uid, bal + prize)
    bot.send_message(uid, f"💎 Nhận: {prize:,.0f}đ")

# ===== ADMIN =====

@bot.message_handler(commands=['admin'])
def admin(msg):
    if msg.from_user.id != ADMIN_ID:
        return

    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("🏦 Set Bank", "➕ Cộng tiền")
    bot.send_message(msg.chat.id, "⚙ Admin Panel", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text == "🏦 Set Bank")
def setbank(msg):
    if msg.from_user.id != ADMIN_ID: return
    msg2 = bot.send_message(msg.chat.id, "Nhập: NGÂN_HÀNG | SỐ_TK | TÊN")
    bot.register_next_step_handler(msg2, process_setbank)

def process_setbank(msg):
    try:
        bank, acc, name = msg.text.split("|")
        cur.execute("DELETE FROM config")
        cur.execute("INSERT INTO config(bank,account,name) VALUES(?,?,?)",(bank,acc,name))
        conn.commit()
        bot.send_message(msg.chat.id,"✅ Đã cập nhật ngân hàng")
    except:
        bot.send_message(msg.chat.id,"❌ Sai định dạng")

@bot.message_handler(func=lambda m: m.text == "➕ Cộng tiền")
def addmoney(msg):
    if msg.from_user.id != ADMIN_ID: return
    msg2 = bot.send_message(msg.chat.id,"Nhập: ID | SỐ_TIEN")
    bot.register_next_step_handler(msg2, process_addmoney)

def process_addmoney(msg):
    try:
        uid, money = msg.text.split("|")
        uid = int(uid)
        money = float(money)
        get_user(uid)
        bal = get_balance(uid)
        set_balance(uid, bal + money)
        bot.send_message(msg.chat.id,"✅ Cộng tiền thành công")
    except:
        bot.send_message(msg.chat.id,"❌ Sai định dạng")

# ===== RUN =====

print("BOT IS RUNNING...")
bot.infinity_polling()


