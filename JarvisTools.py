"""Local PC and web tools for the J.A.R.V.I.S. console (Windows).

Safety tiers
  auto     runs immediately (open apps/sites, search, read pages, diagnostics,
           volume/media, lock screen, find files)
  confirm  shown to Sir as a confirmation card; runs only after he clicks Confirm
  block    refused outright (dangerous commands, protected files)

Any tool that reads outside content (web pages, files, email...) marks the
request as "tainted": after that, every non-read action needs confirmation,
so text hidden in a page or email can never trigger an action by itself.
"""
from __future__ import annotations

import datetime as dt
import html as htmllib
import os
import re
import shutil
import subprocess
import time
import urllib.parse
import webbrowser
from pathlib import Path

HOME = Path.home()
USER_DIRS = [HOME / d for d in ("Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music")]
NOTES_DIR = HOME / "Documents" / "Jarvis Notes"
IS_WIN = os.name == "nt"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"


def _clip(text, limit: int) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


# =============================================================== path safety
BLOCKED_PARTS = (".ssh", ".gnupg", ".aws", ".azure", ".kube", "appdata", "credential", "password",
                 "passwd", "secret", ".env", "token", "wallet", "keystore", "id_rsa", ".pem", ".key",
                 ".pfx", ".p12", ".kdbx", "cookies", "login data")
EXEC_SUFFIXES = {".exe", ".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".msi", ".scr",
                 ".com", ".lnk", ".reg", ".hta", ".jar", ".py", ".pyw"}
TEXT_SUFFIXES = {".txt", ".md", ".csv", ".json", ".log", ".html", ".htm", ".css", ".xml", ".yaml",
                 ".yml", ".ini", ".toml", ".py", ".js", ".ts", ".sql"}


def safe_path(raw: str, must_exist: bool = True) -> Path:
    p = Path(os.path.expandvars(os.path.expanduser(str(raw or "").strip().strip('"'))))
    if not p.is_absolute():
        p = HOME / p
    p = p.resolve()
    if p != HOME and HOME not in p.parents:
        raise ValueError("Only files inside your user folder are allowed.")
    low = str(p).lower().replace("/", "\\")
    if any(part in low for part in BLOCKED_PARTS):
        raise ValueError("That location is protected (keys, passwords or app data).")
    if must_exist and not p.exists():
        raise ValueError(f"Not found: {p}")
    return p


# =============================================================== Windows helpers
def _key(vk: int, times: int = 1) -> None:
    import ctypes
    user32 = ctypes.windll.user32
    for _ in range(times):
        user32.keybd_event(vk, 0, 0, 0)
        user32.keybd_event(vk, 0, 2, 0)
        time.sleep(0.01)


def _chrome() -> str | None:
    for base in (os.environ.get("PROGRAMFILES", r"C:\Program Files"),
                 os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
                 os.environ.get("LOCALAPPDATA", "")):
        path = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
        if base and path.exists():
            return str(path)
    return shutil.which("chrome")


def _launch(target: str) -> None:
    if IS_WIN:
        os.startfile(target)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", target])


# =============================================================== apps & sites
SITES = {
    "youtube": "https://www.youtube.com", "gmail": "https://mail.google.com", "google": "https://www.google.com",
    "google calendar": "https://calendar.google.com", "google drive": "https://drive.google.com",
    "drive": "https://drive.google.com", "github": "https://github.com", "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai", "linkedin": "https://www.linkedin.com", "instagram": "https://www.instagram.com",
    "facebook": "https://www.facebook.com", "twitter": "https://x.com", "whatsapp web": "https://web.whatsapp.com",
    "amazon": "https://www.amazon.in", "flipkart": "https://www.flipkart.com", "maps": "https://maps.google.com",
    "google maps": "https://maps.google.com", "news": "https://news.google.com", "hostinger": "https://hpanel.hostinger.com",
    "netflix": "https://www.netflix.com", "canva": "https://www.canva.com", "elevenlabs": "https://elevenlabs.io",
}
APPS = {
    "chrome": "chrome", "google chrome": "chrome", "edge": "msedge", "microsoft edge": "msedge",
    "notepad": "notepad", "calculator": "calc", "calc": "calc", "paint": "mspaint",
    "explorer": "explorer", "file explorer": "explorer", "files": "explorer", "my files": "explorer",
    "command prompt": "cmd", "cmd": "cmd", "powershell": "powershell", "terminal": "wt",
    "task manager": "taskmgr", "settings": "ms-settings:", "control panel": "control",
    "vs code": "code", "vscode": "code", "visual studio code": "code", "word": "winword",
    "excel": "excel", "powerpoint": "powerpnt", "outlook": "outlook", "spotify": "spotify:",
    "whatsapp": "whatsapp:", "camera": "microsoft.windows.camera:", "store": "ms-windows-store:",
    "microsoft store": "ms-windows-store:", "snipping tool": "ms-screenclip:", "clock": "ms-clock:",
    "android studio": "studio64", "ollama": "ollama app",
}
FOLDERS = {"downloads": HOME / "Downloads", "documents": HOME / "Documents", "desktop": HOME / "Desktop",
           "pictures": HOME / "Pictures", "videos": HOME / "Videos", "music": HOME / "Music"}


def _start_menu_match(name: str) -> Path | None:
    roots = [Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
             Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "Microsoft/Windows/Start Menu/Programs"]
    best, score = None, 0
    for root in roots:
        if not root.exists():
            continue
        for lnk in root.rglob("*.lnk"):
            stem = lnk.stem.lower()
            if "uninstall" in stem:
                continue
            s = 3 if stem == name else 2 if stem.startswith(name) else 1 if name in stem else 0
            if s > score:
                best, score = lnk, s
    return best


def open_url(url: str) -> dict:
    url = str(url or "").strip()
    if not re.match(r"(?i)^https?://", url):
        url = "https://" + url.lstrip("/")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return {"error": "Only web addresses (http/https) can be opened."}
    chrome = _chrome()
    if chrome:
        subprocess.Popen([chrome, url])
    else:
        if not webbrowser.open(url): return {"error":"Browser did not accept the request."}
    return {"message": f"Opened {parts.netloc} in the browser.", "url": url}


