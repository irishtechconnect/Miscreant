"""M-Cartridges: any folder of .gguf Game Modules, on the device or on a memory stick.

One cartridge is the save slot, where downloads go. A cartridge inserted from here on is for adults
only until a parent allows it for Kids and Teens. Allowing records a fingerprint of each approved
file, so a different file that borrows an approved name is still refused.
"""
import hashlib
import json
import os
import string
import sys
from pathlib import Path

import kids

HERE = Path(__file__).parent
ENABLED = "com.termux" not in sys.prefix  # M-Cartridges are off on Android, which scans plain folders
SETTINGS, OLD_FOLDERS = HERE / "settings.json", HERE / "folders.json"
DEPTH = 6  # folder levels searched inside a cartridge
_default = None
_prints = {}


def init(default):
    global _default
    _default = Path(default).resolve()


def _builtins():
    """The app's own slot and the Downloads folders: always plugged in."""
    out = [_default]
    for d in ("~/storage/downloads", "~/Downloads"):
        p = Path(d).expanduser()
        if p.is_dir() and p.resolve() not in out:
            out.append(p.resolve())
    return out


def _load():
    try:
        data = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if "carts" not in data:  # folders chosen before M-Cartridges stay trusted
        old = [data["dir"]] if data.get("dir") else []
        try:
            old += json.loads(OLD_FOLDERS.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        data["carts"] = [{"path": p, "kids": "all"} for p in dict.fromkeys(str(Path(o).resolve()) for o in old)
                         if Path(p) not in _builtins()]
    data["carts"] = [c for c in data["carts"]
                     if c["path"] == data.get("dir") or not any(covers(b, c["path"]) for b in _builtins())]
    return data


def covers(root, folder):
    """Would a search of root already reach this folder?"""
    root, folder = Path(root), Path(folder)
    if not folder.is_relative_to(root):
        return False
    parts = folder.relative_to(root).parts
    return len(parts) <= DEPTH and not any(p.startswith(".") for p in parts)


def _save(data):
    SETTINGS.write_text(json.dumps(data), encoding="utf-8")


def save_dir():
    """Where downloads go. Falls back to the built-in slot if the chosen one has been pulled out."""
    chosen = _load().get("dir") if ENABLED else None
    return Path(chosen) if chosen and Path(chosen).is_dir() else _default


def walk(root, depth=DEPTH):
    """The .gguf files under root, skipping hidden folders and anything unreadable."""
    root = Path(root)
    top = len(root.parts)
    for here, dirs, files in os.walk(root, onerror=lambda e: None):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".")) if len(Path(here).parts) - top < depth else []
        for f in sorted(files):
            if f.lower().endswith(".gguf") and not f.startswith("."):
                yield Path(here) / f


def count(root, depth=DEPTH, limit=10_000):
    n = 0
    for p in walk(root, depth):
        if "mmproj" not in p.name.lower():
            n += 1
            if n >= limit:
                break
    return n


def roots():
    """(folder, trust) pairs. Inserted cartridges first, so a copy in a built-in slot wins a tie."""
    return ([(Path(c["path"]), c["kids"]) for c in _load()["carts"]]
            + [(p, "all") for p in _builtins()])


def found():
    seen = {}
    for root, _ in roots():
        if root.is_dir():
            for p in walk(root):
                seen.setdefault(p.resolve(), p)
    return list(seen.values())


def label(path):
    path = Path(path)
    if path == _default:
        return "Built-in slot"
    return path.name or str(path)


def label_for(file):
    file = Path(file).resolve()
    inside = [r for r, _ in roots() if file.is_relative_to(r)]
    return label(max(inside, key=lambda r: len(r.parts))) if inside else "this device"


def fingerprint(file):
    """Size plus a hash of the first and last megabyte: quick enough for big files on a stick."""
    st = file.stat()
    key = (str(file), st.st_size, st.st_mtime_ns)
    if key not in _prints:
        h = hashlib.sha256(str(st.st_size).encode())
        with open(file, "rb") as f:
            h.update(f.read(1 << 20))
            f.seek(max(st.st_size - (1 << 20), 0))
            h.update(f.read(1 << 20))
        _prints[key] = h.hexdigest()
    return _prints[key]


def trusted(model_id):
    """May Kids and Teens use this file? The name rules in kids.py apply as well."""
    if str(model_id).startswith("get:"):
        return True  # not on the device, so there is nothing to load
    try:
        file = Path(str(model_id)).resolve()
        for root, allow in roots():
            if file.is_relative_to(root) and (allow == "all" or (allow and fingerprint(file) in allow)):
                return True
    except OSError:
        pass
    return False


