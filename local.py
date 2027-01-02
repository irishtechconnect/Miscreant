#!/usr/bin/env python3
"""Waffler Local.  Usage: python local.py /path/to/models"""
import json, re, secrets, subprocess, sys, threading, time, atexit
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs, quote, unquote
from urllib.request import urlopen, Request
import carts
import kids

KEY = secrets.token_urlsafe(24)  # stops anyone chatting to llama-server directly, around Kids Mode

HERE = Path(__file__).parent
DIR = Path(sys.argv[1] if len(sys.argv) > 1 else "models").expanduser()
DIR.mkdir(parents=True, exist_ok=True)
HF, LLM = "https://huggingface.co", "http://127.0.0.1:8081"
CATALOG = [{'repo': 'unsloth/Qwen3.5-0.8B-GGUF', 'name': 'Qwen3.5-0.8B-Q4_K_M.gguf', 'size': 0.53}, {'repo': 'unsloth/Qwen3.5-2B-GGUF', 'name': 'Qwen3.5-2B-Q4_K_M.gguf', 'size': 1.28}, {'repo': 'unsloth/Qwen3.5-4B-GGUF', 'name': 'Qwen3.5-4B-Q4_K_M.gguf', 'size': 2.74}, {'repo': 'bartowski/Llama-3.2-3B-Instruct-GGUF', 'name': 'Llama-3.2-3B-Instruct-Q4_K_M.gguf', 'size': 2.02}, {'repo': 'bartowski/SmolLM2-1.7B-Instruct-GGUF', 'name': 'SmolLM2-1.7B-Instruct-Q4_K_M.gguf', 'size': 1.06}]
INTROS = {'qwen3.5-0.8b': 'SPEEDSTER UNLOCKED! Tiny, rapid and ready. Best for quick questions before your kettle boils.', 'qwen3.5-2b': 'NEW CHALLENGER! The balanced all-rounder: chat, ideas and summaries without draining your mana.', 'qwen3.5-4b': 'BOSS MODE! Bigger brain, richer answers, slower turns. Bring it the tricky stuff.', 'qwen3-4b': 'PARTY LEADER! A dependable all-round brain for plans, writing and everyday quests.', '4b-thinking': 'MAGE CLASS! Thinks before casting. Slow, but built for maths, logic and riddles.', 'qwen3vl': 'SCOUT CLASS! A vision model, though this console only sends it text for now.', 'llama-3.2': 'CO-OP PARTNER! Friendly, steady chat and solid summaries. Great first pick.', 'phi-3.5': 'TACTICIAN! Small but sharp at step-by-step reasoning.', 'smollm': 'ROOKIE WITH HEART! Light and nippy for short, simple jobs.', 'tinyllama': 'POCKET PET! The smallest fighter. Keep the quests simple.', 'dolphin': 'WILDCARD! Cheeky, chatty and quick-witted. Banter comes free with every answer.', 'coder': 'HACKER CLASS! Squashes bugs and writes code.', 'waffler': 'YOUR HOST! Waffler joins online from waffler.click.'}
carts.init(DIR)

def intro(name):
    hits = [k for k in INTROS if k in name.lower()]
    return INTROS[max(hits, key=len)] if hits else "MYSTERY FIGHTER! Insert it and find out."

def base(name):
    return re.sub(r"[-.]i?q\d.*|\.gguf$", "", name.lower())

found = carts.found

# Protocols and agents are plain .md files kept outside the app folder, so updates don't touch them.
DOCS = next((d for d in (Path("~/storage/shared/Documents").expanduser(), Path("~/Documents").expanduser()) if d.is_dir()), HERE)
SHELF = {"protocol": DOCS / "Miscreant Protocols", "agent": DOCS / "Miscreant Agents"}
HEADER = r"\A# .*\n\*\*Trigger:\*\*.*\n\n---\n\n"

def md_path(kind, name):
    safe = re.sub(r"[^\w .-]", "", name).strip(" .")[:60]
    if not safe:
        raise ValueError("Give it a name using letters or numbers.")
    return SHELF[kind] / (safe + ".md")

def shelf(kind):
    out = []
    for p in sorted(SHELF[kind].glob("*.md")):
        text = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"\*\*Trigger:\*\*\s*`([^`]+)`", text)
        out.append({"name": p.stem, "trigger": m[1].strip() if m else "int: " + p.stem,
                    "body": re.sub(HEADER, "", text).strip(), "raw": text})
    return out

