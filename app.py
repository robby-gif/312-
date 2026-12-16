"""Friday at 312 - idea intake board.

One small Flask app. Postgres when DATABASE_URL is set (Render), SQLite otherwise (local).
"""
import hashlib
import hmac
import json
import os
import sqlite3
from datetime import datetime, timezone

from flask import (Flask, Response, abort, jsonify, redirect, render_template,
                   request, send_from_directory, session, url_for)

DATABASE_URL = os.environ.get("DATABASE_URL", "")
HOUSE_CODE = os.environ.get("HOUSE_CODE", "").strip()
PLAYERS = [p.strip() for p in os.environ.get(
    "PLAYERS", "Robby,Steve,Brent,Drew,Rod,Mike").split(",") if p.strip()]

CATEGORIES = {
    "story": "Story",
    "character": "My character",
    "event": "Event",
    "quest": "Side quest",
    "npc": "Other character",
    "place": "Room or map",
    "item": "Item",
    "feature": "Game feature",
    "picreq": "Pic request",
    "pic": "Pic drop",
}
# The game's day, in order. "any" means it could happen whenever.
CHAPTERS = {
    "wake": "Wake up",
    "class": "Class",
    "prep": "Party prep",
    "party": "The party",
    "after": "After party",
    "morning": "Morning after",
    "any": "Anytime",
}
# What the game needs most right now. Edit this list as things come in.
# (who it's for, the ask, category to open, title to prefill)
WANTED = [
    ("Anyone", "A wide photo of the kitchen, any year. Bad photos are fine.", "pic", "Kitchen photo"),
    ("Anyone", "A group photo with Mike in it, and one Mike took.", "pic", "Group photo"),
    ("Anyone", "A floor plan of the house. A sketch on a napkin works.", "place", "Floor plan"),
    ("Anyone", "Photos that could go on the fridge, with one line about each.", "pic", "Fridge photo"),
    ("Steve, Brent, Drew", "Make your character and add a photo of yourself from back then.", "character", ""),
    ("Mike", "What did you actually say when someone touched your camera?", "story", "Mike's camera line"),
    ("Anyone", "Who were the Gams? One sentence.", "npc", "The Gams"),
]
STATUSES = ("new", "keep", "maybe", "cut")
MAX_PHOTO_BYTES = 6 * 1024 * 1024
MAX_PHOTOS_PER_POST = 8

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024
app.secret_key = os.environ.get("SECRET_KEY") or hashlib.sha256(
    ("312|" + DATABASE_URL + "|" + HOUSE_CODE).encode()).hexdigest()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=bool(DATABASE_URL),
                  PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 120)

PG = DATABASE_URL.startswith("postgres")
if PG:
    import psycopg


# ---------- database ----------

def connect():
    if PG:
        return psycopg.connect(DATABASE_URL, autocommit=True)
    con = sqlite3.connect(os.environ.get("SQLITE_PATH", "local.db"))
    con.isolation_level = None
    return con


def run(sql, params=(), fetch=None):
    """Run one statement. Write SQL with ? placeholders; fetch is None, 'one' or 'all'."""
    if PG:
        sql = sql.replace("?", "%s")
    con = connect()
    try:
        cur = con.cursor()
        cur.execute(sql, params)
        if fetch == "one":
            return cur.fetchone()
        if fetch == "all":
            return cur.fetchall()
        return None
    finally:
        con.close()