def added(file):
    """A download finished: record it if its cartridge is already allowed for Kids and Teens."""
    data = _load()
    for c in data["carts"]:
        if isinstance(c["kids"], list) and file.resolve().is_relative_to(c["path"]):
            c["kids"].append(fingerprint(file))
            _save(data)


def insert(path):
    p = Path(str(path).strip()).expanduser()
    if not str(path).strip() or not p.is_dir():
        raise ValueError("That folder was not found.")
    p = p.resolve()
    if p == Path(p.anchor):
        raise ValueError("Pick a folder, not the whole drive system.")
    data = _load()
    inside = next((r for r, _ in roots() if covers(r, p)), None)
    if inside:
        raise ValueError(f"Already in your console: it is part of {label(inside)}.")
    # Without cartridges an adult adds a plain folder, and the Kids and Teens name rules cover it
    data["carts"].append({"path": str(p), "kids": None if ENABLED else "all"})
    _save(data)
    return str(p)


def _entry(data, path):
    return next((c for c in data["carts"] if c["path"] == str(path)), None)


def eject(path):
    data = _load()
    if str(path) == str(save_dir()):
        raise ValueError("That is the save slot. Choose another save slot first.")
    if not _entry(data, path):
        raise ValueError("That cartridge can't be ejected.")
    data["carts"].remove(_entry(data, path))
    _save(data)  # nothing on the cartridge is deleted


def set_save(path):
    if Path(str(path)) not in [r for r, _ in roots()] or not Path(str(path)).is_dir():
        raise ValueError("Insert that M-Cartridge first.")
    _save({**_load(), "dir": str(path)})


def allow_kids(path, on):
    data = _load()
    c = _entry(data, path)
    if not c:
        raise ValueError("Built-in slots already follow the Kids and Teens rules.")
    if on and not Path(c["path"]).is_dir():
        raise ValueError("Plug that M-Cartridge in first.")
    c["kids"] = [fingerprint(f) for f in walk(c["path"]) if kids.approved(str(f), "teens")] if on else None
    _save(data)
    return len(c["kids"] or [])


def listing():
    save, inserted = save_dir(), {c["path"] for c in _load()["carts"]}
    out = []
    for root, allow in dict(roots()).items():
        here = root.is_dir()
        out.append({"path": str(root), "name": label(root), "present": here, "modules": count(root) if here else 0,
                    "save": root == save, "builtin": str(root) not in inserted, "kids": allow is not None})
    return sorted(out, key=lambda c: (not c["save"], not c["builtin"]))


def drives():
    """Removable places where a cartridge might turn up."""
    spots = []
    if sys.platform == "win32":
        spots = [Path(f"{d}:\\") for d in string.ascii_uppercase if d not in "ABC"]
    else:
        for pattern in ("/media/*", "/media/*/*", "/run/media/*/*", "/storage/????-????"):
            spots += Path("/").glob(pattern[1:])
        spots.append(Path("~/storage/external-1").expanduser())
    out = []
    for p in spots:
        try:
            if p.is_dir() and any(p.iterdir()) and p.resolve() not in out:
                out.append(p.resolve())
        except OSError:
            pass
    # /media/<user> only holds the drives, so leave it out when its children are listed
    return [p for p in out if os.path.ismount(p) or not any(q.parent == p for q in out)]


def detected():
    """Removable drives holding modules that have not been inserted yet."""
    if not ENABLED:
        return []
    have = [r for r, _ in roots()]
    out = []
    for p in drives():
        if not any(p.is_relative_to(r) or r.is_relative_to(p) for r in have):
            n = count(p, depth=3, limit=500)
            if n:
                out.append({"path": str(p), "name": label(p), "modules": n})
    return out


def browse(path=""):
    """Folder names only, for the on-screen folder picker."""
    if not path:
        places = [{"path": str(p), "name": label(p), "kind": "drive"} for p in drives()]
        for name, d in (("Home", "~"), ("Phone storage", "~/storage/shared")):
            p = Path(d).expanduser()
            if p.is_dir():
                places.append({"path": str(p.resolve()), "name": name, "kind": "folder"})
        return {"path": "", "parent": None, "folders": places, "modules": 0}
    p = Path(path).expanduser().resolve()
    try:
        names = sorted((d for d in p.iterdir() if not d.name.startswith(".") and d.is_dir()),
                       key=lambda d: d.name.lower())
    except OSError:
        raise ValueError("That folder can't be opened.")
    return {"path": str(p), "parent": "" if p == Path(p.anchor) else str(p.parent),
            "folders": [{"path": str(d), "name": d.name, "kind": "folder"} for d in names[:300]],
            "modules": count(p, depth=3, limit=500)}