def open_app(name: str) -> dict:
    raw = str(name or "").strip().strip('"')
    # A file path was passed as an app name: open it as a file (same safety rules as open_file).
    if re.search(r"[\\/]", raw) and re.search(r"\.[A-Za-z0-9]{1,5}$", raw):
        if _risk_open_file({"path": raw}) == "auto":
            return open_file(raw)
        return {"error": "That is a file, not an app. Use open_file with the full path so Sir can confirm it."}
    n = re.sub(r"(?i)^(the|my)\s+|\s+(app|application|website|site|please)$", "", str(name or "").strip().lower()).strip(" .!?")
    if not n:
        return {"error": "Which application, Sir?"}
    if n in SITES:
        return open_url(SITES[n])
    if n in FOLDERS:
        _launch(str(FOLDERS[n]))
        return {"message": f"Opened your {n.title()} folder."}
    if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+(/\S*)?", n):
        return open_url(n)
    target = APPS.get(n)
    try:
        if target:
            _launch(target)
            return {"message": f"Launched {n.title()}."}
        lnk = _start_menu_match(n) if IS_WIN else None
        if lnk:
            _launch(str(lnk))
            return {"message": f"Launched {lnk.stem}."}
    except OSError as exc:
        return {"error": f"Windows could not open {n}: {_clip(exc, 120)}"}
    return {"error": f"I could not find an application called {n!r} on this PC."}


def _client_phone(name: str) -> str:
    """Find a phone number for a client name in the local Studio tracker."""
    import sqlite3
    from contextlib import closing
    db = HOME / "AppData/Local/JarvisVoiceConsole/studio-clients.sqlite3"
    if not db.exists() or not name:
        return ""
    with closing(sqlite3.connect(db, timeout=3)) as con:
        for company, contact in con.execute("SELECT company, contact FROM clients"):
            text = f"{company} {contact}".lower()
            if all(word in text for word in name.lower().split()[:3]):
                m = re.search(r"(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}", contact or "")
                if m:
                    return m[0]
    return ""


def whatsapp_message(to: str = "", message: str = "") -> dict:
    """Open WhatsApp with the message typed in. Sir checks it and presses Send himself."""
    text = str(message or "").replace("\\n", "\n").strip()
    if not text:
        return {"error": "What should the message say?"}
    if len(text) > 1500:
        return {"error": "That message is too long for a quick WhatsApp. Please shorten it."}
    who = str(to or "").strip()
    digits = re.sub(r"\D", "", who)
    if len(digits) < 10 and who:
        digits = re.sub(r"\D", "", _client_phone(who))
    if len(digits) == 10:
        digits = "91" + digits
    elif len(digits) == 11 and digits.startswith("0"):
        digits = "91" + digits[1:]
    if digits and not 11 <= len(digits) <= 15:
        return {"error": f"{who} does not look like a valid phone number."}
    url = "https://api.whatsapp.com/send?" + urllib.parse.urlencode({**({"phone": digits} if digits else {}), "text": text})
    opened = open_url(url)
    if "error" in opened:
        return opened
    target = f"+{digits}" if digits else (f"{who} (no number saved, so pick the chat in WhatsApp)" if who else "the contact you choose")
    return {"message": f"WhatsApp is open with the message for {target}. Check it and press Send yourself. Nothing was sent."}


def open_web_search(query: str) -> dict:
    q = str(query or "").strip()
    if not q:
        return {"error": "What should I search for?"}
    res = open_url("https://www.google.com/search?q=" + urllib.parse.quote_plus(q))
    res["message"] = f"Search results for {q!r} are on screen."
    return res


# =============================================================== web reading
def _http_get(url: str, params: dict | None = None, limit: int = 2_000_000):
    import httpx
    with httpx.Client(follow_redirects=True, timeout=12, headers={"User-Agent": UA}) as client:
        r = client.get(url, params=params)
        r.raise_for_status()
        return r.text[:limit], r.headers.get("content-type", "")


def _html_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|noscript|svg|head|nav|footer)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr)>", "\n", raw)
    text = htmllib.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))
    return re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"\n\s*\n+", "\n", text)).strip()


def _ddg(q: str, max_results: int) -> list:
    import httpx
    headers = {"User-Agent": UA, "Accept-Language": "en-IN,en;q=0.9", "Referer": "https://html.duckduckgo.com/"}
    with httpx.Client(follow_redirects=True, timeout=12, headers=headers) as client:
        r = client.post("https://html.duckduckgo.com/html/", data={"q": q, "kl": "in-en"})
        page = r.text
        if 'class="result__a"' not in page:
            raise RuntimeError(f"HTTP {r.status_code}, {len(page)} bytes, no results markup")
    results = []
    for m in re.finditer(r'(?s)class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</a>', page):
        href = htmllib.unescape(m.group(1))
        if "uddg=" in href:
            href = urllib.parse.unquote(urllib.parse.parse_qs(urllib.parse.urlsplit(href).query).get("uddg", [href])[0])
        if "duckduckgo.com/y.js" in href:  # ads
            continue
        results.append({"title": _clip(_html_text(m.group(2)), 100), "url": href, "snippet": _clip(_html_text(m.group(3)), 220)})
        if len(results) >= max_results:
            break
    return results


def _bing(q: str, max_results: int) -> list:
    page, _ = _http_get("https://www.bing.com/search", {"q": q, "setlang": "en-IN", "cc": "IN"})
    if "b_algo" not in page:
        raise RuntimeError(f"{len(page)} bytes, no b_algo results markup")
    results = []
    for block in re.findall(r'(?s)<li class="b_algo"(.*?)</li>', page):
        link = re.search(r'(?s)<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block)
        if not link:
            continue
        snip = re.search(r'(?s)<p[^>]*>(.*?)</p>', block) or re.search(r'(?s)class="b_caption"[^>]*>(.*?)</div>', block)
        results.append({"title": _clip(_html_text(link.group(2)), 100), "url": htmllib.unescape(link.group(1)),
                        "snippet": _clip(_html_text(snip.group(1)) if snip else "", 220)})
        if len(results) >= max_results:
            break
    return results


# Search uses the lighter models first (separate rate limits from the chat model).
GEMINI_MODELS = [m for m in dict.fromkeys([os.environ.get("GEMINI_SEARCH_MODEL", "").strip(), "gemini-3.5-flash-lite",
                 "gemini-2.5-flash", "gemini-3.6-flash", "gemini-3.8-flash"]) if m]


def _gemini_search(q: str) -> dict | None:
    """Answer with Gemini grounded on live Google Search results (needs GEMINI_API_KEY)."""
    key = globals().get("jarvis_key") or os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    import httpx
    prompt = ("Search Google and answer briefly and factually for a user in India. Give exact figures with "
              "their date or season where relevant. Question: " + q)
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "tools": [{"googleSearch": {}}]}
    last = ""
    for model in GEMINI_MODELS:
        try:
            r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                           json=body, headers={"x-goog-api-key": key}, timeout=20)
        except httpx.TimeoutException:
            last = f"{model}: timeout"
            continue
        if r.status_code in (429, 500, 503) or (r.status_code in (400, 404) and "model" in r.text.lower()):
            last = f"{model}: HTTP {r.status_code}"
            continue
        if r.status_code != 200:
            raise RuntimeError(f"Gemini search HTTP {r.status_code}: {r.text[:160]}")
        cand = (r.json().get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []) if not p.get("thought"))
        chunks = (cand.get("groundingMetadata") or {}).get("groundingChunks") or []
        sources = [{"title": _clip((c.get("web") or {}).get("title", ""), 80), "url": (c.get("web") or {}).get("uri", "")}
                   for c in chunks if c.get("web")][:5]
        if text.strip():
            return {"query": q, "source": "google (gemini)", "answer": text.strip()[:1800], "sources": sources}
        last = f"{model}: empty answer"
    raise RuntimeError("Gemini search unavailable (" + last + ")")