def init_db():
    pk = "SERIAL PRIMARY KEY" if PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
    blob = "BYTEA" if PG else "BLOB"
    run(f"""CREATE TABLE IF NOT EXISTS ideas (
        id {pk}, author TEXT NOT NULL, category TEXT NOT NULL,
        title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',
        chapter TEXT NOT NULL DEFAULT 'any',
        choices TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'new', created TEXT NOT NULL)""")
    run(f"""CREATE TABLE IF NOT EXISTS photos (
        id {pk}, idea_id INTEGER NOT NULL, author TEXT NOT NULL,
        mime TEXT NOT NULL, data {blob} NOT NULL, created TEXT NOT NULL)""")
    for col in ("edited_by", "edited"):                 # added after launch
        try:
            run(f"ALTER TABLE ideas ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass                                         # column already there
    run("""CREATE TABLE IF NOT EXISTS votes (
        idea_id INTEGER NOT NULL, voter TEXT NOT NULL,
        PRIMARY KEY (idea_id, voter))""")


init_db()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- access ----------

def authed():
    return (not HOUSE_CODE) or session.get("ok") is True


@app.before_request
def gate():
    if request.endpoint in ("enter", "health") or authed():
        return None
    if request.path.startswith("/api/") or request.path.startswith("/photo/"):
        return jsonify(error="Enter the house code first."), 401
    return render_template("gate.html", wrong=False)


@app.post("/enter")
def enter():
    guess = (request.form.get("code") or "").strip()
    if HOUSE_CODE and hmac.compare_digest(guess.lower(), HOUSE_CODE.lower()):
        session.permanent = True
        session["ok"] = True
        return redirect(url_for("home"))
    return render_template("gate.html", wrong=True), 403


@app.get("/healthz")
def health():
    return "ok"


# ---------- helpers ----------

def player(name):
    name = (name or "").strip()
    if name not in PLAYERS:
        abort(400, description="Pick your name first.")
    return name


def sniff(data):
    """Return an image mime type from the file's first bytes, or None."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def clean_choices(raw):
    """Event choices arrive as JSON: [{"do": "...", "then": "..."}]. Keep the filled-in ones."""
    try:
        items = json.loads(raw or "[]")
    except ValueError:
        return []
    out = []
    for it in items if isinstance(items, list) else []:
        if not isinstance(it, dict):
            continue
        do = str(it.get("do") or "").strip()[:200]
        then = str(it.get("then") or "").strip()[:600]
        if do:
            out.append({"do": do, "then": then})
    return out[:6]


def save_photos(idea_id, author, files):
    saved = 0
    for f in files[:MAX_PHOTOS_PER_POST]:
        data = f.read(MAX_PHOTO_BYTES + 1)
        if not data:
            continue
        if len(data) > MAX_PHOTO_BYTES:
            abort(413, description="One of those pics is over 6 MB. Try a smaller one.")
        mime = sniff(data)
        if not mime:
            abort(400, description="Pics need to be JPG, PNG, GIF or WebP.")
        run("INSERT INTO photos (idea_id, author, mime, data, created) VALUES (?,?,?,?,?)",
            (idea_id, author, mime, data, now()))
        saved += 1
    return saved


def all_ideas():
    ideas = run("SELECT id, author, category, title, body, status, created, chapter, choices, edited_by "
                "FROM ideas ORDER BY id DESC", fetch="all")
    photos = run("SELECT id, idea_id, author FROM photos ORDER BY id", fetch="all")
    votes = run("SELECT idea_id, voter FROM votes ORDER BY voter", fetch="all")
    by_idea_p, by_idea_v = {}, {}
    for pid, iid, pauthor in photos:
        by_idea_p.setdefault(iid, []).append({"id": pid, "author": pauthor})
    for iid, voter in votes:
        by_idea_v.setdefault(iid, []).append(voter)
    return [{"id": i, "author": a, "category": c, "title": t, "body": b,
             "status": s, "created": cr, "chapter": ch, "choices": json.loads(cz or "[]"), "edited_by": eb,
             "photos": by_idea_p.get(i, []), "votes": by_idea_v.get(i, [])}
            for i, a, c, t, b, s, cr, ch, cz, eb in ideas]


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(413)
def api_error(e):
    msg = e.description if e.code != 413 or "pics" in str(e.description) \
        else "That upload is too big. Send fewer pics at once."
    return jsonify(error=msg), e.code


# ---------- pages and API ----------

@app.get("/")
def home():
    return render_template("index.html", players=PLAYERS, categories=CATEGORIES,
                           chapters=CHAPTERS, wanted=WANTED)


GAME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game")


@app.get("/play")
def play_redirect():
    return redirect("/play/")


@app.get("/play/")
@app.get("/play/<path:name>")
def play(name="index.html"):
    """The point-and-click game. Lives in game/, separate from the board, same house code."""
    return send_from_directory(GAME_DIR, name)


@app.get("/api/ideas")
def list_ideas():
    return jsonify(ideas=all_ideas())


@app.post("/api/ideas")
def add_idea():
    author = player(request.form.get("author"))
    category = request.form.get("category")
    if category not in CATEGORIES:
        abort(400, description="Pick a category.")
    chapter = request.form.get("chapter") or "any"
    if chapter not in CHAPTERS:
        abort(400, description="Pick when it happens.")
    title = (request.form.get("title") or "").strip()[:140]
    body = (request.form.get("body") or "").strip()[:6000]
    choices = clean_choices(request.form.get("choices")) if category == "event" else []
    files = [f for f in request.files.getlist("photos") if f and f.filename]
    if category == "event" and not (title or body):
        abort(400, description="Say what happens first.")
    if not title and not body and not files:
        abort(400, description="Write something or add a pic first.")
    if not title:
        title = body.split("\n")[0][:70] if body else "Pic drop"
    row = run("INSERT INTO ideas (author, category, title, body, chapter, choices, created) "
              "VALUES (?,?,?,?,?,?,?) RETURNING id",
              (author, category, title, body, chapter, json.dumps(choices), now()), fetch="one")
    save_photos(row[0], author, files)
    return jsonify(ok=True, id=row[0])


def idea_or_404(idea_id):
    row = run("SELECT id, author FROM ideas WHERE id = ?", (idea_id,), fetch="one")
    if not row:
        abort(404, description="That idea is gone.")
    return row


@app.post("/api/ideas/<int:idea_id>/photos")
def add_photos(idea_id):
    idea_or_404(idea_id)
    author = player(request.form.get("author"))
    files = [f for f in request.files.getlist("photos") if f and f.filename]
    if not save_photos(idea_id, author, files):
        abort(400, description="No pics came through. Try again.")
    return jsonify(ok=True)


@app.post("/api/ideas/<int:idea_id>/edit")
def edit_idea(idea_id):
    """Anyone in the house can fix up any idea. We note who touched it last."""
    idea_or_404(idea_id)
    data = request.get_json(silent=True) or {}
    who = player(data.get("who"))
    category, chapter = data.get("category"), data.get("chapter") or "any"
    if category not in CATEGORIES:
        abort(400, description="Pick a category.")
    if chapter not in CHAPTERS:
        abort(400, description="Pick when it happens.")
    title = str(data.get("title") or "").strip()[:140]
    body = str(data.get("body") or "").strip()[:6000]
    if not title and not body:
        abort(400, description="It needs a name or some details.")
    if not title:
        title = body.split("\n")[0][:70]
    choices = clean_choices(json.dumps(data.get("choices") or [])) if category == "event" else []
    run("UPDATE ideas SET category = ?, chapter = ?, title = ?, body = ?, choices = ?, "
        "edited_by = ?, edited = ? WHERE id = ?",
        (category, chapter, title, body, json.dumps(choices), who, now(), idea_id))
    return jsonify(ok=True)


@app.post("/api/ideas/<int:idea_id>/status")
def set_status(idea_id):
    idea_or_404(idea_id)
    data = request.get_json(silent=True) or {}
    player(data.get("who"))
    if data.get("status") not in STATUSES:
        abort(400, description="Unknown status.")
    run("UPDATE ideas SET status = ? WHERE id = ?", (data["status"], idea_id))
    return jsonify(ok=True)


@app.post("/api/ideas/<int:idea_id>/vote")
def vote(idea_id):
    idea_or_404(idea_id)
    voter = player((request.get_json(silent=True) or {}).get("who"))
    had = run("SELECT 1 FROM votes WHERE idea_id = ? AND voter = ?",
              (idea_id, voter), fetch="one")
    if had:
        run("DELETE FROM votes WHERE idea_id = ? AND voter = ?", (idea_id, voter))
    else:
        run("INSERT INTO votes (idea_id, voter) VALUES (?,?)", (idea_id, voter))
    return jsonify(ok=True, voted=not had)


@app.post("/api/ideas/<int:idea_id>/delete")
def delete_idea(idea_id):
    row = idea_or_404(idea_id)
    who = player((request.get_json(silent=True) or {}).get("who"))
    if who != row[1]:
        abort(400, description="Only the person who posted it can delete it.")
    run("DELETE FROM photos WHERE idea_id = ?", (idea_id,))
    run("DELETE FROM votes WHERE idea_id = ?", (idea_id,))
    run("DELETE FROM ideas WHERE id = ?", (idea_id,))
    return jsonify(ok=True)


@app.get("/photo/<int:photo_id>")
def photo(photo_id):
    row = run("SELECT mime, data FROM photos WHERE id = ?", (photo_id,), fetch="one")
    if not row:
        abort(404, description="No such pic.")
    resp = Response(bytes(row[1]), mimetype=row[0])
    resp.headers["Cache-Control"] = "private, max-age=31536000, immutable"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@app.get("/export.json")
def export():
    """Everything on the board, for turning into the design doc later."""
    return jsonify(players=PLAYERS, categories=CATEGORIES, chapters=CHAPTERS,
                   ideas=all_ideas())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5312)), debug=False)
