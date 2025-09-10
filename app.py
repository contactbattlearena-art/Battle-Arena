from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
import sqlite3, os, requests
from io import BytesIO
from PIL import Image
from jinja2 import Environment

DB = "fightclub.db"
AV_DIR = "avatars"
os.makedirs(AV_DIR, exist_ok=True)

app = FastAPI()
env = Environment()

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

# ---------- Shared base template ----------
BASE_HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{{ title }}</title>
  <style>
    :root{
      --bg:#0a0a0c; --panel:#111319; --border:#23242a; --soft:#1b1d24;
      --txt:#e7e9ee; --muted:#9aa3b2; --link:#8ab4ff; --brand:#f04b4b;
      --gold:#f7c84d; --silver:#cfd7e6; --bronze:#d2996b;
      --accent: #f04b4b;
    }
    *{box-sizing:border-box}
    body{
      margin:0; background:var(--bg); color:var(--txt);
      font: 16px/1.45 system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial;
    }
    .wrap{max-width:1100px; margin:28px auto; padding:0 16px}
    .card{
      background:linear-gradient(180deg, var(--panel), var(--soft));
      border:1px solid var(--border);
      border-radius:14px; padding:18px;
      box-shadow: 0 10px 30px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.03);
    }
    h1{font-size:28px; margin:0 0 12px}
    h2{font-size:22px; margin:0 0 12px}
    a{color:var(--link); text-decoration:none}
    a:hover{text-decoration:underline}
    /* top nav */
    .topbar{display:flex; gap:12px; align-items:center; margin-bottom:18px}
    .brand{
      display:inline-flex; align-items:center; gap:10px; padding:10px 14px;
      border:1px solid var(--border); border-radius:12px; background:#12141b;
      text-decoration:none; color:var(--txt); font-weight:700; letter-spacing:.3px;
    }
    .brand .dot{width:10px; height:10px; border-radius:50%; background:var(--accent); box-shadow:0 0 16px var(--accent)}
    /* tabs / pills */
    .tabs{display:flex; gap:8px; flex-wrap:wrap}
    .pill{
      padding:8px 12px; border:1px solid var(--border); border-radius:999px;
      background:#12141b; color:var(--txt); text-decoration:none; font-weight:600;
    }
    .pill.active{background:var(--accent); border-color:transparent; color:black}
    /* search */
    .toolbar{display:flex; gap:10px; align-items:center; margin:14px 0 10px; flex-wrap:wrap}
    .search{
      flex:1 1 280px; display:flex; align-items:center; gap:8px;
      background:#0f1219; border:1px solid var(--border); padding:10px 12px; border-radius:10px;
    }
    .search input{
      background:transparent; border:0; outline:0; color:var(--txt); width:100%;
      font-size:14px;
    }
    /* table */
    table{width:100%; border-collapse:collapse; overflow:hidden; border-radius:12px}
    th,td{padding:12px 12px; border-bottom:1px solid var(--border)}
    th{background:#0d0f15; text-align:left; color:#cbd3e1; font-size:13px; letter-spacing:.3px}
    tbody tr:nth-child(odd){background:#0c0f14}
    tbody tr:hover{background:#131722}
    .avatar{border-radius:50%; vertical-align:middle}
    .player{display:flex; align-items:center; gap:10px}
    .rank-badge{
      display:inline-block; min-width:26px; text-align:center; font-weight:800;
      background:#0e1016; border:1px solid var(--border); border-radius:8px; padding:2px 6px
    }
    tbody tr:nth-child(1) .rank-badge{background:linear-gradient(180deg,#40330f,#2c1f07); border-color:#614d14; color:var(--gold)}
    tbody tr:nth-child(2) .rank-badge{background:linear-gradient(180deg,#2b3139,#1f232a); border-color:#3b4553; color:var(--silver)}
    tbody tr:nth-child(3) .rank-badge{background:linear-gradient(180deg,#3a2716,#27190c); border-color:#5a3c23; color:var(--bronze)}
    /* stats layout */
    .rows .row{margin:10px 0}
    .back{display:inline-block; margin-top:10px}
    /* responsive */
    @media (max-width:720px){
      .wrap{padding:0 12px}
      th:nth-child(3), td:nth-child(3){display:none} /* hide Kills column label on very small screens? (we keep value by moving) */
    }
  </style>
  {% if head_extra %}{{ head_extra|safe }}{% endif %}
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <a class="brand" href="/"><span class="dot"></span> Fight or Unfollow</a>
      {% if subtitle %}<div class="muted">{{ subtitle }}</div>{% endif %}
    </div>
    <div class="card">
      {{ body|safe }}
    </div>
  </div>
  {% if foot_extra %}{{ foot_extra|safe }}{% endif %}
</body>
</html>
"""

def render_page(title, body_html, subtitle=None, head_extra=None, foot_extra=None):
    tpl = env.from_string(BASE_HTML)
    return tpl.render(title=title, body=body_html, subtitle=subtitle,
                      head_extra=head_extra, foot_extra=foot_extra)

# ---------- Avatar proxy (cached) ----------
@app.get("/avatar/{ig_id}.jpg")
def avatar(ig_id: int):
    p = os.path.join(AV_DIR, f"{ig_id}.jpg")
    if os.path.exists(p):
        return FileResponse(p)

    con = db()
    row = con.execute("SELECT avatar_url FROM users WHERE ig_id=?", (ig_id,)).fetchone()
    con.close()
    if not row:
        raise HTTPException(404, "User not found")

    r = requests.get(row["avatar_url"], timeout=15)
    r.raise_for_status()
    img = Image.open(BytesIO(r.content)).convert("RGB")
    img.thumbnail((256, 256))
    img.save(p, "JPEG", quality=85)
    return FileResponse(p)

# ---------- Home ----------
@app.get("/", response_class=HTMLResponse)
def home():
    body = """
      <h1>Welcome to the Algorithm’s Underground</h1>
      <p style="color:var(--muted);margin:8px 0 18px">
        Follow to fight. Unfollow… and you will be forgotten.
      </p>
      <div class="tabs" style="margin-bottom:12px">
        <a class="pill active" href="/leaderboard?day=2025-09-08&type=kills">Leaderboard</a>
        <a class="pill" href="/leaderboard?day=2025-09-08&type=winners">Winners</a>
      </div>
      <p><a href="/leaderboard?day=2025-09-08&type=kills">Open today’s leaderboard →</a></p>
    """
    return render_page("Fight Club – Home", body)

# ---------- Leaderboard ----------
@app.get("/leaderboard", response_class=HTMLResponse)
def leaderboard(day: str, type: str = "kills"):
    metric = "kills" if type == "kills" else "rank"
    order  = "DESC" if type == "kills" else "ASC"

    con = db()
    rows = con.execute(f"""
      SELECT r.ig_id, u.username, r.kills, r.rank
      FROM results r JOIN users u ON u.ig_id=r.ig_id
      WHERE r.day=? ORDER BY {metric} {order} LIMIT 100
    """, (day,)).fetchall()
    total = con.execute("SELECT COUNT(*) AS c FROM results WHERE day=?", (day,)).fetchone()["c"]
    con.close()

    kills_active   = "active" if type=="kills" else ""
    winners_active = "active" if type!="kills" else ""

    body = env.from_string("""
      <h1>Leaderboard for {{day}} ({{type}}) – total {{total}}</h1>

      <div class="toolbar">
        <div class="tabs">
          <a class="pill {{kills_active}}"   href="/leaderboard?day={{day}}&type=kills">Kills</a>
          <a class="pill {{winners_active}}" href="/leaderboard?day={{day}}&type=winners">Winners</a>
        </div>
        <div class="search">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="#667085"><path d="M21 21l-4.3-4.3m1.8-5.2a7 7 0 11-14 0 7 7 0 0114 0z"/></svg>
          <input id="search" placeholder="Search username..." oninput="filterRows(this.value)">
        </div>
      </div>

      <div style="overflow:auto">
      <table id="table">
        <thead>
          <tr><th>#</th><th>Player</th><th>Kills</th><th>Rank</th></tr>
        </thead>
        <tbody>
        {% for row in rows %}
          <tr>
            <td><span class="rank-badge">{{ loop.index }}</span></td>
            <td>
              <div class="player">
                <img class="avatar" src="/avatar/{{row.ig_id}}.jpg" width="30" height="30" loading="lazy"/>
                <a class="uname" href="/stats?username={{row.username}}&day={{day}}">@{{row.username}}</a>
              </div>
            </td>
            <td>{{row.kills}}</td>
            <td>{{row.rank}}</td>
          </tr>
        {% endfor %}
        </tbody>
      </table>
      </div>
    """).render(rows=rows, day=day, type=type, total=total,
                kills_active=kills_active, winners_active=winners_active)

    foot_js = """
    <script>
      function filterRows(q){
        q = (q||'').toLowerCase();
        const rows = document.querySelectorAll('#table tbody tr');
        for(const tr of rows){
          const name = tr.querySelector('.uname')?.textContent.toLowerCase() || '';
          tr.style.display = name.includes(q) ? '' : 'none';
        }
      }
    </script>
    """
    return render_page(f"Fight Club – Leaderboard {day}", body, foot_extra=foot_js)

# ---------- Stats (with nemesis details) ----------
@app.get("/stats", response_class=HTMLResponse)
def stats(username: str, day: str):
    con = db()
    u = con.execute("SELECT ig_id, username FROM users WHERE username=?", (username,)).fetchone()
    if not u:
        con.close()
        return render_page("Not found", "<h2>User not found</h2>")

    r = con.execute("SELECT * FROM results WHERE day=? AND ig_id=?", (day, u["ig_id"])).fetchone()
    if not r:
        con.close()
        return render_page("No results", f"<h2>No results for @{username} on {day}</h2>")

    nem = con.execute("SELECT ig_id, username FROM users WHERE ig_id=?", (r["nemesis"],)).fetchone()
    con.close()

    body = env.from_string("""
      <h1>Stats for @{{u.username}} — {{day}}</h1>
      <div class="rows">
        <div class="row"><img class="avatar" src="/avatar/{{u.ig_id}}.jpg" width="76" height="76"/></div>
        <div class="row"><b>Kills:</b> {{r.kills}}</div>
        <div class="row"><b>Rank:</b> {{r.rank}}</div>
        <div class="row"><b>Death time:</b> {{r.death_time}}s</div>
        {% if nem %}
        <div class="row"><b>Nemesis:</b>
          <img class="avatar" src="/avatar/{{nem.ig_id}}.jpg" width="28" height="28"/>
          <a href="/stats?username={{nem.username}}&day={{day}}">@{{nem.username}}</a>
        </div>
        {% endif %}
        <a class="back" href="/leaderboard?day={{day}}&type=kills">← Back to leaderboard</a>
      </div>
    """).render(u=u, r=r, nem=nem, day=day)

    return render_page(f"Stats – @{u['username']}", body)