def search_web(query: str, max_results: int = 5) -> dict:
    q = str(query or "").strip()
    if not q:
        return {"error": "Empty search."}
    max_results = max(1, min(int(max_results or 5), 8))
    problems = []
    try:
        grounded = _gemini_search(q)
        if grounded:
            return grounded
    except Exception as exc:
        problems.append(f"gemini: {type(exc).__name__}: {str(exc)[:160]}")
    for name, engine in (("duckduckgo", _ddg), ("bing", _bing)):
        try:
            results = engine(q, max_results)
            if results:
                return {"query": q, "source": name, "count": len(results), "results": results}
            problems.append(f"{name}: no results")
        except Exception as exc:
            problems.append(f"{name}: {type(exc).__name__}: {str(exc)[:160]}")
    # Nothing readable: show Sir the results in Chrome instead of guessing.
    print("[search_web] nothing readable:", " | ".join(problems), flush=True)
    open_web_search(q)
    return {"error": "Web search returned nothing readable (" + "; ".join(problems) + "). "
                     "Google results were opened in Chrome for Sir instead. Say so; do not guess an answer."}


def read_webpage(url: str, max_chars: int = 2500) -> dict:
    url = str(url or "").strip()
    if not re.match(r"(?i)^https?://", url):
        url = "https://" + url
    try:
        raw, ctype = _http_get(url)
    except Exception as exc:
        return {"error": f"Could not load the page ({type(exc).__name__})."}
    text = _html_text(raw) if "html" in ctype or "<html" in raw[:500].lower() else raw
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw)
    max_chars = max(500, min(int(max_chars or 2500), 3000))
    return {"url": url, "title": _clip(htmllib.unescape(title.group(1)) if title else "", 120),
            "truncated": len(text) > max_chars, "text": text[:max_chars]}


# =============================================================== system
def memory_apps():
    import psutil
    from collections import Counter

    sizes, counts = Counter(), Counter()
    for proc in psutil.process_iter(["name", "memory_info"]):
        info = proc.info
        if info["name"] and info["memory_info"]:
            name = info["name"].casefold()
            sizes[name] += info["memory_info"].rss
            counts[name] += 1
    return [(name, size, counts[name]) for name, size in sizes.most_common()]


def audit_request(text):
    query = text.lower().strip(" .!?")
    if re.search(r"\b(delete|remove|erase|send|email|upload|uninstall|close|kill)\b", query):
        return None
    if re.search(r"\b(system audit|scan the entire system|scan my entire system|audit the system|audit my (pc|laptop|system)|full audit|scan (my |the )?(entire )?(pc|laptop|system)|health check)\b", query):
        return "full"
    if re.search(r"\b(storage audit|scan storage|scan my storage|disk scan|scan downloads|duplicate files|find duplicates|unnecessary files|cleanup candidates|storage scan|disk audit)\b", query):
        return "storage"
    if re.search(r"\b(performance check|performance audit|startup audit|ram audit|check (my )?(ram|memory)|ram usage|memory audit|why is my (pc|laptop|computer) (so )?slow|ram check)\b", query):
        return "ram"