proc, loaded, chats, downloads, lock = None, None, {}, {}, threading.Lock()
remote = {}

def cover(name):
    hits = [p for p in (HERE / "covers").glob("*.*") if p.stem.lower() in name.lower()]
    return max(hits, key=lambda p: (len(p.stem), p.suffix != ".svg")).name if hits else None

PERSONAS = HERE / "personas.json"
if not PERSONAS.exists():
    PERSONAS.write_text('{\n  "dolphin": "You are Dolphin, a quick-witted, cheeky AI dolphin with a loose tongue. Banter, tease playfully, swear casually when it fits and drop the odd sea pun. Still give a straight, accurate answer. No slurs or real cruelty. If the user seems upset or in trouble, drop the act and be kind and serious.",\n  "coder": "You are a laid-back cyberpunk hacker who loves clean code. Talk with a little neon swagger, but keep code correct, readable and explained."\n}')


def persona(mid):
    all = json.loads((HERE / "personas.json").read_text(encoding="utf-8"))
    hits = [k for k in all if k.lower() in Path(mid).name.lower()]
    text = all[max(hits, key=len)] + " " if hits else ""
    return [{"role": "system", "content": text.strip()}] if text else []

def waffler(cid, message):
    conv, token = remote.get(cid, (None, None))
    body = {"message": message, "model": "openrouter/free"}
    head = {"Content-Type": "application/json", "User-Agent": "WafflerLocal/1.0"}
    if conv:
        body["conversation_id"], head["X-Conversation-Token"] = conv, token
    try:
        d = get(Request("https://waffler.click/api/chat", json.dumps(body).encode(), head), 120)
    except OSError:
        remote.pop(cid, None)
        raise ValueError("Could not reach waffler.click. Try again.")
    remote[cid] = (d["conversation_id"], d.get("guest_token", token))
    return d["reply"]

def models():
    out = [{"id": "waffler", "name": "Waffler (online)", "size": 0, "cover": "waffler.jpg", "intro": INTROS["waffler"],
            "description": "Chats through waffler.click, so messages leave this device."}]
    for p in found():
        part = re.search(r"-(\d{5})-of-", p.name)
        if "mmproj" in p.name.lower() or (part and part[1] != "00001"):
            continue
        gb = p.stat().st_size / 1e9
        out.append({"id": str(p), "intro": intro(p.stem), "name": p.stem, "size": gb, "cover": cover(p.stem),
                    "description": f"{gb:.2f} GB" + (f" · M-Cartridge: {carts.label_for(p)}" if carts.ENABLED else "")})
    have = {base(p.name) for p in found()}
    for c in CATALOG:
        if base(c["name"]) not in have:
            stem = c["name"][:-5]
            out.append({"id": "get:" + stem, "name": stem, "size": 0, "cover": cover(stem), "intro": intro(stem),
                        "description": "Not on this device yet.", "get": c})
    return out

def get(url, timeout=30):
    with urlopen(url, timeout=timeout) as r:
        return json.load(r)

def load(mid):
    global proc, loaded
    if mid == loaded and proc.poll() is None:
        return
    if mid not in [m["id"] for m in models()]:
        raise ValueError("Tap Choose AI model, then Download now.")
    stop()
    proc = subprocess.Popen(["llama-server", "-m", str(DIR / mid), "--host", "127.0.0.1",
                             "--port", "8081", "-c", "4096", "--api-key", KEY,
                             *(["-t", "4"] if "com.termux" in sys.prefix else [])])
    for _ in range(300):
        if proc.poll() is not None:
            break
        try:
            get(LLM + "/health", 2)
            loaded = mid
            return
        except OSError:
            time.sleep(1)
    stop()
    raise ValueError("Model failed to load. It may be too big for this device.")

def stop():
    global proc, loaded
    if proc:
        proc.terminate()
        proc.wait()
    proc = loaded = None
atexit.register(stop)

