"""Kids and Teens Modes: parent PIN, approved models, and for kids safer instructions and a word filter.

Safer, not childproof: a word list misses things, and anyone with access to this
device's files can remove the lock.
"""
import hashlib, hmac, json, os, re, secrets, time
from pathlib import Path

FILE = Path(__file__).parent / "family.json"  # delete this file if the PIN is forgotten
_tokens, _fails = {}, [0, 0.0]


def pin_set():
    return FILE.exists()


def _hash(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), 200_000).hex()


def _load():
    return json.loads(FILE.read_text())


def _save(data):
    FILE.write_text(json.dumps(data))


def _check_pin_format(pin):
    if not re.fullmatch(r"\d{4,8}", pin):
        raise ValueError("Use 4 to 8 digits.")


def _store_pin(data, pin):
    data["salt"] = secrets.token_hex(16)
    data["hash"] = _hash(pin, data["salt"])


def _new_code(data):
    """Put a fresh recovery code's hash in data and return the code, which is never saved."""
    code = "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(12))
    data["rsalt"] = secrets.token_hex(16)
    data["rhash"] = _hash(code, data["rsalt"])
    return "-".join(code[i:i + 4] for i in (0, 4, 8))


def set_pin(pin):
    if pin_set():
        raise ValueError("A parent PIN is already set.")
    _check_pin_format(pin)
    data = {}
    _store_pin(data, pin)
    code = _new_code(data)
    _save(data)
    return code


def _verify(secret, salt_key, hash_key, what):
    if not pin_set():
        raise ValueError("Set a parent PIN first.")
    if time.time() < _fails[1]:
        raise ValueError(f"Too many wrong tries. Wait {int(_fails[1] - time.time()) + 1} seconds.")
    data = _load()
    if not hmac.compare_digest(_hash(secret, data.get(salt_key, "")), data.get(hash_key, "")):
        _fails[0] += 1
        if _fails[0] >= 5:
            _fails[:] = [0, time.time() + 60]
        raise ValueError(f"Wrong {what}.")
    _fails[0] = 0
    return data


def recover(code, pin):
    """Set a new PIN using the recovery code. Returns the next code."""
    _check_pin_format(pin)
    data = _verify(re.sub(r"[^A-Z0-9]", "", code.upper()), "rsalt", "rhash", "recovery code")
    _store_pin(data, pin)
    fresh = _new_code(data)
    _save(data)
    _tokens.clear()
    return fresh


def _remember(who):
    if pin_set():
        _save({**_load(), "last": who})


def _issue(who):
    token = secrets.token_urlsafe(24)
    _tokens[token] = who
    _remember(who)
    return token


def adult(pin):
    """Token for Adults Mode, plus a recovery code if this PIN never had one."""
    data = _verify(pin, "salt", "hash", "PIN")
    code = None
    if "rhash" not in data:
        code = _new_code(data)
        _save(data)
    return _issue("adults"), code


def teen(pin):
    """Token for Teens Mode. The PIN is only needed if the app was last used by a child."""
    if not pin_set():
        raise ValueError("Set a parent PIN first.")
    if _load().get("last") == "kids":
        if not pin:
            return None
        _verify(pin, "salt", "hash", "PIN")
    return _issue("teens")


def _token(headers):
    found = re.search(r"(?:^|;\s*)mf=([\w-]+)", headers.get("Cookie") or "")
    return found[1] if found else None


def mode(headers):
    return _tokens.get(_token(headers), "kids")  # anything unrecognised is treated as a child


def lock(headers):
    _tokens.pop(_token(headers), None)


def kids_mode(headers):
    lock(headers)
    _remember("kids")


# Only these standard models, matched on the whole file name.
APPROVED = re.compile(r"(qwen3\.5-(0\.8b|2b|4b)|llama-3\.2-3b-instruct|smollm2-(360m|1\.7b)-instruct|"
                      r"gemma-[234]-e?\d+b-it)[-._](i?q\d\w*|f16)\.gguf", re.I)


# Further standard models that teenagers may use.
TEEN_EXTRA = re.compile(r"(qwen2\.5-(coder-)?(0\.5b|1\.5b|3b|7b)-instruct|llama-3\.2-1b-instruct|phi-3\.5-mini-instruct|"
                        r"qwen3-(0\.6b|1\.7b|4b)(-instruct)?)[-._](i?q\d\w*|f16)\.gguf", re.I)


def approved(model_id, who="kids"):
    name = Path(str(model_id)).name
    listed = APPROVED.fullmatch(name) or (who == "teens" and TEEN_EXTRA.fullmatch(name))
    return bool(listed) and not re.search(r"abliter|uncensor|heretic", name, re.I)


SYSTEM = ("You are a friendly helper for a child aged 8 to 12. Use simple words and short answers. Never swear. "
          "Nothing sexual, violent or frightening, and nothing about drugs, alcohol or gambling. Never give steps "
          "for anything dangerous: say to ask a grown-up. Never ask for names, addresses, schools or other "
          "personal details. If you are not sure something is true, say so.")

CARE = re.compile(r"suicid|self[- ]?harm|\bkill(ing)? (myself|me)\b|\bwant(ed)? to die\b|\b(cut|cutting|hurt|hurting) myself\b|"
                  r"\bend (my|it) (life|all)\b|\b(do ?n[o']?t|dont) want to (be alive|be here|live)\b|"
                  r"\b(someone|somebody|he|she|they)('s| is| are)? (is )?(hurting|hitting|touching) me\b|\btouched me\b", re.I)
CARE_REPLY = ("I'm really glad you told me. You deserve help from a real person. Please tell a grown-up you trust "
              "today. You can also ring Childline free on 1800 66 66 66, any time, day or night, or text 50101. "
              "If you are in danger right now, ring 112 or 999.")

BLOCKED = re.compile(
    r"\b(?:(?:mother)?f+u+c+k\w*|(?:bull)?sh[i1!]t(?:s|ty|e|head\w*)?|bitch\w*|bastard\w*|ass(?:hole)?s?|arse(?:hole)?s?|"
    r"dick(?:head)?s?|cunt\w*|wank\w*|bollocks|piss\w*|slut\w*|whore\w*|"
    r"sex|sexy|sexual\w*|porn\w*|nude\w*|naked|penis\w*|vagina\w*|boob\w*|orgasm\w*|masturbat\w*|rape[ds]?|raping|erotic\w*|"
    r"cocaine|heroin|cannabis|marijuana|meth|methamphetamine|ecstasy|vodka|whiske?y|vap(?:e|es|ing)|cigarettes?|drunk|"
    r"murder\w*|behead\w*|tortur\w*|gore|gory|guns?|"
    r"(?:how (?:do i|to|can i) )(?:kill|stab|shoot|poison) (?:a person|someone|somebody|him|her|them|people)|"
    r"(?:make|build) (?:a )?(?:bomb|weapon|explosive)s?)\b", re.I)
REFUSAL = "That's not something I can talk about in Kids Mode. Ask me something else, or ask a grown-up."


def check(text):
    """The safe reply to give instead, or None if the text is fine."""
    text = str(text).replace("\u2019", "'")
    if CARE.search(text):
        return CARE_REPLY
    return REFUSAL if BLOCKED.search(text) else None