def startup_inventory():
    """Names only. Do not display or retain command lines, paths or registry values."""
    if os.name != "nt":
        return ["Startup inventory requires Windows."]
    import winreg
    lines = ["", "Startup registrations (may be disabled)"]
    for scope, hive, sub in [
        ("User",winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run"),
        ("PC",winreg.HKEY_LOCAL_MACHINE,r"Software\Microsoft\Windows\CurrentVersion\Run"),
        ("PC 32-bit",winreg.HKEY_LOCAL_MACHINE,r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run")]:
        try:
            with winreg.OpenKey(hive,sub,0,winreg.KEY_QUERY_VALUE) as key:
                names = [winreg.EnumValue(key,i)[0] for i in range(winreg.QueryInfoKey(key)[1])]
        except FileNotFoundError:
            names=[]
        except OSError:
            lines.append(scope+" Run key unavailable")
            continue
        lines.append(scope+" Run: "+(", ".join(sorted(names)) or "none listed"))
    for label, env in [("User","APPDATA"),("Shared","ProgramData")]:
        if not os.environ.get(env):
            lines.append(label+" startup folder unavailable")
            continue
        root=Path(os.environ[env])/"Microsoft/Windows/Start Menu/Programs/Startup"
        try:
            names=sorted(p.name for p in root.iterdir() if p.name.lower()!="desktop.ini" and p.is_file())
            lines.append(label+" folder: "+(", ".join(names) or "none listed"))
        except OSError:
            lines.append(label+" startup folder unavailable")
    lines.append("Review enabled status in Task Manager > Startup apps. Services and scheduled tasks are excluded.")
    return lines


def memory_audit(cancel):
    import psutil
    from collections import defaultdict
    samples=[]
    grouped=defaultdict(list)
    psutil.cpu_percent(None)
    for i in range(4):
        if cancel.is_set() or (i and cancel.wait(1)):
            return []
        vm=psutil.virtual_memory()
        if i:
            samples.append((round(vm.available / 2**20),vm.percent,psutil.cpu_percent(None)))
        for name,size,count in memory_apps():
            grouped[name].append((size,count))
    lines=["Performance check / local only", f"RAM {vm.total/2**30:.2f} GiB",
           "Available MiB    RAM used    CPU busy"]
    lines.extend(f"{free:>8}         {ram:5.1f}%      {cpu:5.1f}%" for free,ram,cpu in samples)
    lines.append(f"Windows uptime {max(0,time.time()-psutil.boot_time())/3600:.1f} hours")
    rows=sorted(((sum(v[0] for v in vals)/len(vals),name,len(vals),max(v[1] for v in vals))
                 for name,vals in grouped.items()), reverse=True)
    partial=len(rows)<12
    if partial:
        lines.append("Limited process visibility. Check Task Manager > Processes > Memory for a full ranking.")
    lines+=["","Visible working sets / mean while present, peak, samples, peak process count",
            "Shared memory may overlap. These sizes are not guaranteed savings."]
    for size,name,n,count in rows[:12]:
        peak=max(x[0] for x in grouped[name])
        lines.append(f"{size/2**20:6.0f} MiB   {peak/2**20:6.0f} MiB   {n}/4   {name} ({count})")
    if min(x[1] for x in samples)>=85:
        lines.append("Sustained high RAM use. Save work and review unused apps or tabs first.")
        optional={"chrome.exe","msedge.exe","claude.exe","chatgpt.exe","firefox.exe","discord.exe","teams.exe","ollama.exe"}
        names=[name for size,name,n,count in rows if name in optional and size>=150*2**20 and n>=3]
        if names and not partial:
            lines.append("Review if unused: "+", ".join(names[:3]))
    if not cancel.is_set():
        lines.extend(startup_inventory())
    return lines


def storage_audit(cancel):
    import hashlib
    import stat
    from collections import defaultdict

    disk = shutil.disk_usage(HOME)
    lines = [f"{HOME.anchor}   {disk.free / 2**30:.1f} GiB free of {disk.total / 2**30:.1f} GiB",
             "Logical file sizes. Compressed files may use less disk space."]
    downloads = HOME / "Downloads"
    roots = [downloads, HOME / "Desktop", HOME / "Documents", HOME / "Videos",
             HOME / "Pictures", HOME / "Music", Path(os.environ.get("TEMP") or HOME / "AppData/Local/Temp")]
    skip_dirs = {".git", ".venv", "node_modules", "__pycache__", "venv"}
    deadline = time.monotonic() + 30
    cutoff = time.time() - 7 * 86400
    groups = defaultdict(list)
    installers, large = [], []
    scanned = skipped = errors = old_temp = 0
    limit = False
    for root in roots:
        temp = root == roots[-1]
        stack = [root]
        while stack and not limit:
            if cancel.is_set():
                return []
            if time.monotonic() >= deadline:
                limit = True
                break
            folder = stack.pop()
            try:
                if getattr(folder.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or folder.is_symlink():
                    skipped += 1
                    continue
                with os.scandir(folder) as entries:
                    for entry in entries:
                        if cancel.is_set():
                            return []
                        if scanned >= 50000 or time.monotonic() >= deadline:
                            limit = True
                            break
                        try:
                            info = entry.stat(follow_symlinks=False)
                        except OSError:
                            errors += 1
                            continue
                        flags = getattr(info, "st_file_attributes", 0)
                        if flags & (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_OFFLINE) or entry.is_symlink():
                            skipped += 1
                            continue
                        path = Path(entry.path)
                        if entry.name.lower() in skip_dirs or any(part in entry.name.lower() for part in BLOCKED_PARTS):
                            skipped += 1
                            continue
                        if stat.S_ISDIR(info.st_mode):
                            stack.append(path)
                            continue
                        if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
                            skipped += 1
                            continue
                        scanned += 1
                        size = info.st_size
                        if temp:
                            if info.st_mtime < cutoff:
                                old_temp += size
                            continue
                        if root == downloads and path.suffix.lower() in {".exe", ".msi", ".msix", ".msixbundle"}:
                            installers.append((size, path))
                        elif size >= 100 * 2**20:
                            large.append((size, path))
                        if size and (size >= 2**20 or path.suffix.lower() in {".zip",".7z",".rar",".msi",".exe"}):
                            groups[size].append((path, info.st_mtime_ns))
            except OSError:
                errors += 1
        if limit:
            break

    lines += ["", "Checked personal folders and user Temp", f"{scanned:,} files inspected. {skipped:,} exclusions. {errors} unavailable entries."]
    if limit:
        lines.append("Partial scan: reached 50,000 files or 30 seconds.")
    lines.append(f"Temp files older than 7 days: {old_temp / 2**20:.1f} MiB visible. Review in Windows Storage.")
    for title, items in [("Downloaded installers / keep if needed for reinstall", installers),
                         ("Other large files / review only", large)]:
        lines += ["", f"{title} ({len(items)}, {sum(n for n,_ in items)/2**20:.1f} MiB)"]
        for size, path in sorted(items, reverse=True)[:20]:
            lines.append(f"{size / 2**20:.1f} MiB   {path}")
        if len(items) > 20:
            lines.append("Showing the largest 20.")

    lines += ["", "SHA-256 matches / keep at least one copy",
              "Checks same-size files from 1 MiB, plus small archives and installers."]
    budget = 512 * 2**20
    matches = unverified = extra = 0
    for size, items in sorted(groups.items()):
        if len(items) < 2:
            continue
        hashes = defaultdict(list)
        for path, modified in items:
            if cancel.is_set():
                return []
            if size > budget or time.monotonic() >= deadline:
                unverified += 1
                continue
            budget -= size
            digest = hashlib.sha256()
            try:
                with path.open("rb") as stream:
                    for block in iter(lambda: stream.read(256 * 1024), b""):
                        if cancel.is_set():
                            return []
                        if time.monotonic() >= deadline:
                            raise TimeoutError
                        digest.update(block)
                    current = os.fstat(stream.fileno())
                if (current.st_size, current.st_mtime_ns) != (size, modified):
                    unverified += 1
                    continue
                hashes[digest.digest()].append(path)
            except OSError:
                unverified += 1
        for paths in hashes.values():
            if len(paths) < 2:
                continue
            matches += 1
            extra += (len(paths) - 1) * size
            if matches <= 15:
                lines.append(f"\n{size:,} bytes each, {len(paths)} copies")
                lines.extend(str(p) for p in paths[:8])
    lines += [f"{matches} groups. Extra copies: {extra:,} bytes. Showing up to 15 groups and 8 paths each.",
              f"{unverified} candidates unverified (512 MiB read budget, time limit or file unavailable).",
              "Categories can overlap. Review before removing anything."]
    return lines


def local_audit(kind, cancel):
    lines = []
    if kind in ("ram", "full"):
        lines.extend(memory_audit(cancel))
    if kind in ("storage", "full") and not cancel.is_set():
        lines.extend(["", *storage_audit(cancel)])
    return "\n".join(lines).strip()


def system_status() -> dict:
    import psutil
    vm = psutil.virtual_memory()
    out = {"cpu_percent": psutil.cpu_percent(interval=0.4),
           "ram": f"{vm.used / 2**30:.1f} of {vm.total / 2**30:.1f} GB used ({vm.percent:.0f}%)",
           "uptime": str(dt.timedelta(seconds=int(time.time() - psutil.boot_time())))}
    try:
        disk = psutil.disk_usage(str(HOME.anchor or "/"))
        out["disk"] = f"{disk.free / 2**30:.0f} GB free of {disk.total / 2**30:.0f} GB"
    except Exception:
        pass
    bat = getattr(psutil, "sensors_battery", lambda: None)()
    if bat:
        out["battery"] = f"{bat.percent:.0f}% ({'charging' if bat.power_plugged else 'on battery'})"
    out["available_mib"] = round(vm.available / 2**20)
    out["top_memory_apps"] = [
        f"{name} ({count} processes) {size / 2**20:.0f} MiB"
        for name, size, count in memory_apps()[:8]
    ]
    return out


def set_volume(action: str = "up", level: int | None = None) -> dict:
    action = str(action or "up").lower()
    if not IS_WIN:
        return {"error": "Volume control needs Windows."}
    if action in ("mute", "unmute", "toggle"):
        _key(0xAD)
        return {"message": "Toggled mute."}
    if action == "set" and level is not None:
        lvl = max(0, min(int(level), 100))
        _key(0xAE, 50)
        _key(0xAF, round(lvl / 2))
        return {"message": f"Volume set to about {lvl}%."}
    steps = 5
    _key(0xAF if action == "up" else 0xAE, steps)
    return {"message": f"Volume {'up' if action == 'up' else 'down'}."}


def media_control(action: str = "play_pause") -> dict:
    keys = {"play_pause": 0xB3, "play": 0xB3, "pause": 0xB3, "next": 0xB0, "previous": 0xB1, "stop": 0xB2}
    vk = keys.get(str(action or "").lower())
    if vk is None or not IS_WIN:
        return {"error": "Unknown media action."}
    _key(vk)
    return {"message": f"Media: {action.replace('_', '/')}."}


def lock_screen() -> dict:
    import ctypes
    ctypes.windll.user32.LockWorkStation()
    return {"message": "Workstation locked."}


def power_action(action: str) -> dict:
    action = str(action or "").lower()
    cmds = {"restart": ["shutdown", "/r", "/t", "15"], "shutdown": ["shutdown", "/s", "/t", "15"],
            "sleep": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], "sign_out": ["shutdown", "/l"]}
    if action not in cmds:
        return {"error": "Use restart, shutdown, sleep or sign_out."}
    subprocess.Popen(cmds[action])
    extra = " Type 'shutdown /a' within 15 seconds to abort." if action in ("restart", "shutdown") else ""
    return {"message": f"{action.replace('_', ' ').title()} initiated.{extra}"}


def close_app(name: str) -> dict:
    exe = re.sub(r"[^a-zA-Z0-9_.-]", "", str(name or ""))
    if not exe:
        return {"error": "Which app?"}
    exe = APPS.get(exe.lower(), exe)
    if not exe.lower().endswith(".exe"):
        exe += ".exe"
    r = subprocess.run(["taskkill", "/IM", exe], capture_output=True, text=True, timeout=15)
    if r.returncode != 0:
        return {"error": _clip(r.stderr or r.stdout or "Could not close it.", 200)}
    return {"message": f"Asked {exe} to close (unsaved work prompts will still appear)."}


# =============================================================== files
def find_files(query: str, folder: str = "") -> dict:
    words = [w for w in re.split(r"\s+", str(query or "").lower()) if w]
    if not words:
        return {"error": "What file name should I look for?"}
    roots = [safe_path(folder)] if folder else [d for d in USER_DIRS if d.exists()]
    hits, scanned, deadline = [], 0, time.monotonic() + 4
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            depth = len(Path(dirpath).relative_to(root).parts)
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d.lower() not in ("node_modules", "appdata", "$recycle.bin") and depth < 5]
            for fn in filenames:
                scanned += 1
                low = fn.lower()
                if all(w in low for w in words):
                    p = Path(dirpath) / fn
                    try:
                        st = p.stat()
                    except OSError:
                        continue
                    hits.append({"name": fn, "path": str(p), "size_kb": round(st.st_size / 1024),
                                 "modified": dt.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d")})
            if len(hits) >= 15 or time.monotonic() > deadline:
                break
        if len(hits) >= 15 or time.monotonic() > deadline:
            break
    hits.sort(key=lambda h: h["modified"], reverse=True)
    return {"query": query, "count": len(hits), "files": hits[:15]}


def open_file(path: str) -> dict:
    p = safe_path(path)
    _launch(str(p))
    return {"message": f"Opened {p.name}."}


def read_text_file(path: str, max_chars: int = 2500) -> dict:
    p = safe_path(path)
    if p.suffix.lower() not in TEXT_SUFFIXES:
        return {"error": "I can only read plain-text files (txt, md, csv, json, code...)."}
    text = p.read_text(encoding="utf-8", errors="replace")
    max_chars = max(300, min(int(max_chars or 2500), 3000))
    return {"file": str(p), "truncated": len(text) > max_chars, "text": text[:max_chars]}


def save_note(title: str, content: str) -> dict:
    name = re.sub(r"[^\w\- ]", "", str(title or "Note")).strip()[:60] or "Note"
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    path = NOTES_DIR / f"{name}.md"
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    with path.open("a", encoding="utf-8") as f:
        f.write(f"\n## {stamp}\n{str(content or '').strip()}\n")
    return {"message": f"Saved to {path.name} in Documents\\Jarvis Notes.", "path": str(path)}


def recycle_file(path: str) -> dict:
    p = safe_path(path)
    method = "DeleteDirectory" if p.is_dir() else "DeleteFile"
    ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
          f"[Microsoft.VisualBasic.FileIO.FileSystem]::{method}($env:JARVIS_TARGET,'OnlyErrorDialogs','SendToRecycleBin')")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True,
                       text=True, timeout=30, env={**os.environ, "JARVIS_TARGET": str(p)})
    if r.returncode:
        return {"error": _clip(r.stderr, 200)}
    return {"message": f"Moved {p.name} to the Recycle Bin (restore it from there if needed)."}


# =============================================================== PowerShell
DANGEROUS = re.compile(r"""(?ix)
    \bformat(-volume)?\b | \bdiskpart\b | \bclear-disk\b | \binitialize-disk\b | \bbcdedit\b | \bcipher\s+/w |
    \bvssadmin\b | \bwbadmin\b | \breg\s+delete\b | remove-itemproperty | \bset-mppreference\b |
    disable(realtime|behavior|ioav)monitoring | \bnetsh\s+advfirewall\s+set .* off | set-executionpolicy |
    \bremove-item\b.*-recurse | \brm\s+-r | \brd\s+/s | \brmdir\s+/s | \bdel\s+/[sqf] | \berase\b |
    invoke-expression | \biex\b | downloadstring | downloadfile | invoke-webrequest | \biwr\b | \bcurl\b | \bwget\b |
    start-bitstransfer | -encodedcommand | \b-enc\b | frombase64string | \bnet\s+user\b | add-localgroupmember |
    \btakeown\b | \bicacls\b | \bschtasks\b.*/create | new-service | \bsc\s+(create|config|delete)\b |
    \bstop-computer\b | \brestart-computer\b | \bshutdown\b | \bkill\b.*-1 | lsass | mimikatz | sekurlsa |
    \bsend-mailmessage\b | password | credential | convertto-securestring
""")


def run_powershell(command: str, purpose: str = "") -> dict:
    cmd = str(command or "").strip()
    if not cmd:
        return {"error": "Empty command."}
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], capture_output=True,
                       text=True, timeout=60, cwd=str(HOME))
    out = (r.stdout or "") + (("\n" + r.stderr) if r.stderr else "")
    return {"exit_code": r.returncode, "output": out.strip()[:1500] or "(no output)",
            "message": "Command completed." if r.returncode == 0 else f"Command ended with code {r.returncode}."}