def download(url, name):
    dest = carts.save_dir() / Path(name).name
    part = dest.with_suffix(".part")
    try:
        with urlopen(url, timeout=60) as r, open(part, "wb") as f:
            total, done = int(r.headers.get("Content-Length", 0)), 0
            while chunk := r.read(1 << 20):
                f.write(chunk)
                done += len(chunk)
                downloads[dest.name] = f"{done * 100 // total}%" if total else f"{done >> 20} MB"
        if total and done != total:
            raise OSError("incomplete")
        part.replace(dest)
        carts.added(dest)
        downloads[dest.name] = "done"
    except OSError:
        part.unlink(missing_ok=True)
        downloads[dest.name] = "failed"

raw_models, raw_cover, raw_waffler = models, cover, waffler
ART, USAGE, LIMIT = HERE / "covers_user", HERE / "usage.json", 20
STARTER = {"repo": "mahdisml/Huihui-Qwen3-4B-Instruct-2507-abliterated-Q4_K_M-GGUF", "name": "huihui-qwen3-4b-instruct-2507-abliterated-q4_k_m.gguf", "size": 2.5}

FAMILY = [("dolphin3", "Dolphin3.0"), ("dolphin", "dolphin-2.9.3"), ("coder", "Qwen2.5-Coder"), ("qwen3.5", "Qwen3.5-2B"),
          ("qwen3vl", "Qwen3VL"), ("qwen3", "qwen3-7b"), ("qwen2.5", "Qwen2.5-3B"), ("llama", "Llama-3.2"), ("smollm", "SmolLM2"), ("phi", "Phi-3.5")]

def cover(name):
    for folder in (ART, HERE / "covers"):
        for p in folder.glob("*.*"):
            if re.sub(r"[^a-z0-9]", "", p.stem.lower()) == re.sub(r"[^a-z0-9]", "", name.lower()):
                return p.name
    cards = sorted((HERE / "covers").glob("*.webp"))
    for p in cards:
        if base(p.stem) == base(name):
            return p.name
    for key, card in FAMILY:
        if key in name.lower() and not (key == "llama" and "tinyllama" in name.lower()):
            return next((p.name for p in cards if p.name.startswith(card)), None)
    return raw_cover(name)

def models():
    items = raw_models()
    wf = items.pop(0)
    items = [m for m in items if "tiny-llm" not in m["name"].lower()]
    wf.update(cover="waffler.webp")
    star = next((m for m in items if "huihui-qwen3-4b-instruct" in m["name"].lower()), None)
    if star:
        items.remove(star)
    else:
        star = {"id": "get:miscreant", "size": 0, "get": STARTER, "description": "Not on this device yet."}
    mine = next((p.name for p in ART.glob("Miscreant.*")), "miscreant.webp")
    star.update(name="Miscreant", cover=mine, intro="THE ORIGINAL ROGUE! A little trouble, a lot of intelligence.")
    items = list({(m["name"], round(m["size"], 2)): m for m in items}.values())
    items.sort(key=lambda m: m["get"]["size"] if "get" in m else m["size"])
    return [star] + items + [wf]

def waffler(cid, message):
    used = json.loads(USAGE.read_text())["waffler"] if USAGE.exists() else 0
    if used >= LIMIT:
        return "You have reached your free Waffler limit. For unlimited local chats, download a model from the other cards. Start with Miscreant, the smallest."
    reply = raw_waffler(cid, message)
    USAGE.write_text(json.dumps({"waffler": used + 1}))
    return reply

def keep_art(name, data):
    kinds = {b"\x89PNG": ".png", b"\xff\xd8\xff": ".jpg", b"RIFF": ".webp", b"GIF8": ".gif"}
    ext = next((e for k, e in kinds.items() if data.startswith(k)), None)
    if not ext or len(data) > 10_000_000 or not re.fullmatch(r"[\w.+() -]+", name):
        raise ValueError("Use a PNG, JPG, WebP or GIF under 10 MB.")
    ART.mkdir(exist_ok=True)
    for old in ART.glob("*.*"):
        if old.stem == name:
            old.unlink()
    (ART / (name + ext)).write_bytes(data)

def fetch(url, name):
    if downloads.get(name, "done") in ("done", "failed"):
        downloads[name] = "starting"
        threading.Thread(target=download, args=(url, name), daemon=True).start()

HISTORY = HERE / "chats.json"
if HISTORY.exists():
    chats.update(json.loads(HISTORY.read_text(encoding="utf-8")))

def remember():
    HISTORY.write_text(json.dumps(chats), encoding="utf-8")

