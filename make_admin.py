import sqlite3

username = input("Логин: ")
conn = sqlite3.connect("requests.db")
cur = conn.cursor()
cur.execute("UPDATE users SET role = ? WHERE username = ?", ("admin", username))
conn.commit()
if cur.rowcount == 0:
    print("Пользователь не найден")
else:
    print(f"{username} теперь admin")
conn.close()