# =============================================================== registry
def _fn(name, desc, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props or {}, "required": required or []}}}


S = lambda d: {"type": "string", "description": d}  # noqa: E731
I = lambda d: {"type": "integer", "description": d}  # noqa: E731


def _prep_path(args):
    p = safe_path(args.get("path", ""))
    return args, p


def _risk_open_file(args):
    try:
        p = safe_path(args.get("path", ""))
    except ValueError:
        return "block"
    return "confirm" if p.suffix.lower() in EXEC_SUFFIXES else "auto"


def _risk_shell(args):
    return "block" if DANGEROUS.search(str(args.get("command", ""))) else "confirm"


def _preview(name, args):
    a = args
    if name == "run_powershell":
        return "Purpose: " + _clip(a.get("purpose") or "not stated", 160), str(a.get("command", ""))[:600], \
            "Only confirm if you understand what this command does."
    if name == "power_action":
        return f"{str(a.get('action', '')).replace('_', ' ').title()} this PC", "Save your work first.", ""
    if name == "close_app":
        return f"Close {a.get('name')}", "Unsaved work in that app may be lost.", ""
    if name == "save_note":
        return f"Save note: {a.get('title', 'Note')}", _clip(a.get("content", ""), 400), ""
    if name == "recycle_file":
        p = safe_path(a.get("path", ""))
        return f"Move to Recycle Bin: {p.name}", str(p), "You can restore it from the Recycle Bin."
    if name == "open_file":
        p = safe_path(a.get("path", ""))
        return f"Open program/script: {p.name}", str(p), "This runs a program. Only confirm if you trust it."
    if name in ("open_url", "open_web_search"):
        return "Open in browser", str(a.get("url") or a.get("query") or ""), "Requested after reading outside content."
    if name == "open_app":
        return "Open", str(a.get("name", "")), "Requested after reading outside content."
    return name.replace("_", " ").title(), _clip(a, 300), ""