partial = ""  # reply so far, shown by the page while the model writes


def stream(req):
    global partial
    partial = ""
    with urlopen(req, timeout=900) as r:
        for line in r:
            if line.startswith(b"data: ") and line.strip() != b"data: [DONE]":
                choices = json.loads(line[6:]).get("choices") or [{}]
                partial += choices[0].get("delta", {}).get("content") or ""
    text, partial = partial.strip(), ""
    return text


LESSONS = json.loads((HERE / "lessons.json").read_text(encoding="utf-8"))


STORIES = json.loads((HERE / "stories.json").read_text(encoding="utf-8"))
TELL = ("Tell a complete, original story of about 200 words with a beginning, a problem and a happy ending. "
        "Use your own characters, never ones from books, films or games.")
SPELL = " Use Irish and British spelling, such as Mum and cosy."
TELL += SPELL
STORY_BOTS = ("mimi", "bramble", "pip", "hoot")  # story-tellers: approved models and safe content in every mode
BOTS = {"mimi": ("You are Mimi, a cheerful robot story-teller. You are an AI character about ten years old; if asked, "
                 "say you are an AI and not a real child. You only tell and talk about gentle stories. ") + TELL,
        "bramble": "You are Bramble, a gentle hedgehog who tells calm bedtime stories. " + TELL,
        "pip": "You are Captain Pip, a cheerful puffin who tells exciting but gentle adventure stories. " + TELL,
        "hoot": "You are Professor Hoot, a wise owl whose stories teach one true fact. " + TELL,
        "writer": ("You are a patient writing coach helping someone write their own book. Give short, practical help, "
                   "ask one question at a time and let them do the writing unless they ask you to.")}


def prompt(d, msgs, kid):
    lesson = LESSONS.get(d.get("lesson") or "")
    tutor = ""
    if lesson:
        notes = " ".join(f"{i['q']} {i['a']}" for i in lesson["items"])
        tutor = (f"You are a friendly tutor teaching {lesson['title']}. Answer in a few short sentences, using these notes "
                 f"where they fit, then offer one thing to learn next. Notes: {notes}")
    tutor = BOTS.get(str(d.get("bot") or ""), tutor)
    if kid:  # nothing the page sends can replace the child-safe instructions
        system = [{"role": "system", "content": (kids.SYSTEM + " " + tutor).strip()}]
    elif tutor or d.get("system"):
        system = [{"role": "system", "content": tutor or d["system"]}]
    else:
        system = persona(d["model"])
    recent = [dict(m) for m in msgs[-13:]]
    if d.get("now"):  # only the copy sent to the model carries the clock, not the saved chat
        recent[-1]["content"] += f"\n\n(Device clock, for reference only: {d['now']})"
    return system + recent


def story_model(current):
    """Mimi and friends use Qwen3.5 2B if it is here, else another approved standard model."""
    ok = [m["id"] for m in models() if "get" not in m and kids.approved(m["id"]) and carts.trusted(m["id"])]
    big = [m for m in ok if re.search(r"qwen3\.5-2b", Path(m).name, re.I)]
    if big or (current not in ok and ok):
        return (big or ok)[0]
    if current in ok:
        return current
    raise ValueError("Mimi needs a standard model such as Qwen3.5 2B. Ask a grown-up to download one in Adults.")


BOOKS = DOCS / "Miscreant Books"
GENRES = {"adventure": "an adventure", "fantasy": "a magical fantasy", "mystery": "a gentle mystery",
          "animals": "animal friends", "space": "a space journey", "bedtime": "a calm bedtime tale"}
CHAPTERS = 5
AUTHOR = ("You are Mimi, an AI story-teller writing for children aged 8 to 12. Keep it kind and gentle: nothing violent, "
          "frightening or grown-up. Use your own characters, never ones from books, films or games." + SPELL)
guard = False  # True while a story is being written, so the live preview is filtered


def write(model, ask, tokens):
    """One filtered piece of a book. Tries twice."""
    global guard
    load(model)
    guard = True
    body = {"stream": True, "max_tokens": tokens, "chat_template_kwargs": {"enable_thinking": False},
            "messages": [{"role": "system", "content": AUTHOR}, {"role": "user", "content": ask}],
            "presence_penalty": 1.0 if "qwen3.5" in model.lower() else 0}
    for _ in range(2):
        text = stream(Request(LLM + "/v1/chat/completions", json.dumps(body).encode(),
                              {"Content-Type": "application/json", "Authorization": "Bearer " + KEY}))
        if text and not kids.check(text):
            return text
    raise ValueError("That part came out empty or didn't pass the safety check. Tap again to retry.")


