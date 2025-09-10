# init_db.py
import sqlite3, os
DB = "fightclub.db"
con = sqlite3.connect(DB)
cur = con.cursor()

cur.execute("""CREATE TABLE IF NOT EXISTS users(
  ig_id INTEGER PRIMARY KEY,
  username TEXT,
  avatar_url TEXT,
  first_seen TEXT,
  last_seen TEXT,
  is_following INTEGER
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS results(
  day TEXT,
  ig_id INTEGER,
  rank INTEGER,
  kills INTEGER,
  death_time REAL,
  nemesis INTEGER,
  PRIMARY KEY(day, ig_id)
)""")

con.commit()
con.close()
print("✅ Database and tables created:", DB)