SPECS = [
    # name, group, risk, untrusted, schema, run
    ("open_app", "apps", "auto", False, _fn("open_app", "Open an application, folder (Downloads, Documents...) or a known website by name, e.g. 'chrome', 'excel', 'youtube'.", {"name": S("App, folder or site name")}, ["name"]), open_app),
    ("open_url", "web", "auto", False, _fn("open_url", "Open a web address in Chrome.", {"url": S("Full URL or domain")}, ["url"]), open_url),
    ("whatsapp_message", "whatsapp", "confirm", False, _fn("whatsapp_message", "Draft a WhatsApp message: opens WhatsApp with the text typed in for a phone number or a client name from the tracker (or any contact Sir picks). It does NOT send; Sir presses Send.", {"to": S("Phone number, or client/contact name; empty to let Sir pick"), "message": S("The full message text")}, ["message"]), whatsapp_message),
    ("open_web_search", "web", "auto", False, _fn("open_web_search", "Show Google search results in Chrome for Sir to look at.", {"query": S("Search words")}, ["query"]), open_web_search),
    ("search_web", "web", "auto", True, _fn("search_web", "Search the web and read the top results (titles, links, snippets) to answer a question.", {"query": S("Search words")}, ["query"]), search_web),
    ("read_webpage", "web", "auto", True, _fn("read_webpage", "Read the text of a web page.", {"url": S("Page URL")}, ["url"]), read_webpage),
    ("system_status", "system", "auto", False, _fn("system_status", "System diagnostics: CPU, RAM, disk, battery, uptime, heaviest apps."), system_status),
    ("set_volume", "media", "auto", False, _fn("set_volume", "Change system volume.", {"action": S("up, down, mute, unmute or set"), "level": I("0-100, only with action=set")}, ["action"]), set_volume),
    ("media_control", "media", "auto", False, _fn("media_control", "Control music/video playback.", {"action": S("play_pause, next, previous or stop")}, ["action"]), media_control),
    ("lock_screen", "power", "auto", False, _fn("lock_screen", "Lock the PC screen."), lock_screen),
    ("power_action", "power", "confirm", False, _fn("power_action", "Restart, shut down, sleep or sign out of the PC.", {"action": S("restart, shutdown, sleep or sign_out")}, ["action"]), power_action),
    ("close_app", "apps", "confirm", False, _fn("close_app", "Close a running application by its program name, e.g. 'chrome' or 'notepad'.", {"name": S("Program name")}, ["name"]), close_app),
    ("find_files", "files", "auto", False, _fn("find_files", "Find files by name in Desktop, Documents, Downloads, Pictures, Videos and Music.", {"query": S("Words in the file name"), "folder": S("Optional folder to search")}, ["query"]), find_files),
    ("open_file", "files", _risk_open_file, False, _fn("open_file", "Open a file with its default app (path from find_files).", {"path": S("Full file path")}, ["path"]), open_file),
    ("read_text_file", "files", "auto", True, _fn("read_text_file", "Read a plain-text file (txt, md, csv, json, code).", {"path": S("Full file path")}, ["path"]), read_text_file),
    ("save_note", "files", "confirm", False, _fn("save_note", "Save a note for Sir in Documents\\Jarvis Notes.", {"title": S("Note title"), "content": S("Note text")}, ["title", "content"]), save_note),
    ("recycle_file", "files", "confirm", False, _fn("recycle_file", "Move a file to the Recycle Bin (never permanent).", {"path": S("Full file path")}, ["path"]), recycle_file),
    ("run_powershell", "shell", _risk_shell, False, _fn("run_powershell", "Run a PowerShell command for system diagnostics or deployment protocols. Sir must confirm it.", {"command": S("The exact PowerShell command"), "purpose": S("Plain-English reason")}, ["command", "purpose"]), run_powershell),
]

