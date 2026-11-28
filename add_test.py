import sqlite3

conn = sqlite3.connect("requests.db")
cur = conn.cursor()
cur.execute("INSERT INTO requests (full_name, apartment, phone) VALUES (?, ?, ?)", ("Алия", "67", "87717717171"))
conn.commit()
cur.execute("SELECT * FROM requests")
rows = cur.fetchall()
for row in rows: print(row)
conn.close()