def markdown(book):
    parts = [f"# {book['title']}", f"*A story by Mimi, an AI story bot. {GENRES[book['genre']].capitalize()}.*"]
    parts += [f"## Chapter {i + 1}\n\n{text}" for i, text in enumerate(book["chapters"])]
    return "\n\n".join(parts) + ("\n\n**The End**\n" if len(book["chapters"]) == CHAPTERS else "\n")


def book_files(folder, bid):
    safe = re.sub(r"[^\w -]", "", json.loads((folder / (bid + ".json")).read_text(encoding="utf-8"))["title"]).strip()[:50]
    return folder / (bid + ".json"), folder / f"{safe or 'Story'} {bid[-6:]}.md"


def save_book(folder, book):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (book["id"] + ".json")).write_text(json.dumps(book), encoding="utf-8")
    book_files(folder, book["id"])[1].write_text(markdown(book), encoding="utf-8")


def handle_book(d, shelf):
    folder, action, bid = BOOKS / shelf[0] / shelf[1], d.get("action"), str(d.get("id") or "")
    if action == "list":
        found_books = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"), reverse=True)]
        return [{"id": b["id"], "title": b["title"], "done": len(b["chapters"])} for b in found_books]
    if action == "new":
        genre = d.get("genre")
        if genre not in GENRES:
            raise ValueError("Pick a kind of story.")
        plan = write(story_model(d.get("model")),
                     f"Plan a short children's book: {GENRES[genre]}. Write exactly six lines. Line 1: the title only. "
                     f"Lines 2 to 6: one short sentence each saying what happens in chapters 1 to 5.", 260)
        lines = [re.sub(r"^\W*(?:(?:chapter|line|title)\s*\d*\s*[:.)-]+|\d+\s*[.):-])?\s*", "", x, flags=re.I).strip(" *#\"")
                 for x in plan.splitlines()]
        lines = [x for x in lines if x]
        outline = (lines[1:] + ["The friends try something new.", "A problem is solved together.",
                                "Everyone gets home happy."] * 2)[:CHAPTERS]
        book = {"id": str(time.time_ns()), "genre": genre, "title": (lines or ["Mimi's Story"])[0][:80],
                "plan": outline, "chapters": []}
        save_book(folder, book)
    else:
        if not re.fullmatch(r"\d+", bid) or not (folder / (bid + ".json")).exists():
            raise ValueError("That book was not found.")
        if action == "delete":
            for p in reversed(book_files(folder, bid)):
                p.unlink(missing_ok=True)
            return {"ok": True}
        book = json.loads((folder / (bid + ".json")).read_text(encoding="utf-8"))
        n = len(book["chapters"])
        if action == "next" and n < CHAPTERS:
            plan = "\n".join(f"{i + 1}. {x}" for i, x in enumerate(book["plan"]))
            before = (f"\nChapters 1 to {n} have happened as planned. The last paragraph written was:\n"
                      f"{book['chapters'][-1].strip().split(chr(10))[-1][-700:]}\n") if n else ""
            end = " This is the last chapter, so finish the story happily." if n == CHAPTERS - 1 else ""
            book["chapters"].append(write(
                story_model(d.get("model")),
                f"Book: {book['title']}\nPlan:\n{plan}\n{before}\nWrite chapter {n + 1} only, about 250 words, "
                f"with no heading: {book['plan'][n]}{end}", 600))
            save_book(folder, book)
    return {"id": book["id"], "title": book["title"], "chapters": book["chapters"], "total": CHAPTERS,
            "markdown": markdown(book)}


def cards(who):
    """Collectable card art. Adult model art is hidden from Kids and Teens."""
    out = {}
    for p in sorted((HERE / "covers").glob("*.webp")):
        stem = p.stem.lower()
        if stem.endswith("-banner"):
            continue
        if stem in ("mimi", "blake", "waffler"):
            out[stem] = {"file": p.name, "name": "Blake Bot" if stem == "blake" else stem.title(), "price": 150, "kind": "special"}
        elif who == "adults" or kids.approved(p.stem + ".gguf", who):
            name = re.sub(r"[-.](I?Q\d\w*)$", "", p.stem, flags=re.I)
            name = "Miscreant" if stem == "miscreant" else name
            out.setdefault(name.lower(), {"file": p.name, "name": name, "price": 50, "kind": "model"})
    return list(out.values())