ROUTES = {
    "apps": r"\b(open|launch|start|close|quit|exit|app|application|program)\b|kholo|khol|band karo",
    "web": r"\b(search|google|look ?up|find out|website|web|internet|online|news|weather|price|rate|who is|what is|latest|today'?s|url|link|page|browse|chrome|youtube)\b|https?://|\.(com|in|org|net|io)\b",
    "system": r"\b(battery|cpu|ram|memory|disk|storage|space|performance|status|diagnostic|uptime|slow|process|system)\b",
    "whatsapp": r"\b(whats ?app|wa message|message on whatsapp)\b|व्हाट्सएप",
    "media": r"\b(volume|mute|unmute|louder|quieter|sound|music|song|play|pause|resume|next|previous|track)\b|awaaz",
    "power": r"\b(lock|sleep|restart|reboot|shut ?down|power off|sign out|log ?off)\b",
    "files": r"\b(file|files|folder|document|pdf|download|downloads|desktop|note|notes|save|write|read|recycle|delete|remove)\b",
    "shell": r"\b(powershell|command|terminal|script|run|ipconfig|ping|wifi|wi-fi|network|internet speed|ip address|installed|diagnos\w*|deploy\w*)\b",
}
CORE = ["open_app", "system_status"]


def route(text: str) -> set[str]:
    return {g for g, rx in ROUTES.items() if re.search(rx, text, re.I)}


# =============================================================== fast path
def fast_path(text: str):
    """Common commands handled instantly without the language model.
    Returns (tool_name, args, spoken_reply) or None."""
    t = re.sub(r"(?i)^\s*(hey\s+|ok\s+)?jarvis[\s,]+", "", text.strip()).strip()
    t = re.sub(r"(?i)\s*(please|sir|for me|now)[.!?]*$", "", t).strip(" .!?")
    low = t.lower()
    if re.search(r"\b(and|then|aur|phir)\b", low):  # multi-step requests go to the model
        return None
    if re.search(r"\b(email|mail|inbox|calendar|schedule|meeting|task|drive|doc|sheet|file|folder)s?\b", low) and not re.match(r"(?i)^(open|launch)\s+(gmail|google calendar|google drive|drive|my files|files|downloads|documents|desktop)$", t):
        return None
    m = re.match(r"(?i)^(?:open|launch|start)\s+(.{2,40})$", t) or re.match(r"(?i)^(.{2,40}?)\s+(?:kholo|khol do|open karo|chalu karo)$", t)
    if m and len(m.group(1).split()) <= 4:
        target = m.group(1).strip()
        return "open_app", {"name": target}, f"Opening {target}, Sir."
    m = re.match(r"(?i)^(?:google|search(?: the web)?(?: for)?)[\s:]+(.{2,120})$", t)
    # Questions go to the model so it can read results and answer; plain searches just open Chrome.
    if m and not re.search(r"\?|^(what|who|when|where|why|how|which|is|are|kya|kaun|kab|kitna)\b", m.group(1).strip(), re.I):
        return "open_web_search", {"query": m.group(1)}, "Search results are on screen, Sir."
    if re.match(r"(?i)^(volume up|turn (it|the volume) up|louder|increase (the )?volume|awaaz badhao)$", t):
        return "set_volume", {"action": "up"}, "Volume raised, Sir."
    if re.match(r"(?i)^(volume down|turn (it|the volume) down|quieter|decrease (the )?volume|lower (the )?volume|awaaz kam karo)$", t):
        return "set_volume", {"action": "down"}, "Volume lowered, Sir."
    if re.match(r"(?i)^(mute|unmute|mute (the )?(sound|volume|audio))$", t):
        return "set_volume", {"action": "mute"}, "Done, Sir."
    m = re.match(r"(?i)^set (?:the )?volume to (\d{1,3})(?:\s*%| percent)?$", t)
    if m:
        return "set_volume", {"action": "set", "level": int(m.group(1))}, f"Volume set to {m.group(1)} percent, Sir."
    if re.match(r"(?i)^(play|pause|resume|play music|pause music|play/pause)$", t):
        return "media_control", {"action": "play_pause"}, "Certainly, Sir."
    if re.match(r"(?i)^(next|skip|next (song|track)|skip (this )?(song|track))$", t):
        return "media_control", {"action": "next"}, "Next track, Sir."
    if re.match(r"(?i)^(previous|previous (song|track)|go back a track)$", t):
        return "media_control", {"action": "previous"}, "Previous track, Sir."
    if re.match(r"(?i)^lock (the |my )?(pc|computer|screen|system|laptop)$", t):
        return "lock_screen", {}, "Locking the workstation, Sir."
    return None

READ_ONLY = {"search_web", "read_webpage", "system_status", "find_files", "read_text_file"}

# Local workflows are called by the HUD, never exposed as model tools.
WORK_DB = HOME / "AppData/Local/JarvisVoiceConsole/workflows.sqlite3"
CLOSE_TARGETS = ("notepad", "paint", "word", "excel", "powerpoint", "outlook")
ORGANIZE_TYPES = {
    "Documents": ".pdf .docx .doc .odt .rtf .txt .ppt .pptx",
    "Spreadsheets": ".xlsx .xls .ods .csv",
    "Images": ".jpg .jpeg .png .gif .webp .heic .bmp .tiff",
    "Videos": ".mp4 .mov .mkv .avi .webm",
    "Audio": ".mp3 .wav .flac .m4a .ogg",
    "Archives": ".zip .rar .7z .tar .gz",
    "Installers": ".exe .msi .msix",
}
FILE_GROUP = {ext: group for group, extensions in ORGANIZE_TYPES.items() for ext in extensions.split()}


SEARCH_PAGES = {
    "Search Google":"https://www.google.com/search?q=",
    "Search YouTube":"https://www.youtube.com/results?search_query=",
    "Search GitHub":"https://github.com/search?q=",
}


def browser_destination(kind,target):
    if kind=="Open site":
        return SITES[target]
    if kind=="Open HTTPS page":
        if len(target)>300 or not re.fullmatch(
                r"https://(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}(?:/[a-zA-Z0-9._~/-]*)?",target):
            raise ValueError("Use https:// with a domain and optional plain path. Omit logins, query strings and fragments.")
        return target
    if kind in SEARCH_PAGES:
        if not 1<=len(target)<=150 or not target.strip() or not target.isprintable():
            raise ValueError("Enter a search of 1 to 150 visible characters.")
        return SEARCH_PAGES[kind]+urllib.parse.quote_plus(target)
    return None


def workflow_preview(steps):
    lines=[]
    for i,(kind,target) in enumerate(validated_steps(steps),1):
        address=browser_destination(kind,target)
        lines.append(f"{i}. {kind} / {target}")
        if address and address!=target:
            lines.append("   "+address)
    return "\n".join(lines)


