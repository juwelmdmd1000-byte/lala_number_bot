cept Exception:
            passD, f"✅ {sent} জন ইউজারের কাছে মেসেজ পৌঁছেছে।")

def change_bal(message, mode):
    try:
        cursor.execute("UPDATE users SET is_banned = ? WHERE user_id = ?", (status, uid))
        conn.commit()