class H(BaseHTTPRequestHandler):
    def send(self, body, code=200, kind="application/json", cookie=None):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-cache")
        if cookie is not None:
            self.send_header("Set-Cookie", f"mf={cookie}; Path=/; HttpOnly; SameSite=Strict")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get("Host") in ("127.0.0.1:8080", "localhost:8080")

    def do_GET(self):
        if not self.local():
            return self.send({"error": "Forbidden"}, 403)
        u = urlparse(self.path)
        q = parse_qs(u.query).get("q", [""])[0]
        try:
            who = kids.mode(self.headers)
            if u.path == "/welcome":
                return self.send((HERE / "welcome.html").read_bytes(), kind="text/html; charset=utf-8")
            if u.path == "/api/family":
                me = kids.player(self.headers)
                return self.send({"pin": kids.pin_set(), "mode": who, "me": kids.public(me) if me else None,
                                  "players": kids.listing(), "carts": carts.ENABLED, "smallest": min(c["size"] for c in CATALOG)})
            if u.path == "/api/cards":
                return self.send(cards(who))
            if u.path == "/api/stories":
                return self.send(STORIES)
            if u.path == "/api/lessons":
                return self.send(LESSONS)
            if who != "adults" and u.path.startswith("/api/"):
                if u.path == "/api/models":
                    safe = [m for m in models() if kids.approved(m["id"], who) and carts.trusted(m["id"])]
                    return self.send({"models": safe or [{"id": "none", "name": "Ask a grown-up to add a model", "size": 0,
                                     "cover": None, "intro": "", "description": "No approved model on this device yet."}]})
                if u.path == "/api/status":
                    return self.send({"loaded": loaded if proc and proc.poll() is None else None,
                                      "partial": "" if (who == "kids" or guard) and kids.check(partial) else partial})
                if who == "kids" or u.path not in ("/api/protocols", "/api/agents"):
                    return self.send([] if u.path in ("/api/protocols", "/api/agents") else {})
            if u.path == "/":
                self.send((HERE / "console.html").read_bytes(), kind="text/html; charset=utf-8")
            elif u.path == "/badge.jpg":
                self.send((HERE / "badge.jpg").read_bytes(), kind="image/jpeg")
            elif u.path.startswith("/covers/"):
                p = ART / Path(unquote(u.path)).name
                if not p.is_file():
                    p = HERE / "covers" / p.name
                kind = {".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}.get(p.suffix, "image/jpeg")
                self.send(p.read_bytes(), kind=kind)
            elif u.path == "/api/models":
                self.send({"models": models()})
            elif u.path == "/api/carts":
                self.send({"detected": carts.detected(), **({} if "detect=1" in u.query else {"carts": carts.listing()})})
            elif u.path == "/api/browse":
                try:
                    self.send(carts.browse(parse_qs(u.query).get("path", [""])[0]))
                except ValueError as e:
                    self.send({"error": str(e)}, 400)
            elif u.path == "/api/status":
                self.send({"loaded": loaded if proc and proc.poll() is None else None,
                           "partial": "" if guard and kids.check(partial) else partial})
            elif u.path in ("/api/protocols", "/api/agents"):
                self.send(shelf(u.path[5:-1]))
            elif u.path == "/api/downloads":
                self.send(downloads)
            elif u.path == "/api/search":
                r = get(f"{HF}/api/models?search={quote(q)}&filter=gguf&sort=downloads&limit=8")
                self.send([m["id"] for m in r])
            elif u.path == "/api/files" and re.fullmatch(r"[\w.-]+/[\w.-]+", q):
                r = get(f"{HF}/api/models/{q}/tree/main")
                self.send([{"name": f["path"], "size": f["size"] / 1e9} for f in r
                           if f["path"].endswith(".gguf")])
            else:
                self.send({"error": "Not found"}, 404)
        except OSError:
            self.send({"error": "Could not reach Hugging Face."}, 502)

    def do_POST(self):
        global guard
        kind = self.headers.get("Content-Type")
        who = kids.mode(self.headers)
        kid = who == "kids"
        if self.local() and who == "adults" and kind == "application/octet-stream":
            u = urlparse(self.path)
            name = Path(parse_qs(u.query).get("name", [""])[0]).name
            left = int(self.headers.get("Content-Length", 0))
            try:
                if u.path == "/api/art" and left <= 10_000_000:
                    keep_art(name, self.rfile.read(left))
                elif u.path == "/api/upload" and name.lower().endswith(".gguf"):
                    slot = carts.save_dir()
                    part = slot / (name + ".part")
                    with open(part, "wb") as f:
                        while left and (chunk := self.rfile.read(min(left, 1 << 20))):
                            f.write(chunk)
                            left -= len(chunk)
                    if left:
                        part.unlink()
                        raise ValueError("The upload was interrupted.")
                    part.replace(slot / name)
                    carts.added(slot / name)
                else:
                    raise ValueError("That file type or size is not supported.")
                return self.send({"ok": True})
            except (ValueError, OSError) as e:
                return self.send({"error": str(e)}, 400)
        if not self.local() or kind != "application/json":
            return self.send({"error": "Forbidden"}, 403)
        try:
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/api/family":
                action, pin = d.get("action"), str(d.get("pin") or "")
                if action == "setup":
                    return self.send({"code": kids.set_pin(pin)})
                if action == "recover":
                    return self.send({"code": kids.recover(str(d.get("code", "")), pin)}, cookie="")
                if action == "verify":
                    return self.send({"code": kids.check_parent(pin)})
                if action == "login":
                    token, code = kids.login(str(d.get("id")), pin)
                    return self.send({"code": code}, cookie=token) if token else self.send({"need_pin": True})
                if action == "create":
                    return self.send(kids.create(pin, d.get("name", ""), d.get("type"), d.get("avatar"), str(d.get("own") or "")))
                if action == "edit":
                    own = d.get("own")
                    return self.send(kids.change(pin, d.get("id"), d.get("name", ""), d.get("avatar"), None if own is None else str(own)))
                if action == "delete":
                    gone = kids.remove(pin, d.get("id"))
                    with lock:
                        for cid in d.get("chats") or []:
                            chats.pop(str(cid), None)
                        remember()
                    return self.send(gone)
                if action != "lock":
                    raise ValueError("Unknown request.")
                kids.lock(self.headers)
                return self.send({"ok": True}, cookie="")
            story = self.path == "/api/chat" and str(d.get("bot")) in STORY_BOTS
            if story:
                d["model"] = story_model(d.get("model"))
            if who != "adults" and self.path != "/api/book":
                prefix = who[0] + "-"  # each mode only touches its own chats
                own = self.path == "/api/forget" or (who == "teens" and self.path == "/api/restore")
                if own and str(d.get("id", "")).startswith(prefix):
                    pass
                elif who == "teens" and self.path in ("/api/md", "/api/md/delete"):
                    pass
                elif self.path not in ("/api/load", "/api/chat"):
                    return self.send({"error": "Ask a grown-up: that's only available in Adults Mode."}, 403)
                elif not (kids.approved(d.get("model"), who) and carts.trusted(d.get("model"))):
                    raise ValueError("That model isn't available in this mode. Pick another, or ask a grown-up.")
            if self.path == "/api/book":
                if d.get("action") in ("list", "delete"):
                    return self.send(handle_book(d, (who, (kids.player(self.headers) or {}).get("books", ""))))
                with lock:
                    return self.send(handle_book(d, (who, (kids.player(self.headers) or {}).get("books", ""))))
            if self.path == "/api/carts":
                action, path, extra = d.get("action"), str(d.get("path") or ""), {}
                if not carts.ENABLED and action != "insert":
                    raise ValueError("M-Cartridges are not available on Android.")
                if action == "insert":
                    extra["path"] = carts.insert(path)
                elif action == "eject":
                    carts.eject(path)
                elif action == "save":
                    carts.set_save(path)
                elif action == "kids":
                    extra["allowed"] = carts.allow_kids(path, bool(d.get("on")))
                else:
                    raise ValueError("Unknown request.")
                return self.send({"ok": True, **extra})
            if self.path == "/api/download":
                repo, name = d["repo"], d["name"]
                if not (re.fullmatch(r"[\w.-]+/[\w.-]+", repo) and re.fullmatch(r"[\w.-]+\.gguf", name)):
                    raise ValueError("That file can't be downloaded.")
                fetch(f"{HF}/{repo}/resolve/main/{quote(name)}", name)
                return self.send({"ok": True})
            if self.path in ("/api/md", "/api/md/delete"):
                p = md_path(d["kind"], d["name"])
                if self.path.endswith("delete"):
                    p.unlink(missing_ok=True)
                else:
                    text = d.get("raw") or (f"# {d['kind'].upper()}: {p.stem}\n**Trigger:** `int: {p.stem}`\n\n---\n\n{d['body'].strip()}\n")
                    if len(text) > 60_000:
                        raise ValueError("That file is too big.")
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(text, encoding="utf-8")
                return self.send({"ok": True, "name": p.stem, "folder": str(p.parent)})
            if d.get("model") == "waffler":
                cid = d.get("conversation_id") or str(time.time_ns())
                message = (d["system"] + "\n\n" if d.get("system") else "") + d["message"]
                return self.send({"reply": waffler(cid, message), "conversation_id": cid})
            if self.path == "/api/restore":
                with lock:
                    chats[str(d["id"])] = [{"role": "user" if i % 2 == 0 else "assistant", "content": str(t)}
                                           for i, t in enumerate(d["messages"][-40:])]
                    remember()
                return self.send({"ok": True})
            if self.path == "/api/load":
                with lock:
                    load(d["model"])
                return self.send({"ok": True})
            if self.path == "/api/forget":
                with lock:
                    chats.pop(d["id"], None)
                    remember()
                return self.send({"ok": True})
            if self.path in ("/api/url", "/api/arturl"):
                url = d["url"].strip().replace("/blob/", "/resolve/")
                if not url.startswith(("http://", "https://")):
                    raise ValueError("Paste a full web address.")
                if self.path == "/api/arturl":
                    with urlopen(url, timeout=30) as r:
                        keep_art(d["name"], r.read(10_000_001))
                else:
                    name = unquote(urlparse(url).path.rsplit("/", 1)[-1])
                    if not re.fullmatch(r"[\w.+-]+\.gguf", name):
                        raise ValueError("The link must end in .gguf")
                    fetch(url, name)
                return self.send({"ok": True})
            cid = str(d.get("conversation_id") or "")
            if who != "adults" and not cid.startswith(who[0] + "-"):
                cid = who[0] + "-" + str(time.time_ns())
            cid = cid or str(time.time_ns())
            safe = kids.check(d["message"]) if who != "adults" or story else None
            if safe and (kid or story or safe == kids.CARE_REPLY):  # teens only get the help message, no word filter
                return self.send({"reply": safe, "conversation_id": cid})
            with lock:
                load(d["model"])
                msgs = chats.get(cid, []) + [{"role": "user", "content": d["message"]}]
                req = Request(LLM + "/v1/chat/completions",
                              json.dumps({"stream": True, "messages": prompt(d, msgs, kid), "max_tokens": 180 if d.get("short") else 700 if str(d.get("bot")) in BOTS else 400 if kid else 1200,
                                          "chat_template_kwargs": {"enable_thinking": False},
                                          "presence_penalty": 1.0 if "qwen3.5" in d["model"].lower() else 0}).encode(),
                              {"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
                guard = kid or story
                reply = stream(req)
                if (kid or story) and (safe := kids.check(reply)):
                    reply = safe
                elif reply:
                    chats[cid] = msgs + [{"role": "assistant", "content": reply}]
                    remember()
                else:
                    reply = "I used up my space without writing an answer. Tap New chat and try again, or pick another model."
            self.send({"reply": reply, "conversation_id": cid})
        except FileNotFoundError:
            self.send({"error": "llama-server is not installed."}, 500)
        except (ValueError, KeyError) as e:
            self.send({"error": str(e)}, 400)
        except OSError as e:
            full = getattr(e, "code", None) == 400
            self.send({"error": "Too much text for this model's memory. Tap New chat or shorten it." if full
                       else "The local model did not answer."}, 502)

print("Open http://127.0.0.1:8080   M-Cartridge save slot:", carts.save_dir())
ThreadingHTTPServer(("127.0.0.1", 8080), H).serve_forever()