def workflow_choices():
    apps = sorted(set(APPS) - {"cmd", "powershell", "command prompt", "terminal"})
    return {"Open app": apps, "Open site": sorted(SITES), "Open folder": sorted(FOLDERS),
            "Open HTTPS page":[], **{name:[] for name in SEARCH_PAGES},
            "Close app": list(CLOSE_TARGETS), "Set volume": [f"{n}%" for n in range(0,101,5)]}


def validated_steps(steps):
    choices = workflow_choices()
    if not isinstance(steps, list) or not 1 <= len(steps) <= 8:
        raise ValueError("Choose one to eight steps.")
    for step in steps:
        if not isinstance(step,list) or len(step)!=2 or not all(isinstance(v,str) for v in step):
            raise ValueError("Choose a supported step and target.")
        kind,target=step
        if kind in SEARCH_PAGES or kind=="Open HTTPS page":
            browser_destination(kind,target)
        elif target not in choices.get(kind,[]):
            raise ValueError("Choose a supported step and target.")
    return steps


def workflows(data):
    import json
    import sqlite3
    from contextlib import closing
    WORK_DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(WORK_DB,timeout=3)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='flows'").fetchone():
            db.execute("CREATE TABLE flows (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, "
                       "phrase TEXT UNIQUE, steps TEXT, revision INTEGER DEFAULT 1)")
            for title, steps in [
                ("Studio work", [["Open site","gmail"],["Open site","google drive"],["Open site","canva"]]),
                ("Coding mode", [["Open app","vs code"],["Open site","github"]])
            ]:
                db.execute("INSERT INTO flows(name,phrase,steps) VALUES(?,?,?)",
                           (title,title.casefold(),json.dumps(steps)))
        action = data.get("action","list")
        if action=="save":
            title = " ".join(data["name"].split())
            if not re.fullmatch(r"[\w\u0900-\u097f][\w\u0900-\u097f -]{0,49}",title):
                raise ValueError("Use a short name with letters, spaces, numbers or hyphens.")
            fields = (title,title.casefold(),json.dumps(validated_steps(data["steps"])))
            if data.get("id") is None:
                db.execute("INSERT INTO flows(name,phrase,steps) VALUES(?,?,?)",fields)
            else:
                changed = db.execute("UPDATE flows SET name=?,phrase=?,steps=?,revision=revision+1 "
                                     "WHERE id=? AND revision=?",(*fields,data["id"],data["revision"]))
                if not changed.rowcount:
                    raise ValueError("This workflow changed. Reopen Workflows.")
        elif action=="remove":
            changed = db.execute("DELETE FROM flows WHERE id=? AND revision=?", (data["id"],data["revision"]))
            if not changed.rowcount:
                raise ValueError("This workflow changed. Reopen Workflows.")
        elif action!="list":
            raise ValueError("Unknown workflow request.")
        return [dict(id=i,name=name,steps=json.loads(steps),revision=rev)
                for i,name,steps,rev in db.execute("SELECT id,name,steps,revision FROM flows ORDER BY name")]


def run_workflow(flow):
    steps = validated_steps(flow["steps"])
    if flow not in workflows({}):
        return {"error":"This workflow changed. Review it again."}
    return run_reviewed_steps(steps)


def run_reviewed_steps(steps):
    steps = validated_steps(steps)
    lines = []
    for i,(action,target) in enumerate(steps,1):
        label=f"{i}. {action} / {target}"
        try:
            address=browser_destination(action,target)
            if address:
                result=open_url(address)
            elif action=="Close app":
                result=close_app(target)
            elif action=="Set volume":
                result=set_volume("set",int(target[:-1]))
            else:
                result=open_app(target)
        except Exception:
            result={"error":"Windows could not complete the step."}
        if "error" in result:
            lines.append(f"{label} - Failed: {result['error']}")
            lines.extend(f"{j}. {k} / {v} - Skipped" for j,(k,v) in enumerate(steps[i:],i+1))
            return {"error":f"Stopped at step {i} of {len(steps)}. Check the result before retrying.",
                    "output":"\n".join(lines)}
        lines.append(label+" - "+("Sent to browser" if address else result.get("message","Requested")))
    return {"message":f"Ran {len(steps)} workflow steps.","output":"\n".join(lines)}


def plain_download_dir(folder):
    import stat
    info = folder.lstat()
    if (not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes",0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or folder.resolve() != folder):
        raise ValueError("Choose an ordinary local Downloads folder.")


def download_item(path):
    import stat
    group = FILE_GROUP.get(path.suffix.casefold())
    if not group or path.name.startswith((".", "~")) or any(k in path.name.lower() for k in BLOCKED_PARTS):
        return None
    info = path.lstat()
    flags = getattr(info, "st_file_attributes", 0)
    excluded = (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_OFFLINE |
                stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM)
    if flags & excluded or not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
        return None
    if time.time()-info.st_mtime < 300:
        return None
    folder = path.parent / group
    if os.path.lexists(folder):
        plain_download_dir(folder)
    if os.path.lexists(folder/path.name):
        return None
    return {"name":path.name, "group":group, "size":info.st_size,
            "stamp":f"{info.st_dev}-{info.st_ino}-{info.st_size}-{info.st_mtime_ns}"}


def download_choices():
    import heapq
    root = HOME / "Downloads"
    plain_download_dir(root)
    def candidates():
        for path in root.iterdir():
            try:
                item = download_item(path)
                if item:
                    yield item
            except (ValueError,OSError):
                continue
    return heapq.nlargest(100,candidates(),key=lambda item:item["size"])


def review_downloads(items):
    if not isinstance(items,list) or not 1<=len(items)<=25:
        raise ValueError("Select 1 to 25 files.")
    available = {row["name"]:row for row in download_choices()}
    if len({row["name"] for row in items})!=len(items) or any(available.get(row["name"])!=row for row in items):
        raise ValueError("Files changed or are unavailable. Refresh Downloads and review again.")
    return items


def organize_downloads(items):
    # Windows rename fails if the destination already exists.
    if os.name!="nt":
        return {"error":"This move requires Windows."}
    root = HOME / "Downloads"
    moved, skipped = [], []
    for item in items:
        try:
            plain_download_dir(root)
            name = item["name"]
            source = root/name
            if source.parent!=root or source.name!=name or download_item(source)!=item:
                raise ValueError("Changed file")
            folder = root/item["group"]
            folder.mkdir(exist_ok=True)
            plain_download_dir(folder)
            if download_item(source)!=item:
                raise ValueError("Changed file")
            source.rename(folder/name)
            moved.append(f"Moved {name} to {item['group']}")
        except (OSError,ValueError):
            skipped.append(f"Skipped {item['name']} (changed, busy or inaccessible)")
    return {"message":f"Moved {len(moved)} files. Skipped {len(skipped)}.",
            "output":"\n".join(moved+skipped)}
