# seed_fake.py
import sqlite3, random, datetime

DB = "fightclub.db"
DAY = "2025-09-08"   # change if you want; just match the URL you open

N_USERS = 500  # number of fake players to create

con = sqlite3.connect(DB)
cur = con.cursor()
cur.execute("PRAGMA journal_mode=WAL")

# 1) Insert fake users (if they don't exist yet)
users = []
for i in range(1, N_USERS+1):
    ig_id = 100000 + i
    username = f"user{i:04d}"
    # avatar generator that always returns an image:
    avatar_url = f"https://i.pravatar.cc/256?u={ig_id}"
    users.append((ig_id, username, avatar_url, DAY, DAY, 1))

cur.executemany("""
INSERT OR IGNORE INTO users(ig_id, username, avatar_url, first_seen, last_seen, is_following)
VALUES (?, ?, ?, ?, ?, ?)
""", users)

# 2) Create fake results for DAY
ids = [u[0] for u in users]
random.shuffle(ids)
results = []
for rank, ig_id in enumerate(reversed(ids), start=1):  # winner gets rank=1
    kills = random.randint(0, 20)
    death_time = round(random.random()*10, 2)
    nemesis = random.choice(ids)
    results.append((DAY, ig_id, rank, kills, death_time, nemesis))

cur.executemany("""
INSERT OR REPLACE INTO results(day, ig_id, rank, kills, death_time, nemesis)
VALUES (?, ?, ?, ?, ?, ?)
""", results)

con.commit()
con.close()
print(f"✅ Seeded {N_USERS} users and results for {DAY}")
