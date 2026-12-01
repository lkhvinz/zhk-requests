import sqlite3

conn = sqlite3.connect("requests.db")
cur = conn.cursor()
cur.execute("ALTER TABLE requests ADD COLUMN user_id INTEGER")
conn.commit()
conn.close()