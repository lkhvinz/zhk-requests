import sqlite3

conn = sqlite3.connect("requests.db")
cur = conn.cursor()
cur.execute("ALTER TABLE requests ADD COLUMN status TEXT DEFAULT 'новая'")
conn.commit()
conn.close()