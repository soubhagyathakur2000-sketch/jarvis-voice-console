"""Optional Google integration. See README.md for account setup and permissions."""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/tasks",
]
PACKAGES = ["google-api-python-client", "google-auth-httplib2", "google-auth-oauthlib"]
DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "JarvisVoiceConsole" / "google"
TOKEN = DATA / "token.json"
HERE = Path(__file__).resolve().parent


def credentials_file() -> Path | None:
    for path in (DATA / "credentials.json", HERE / "credentials.json"):
        if path.exists():
            return path
    for path in sorted(HERE.glob("client_secret*.json")) + sorted(DATA.glob("client_secret*.json")):
        return path
    return None


def libraries_ready() -> bool:
    try:
        import googleapiclient.discovery  # noqa: F401
        import google_auth_oauthlib.flow  # noqa: F401
        import google.auth.transport.requests  # noqa: F401
        return True
    except ImportError:
        return False


def install_libraries() -> None:
    print("Install the optional Google dependencies listed in README.md first.")
    raise SystemExit(1)


def linked() -> bool:
    return TOKEN.exists() and libraries_ready()


# ---------------------------------------------------------------- credentials
_creds = None


def load_credentials():
    """Return valid credentials from token.json, refreshing them if needed."""
    global _creds
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if _creds is None:
        if not TOKEN.exists():
            raise RuntimeError("Google is not linked. Run JarvisGoogleAuth.py first.")
        creds = Credentials.from_authorized_user_file(str(TOKEN))
        if not creds.has_scopes(SCOPES):
            raise RuntimeError("New Google permissions were added. Run JarvisGoogleAuth.py again.")
        _creds = creds
    if not _creds.valid:
        if _creds.expired and _creds.refresh_token:
            _creds.refresh(Request())
            TOKEN.write_text(_creds.to_json(), encoding="utf-8")
        else:
            raise RuntimeError("Google sign-in expired. Run JarvisGoogleAuth.py again.")
    return _creds


def _service(name: str, version: str):
    from googleapiclient.discovery import build

    return build(name, version, credentials=load_credentials(), cache_discovery=False)


# ---------------------------------------------------------------------- tools
def _clip(text: str, limit: int) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def get_unread_emails(max_results: int = 5, studio_only: bool = False) -> dict:
    """Newest unread inbox messages: sender, subject, date and a short snippet."""
    max_results = max(1, min(int(max_results or 5), 10))
    gmail = _service("gmail", "v1")
    query = 'is:unread in:inbox'
    if studio_only:
        query += ' {Studio "Studio"}'
    listing = gmail.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()
    total = listing.get("resultSizeEstimate", 0)
    emails = []
    for item in listing.get("messages", []):
        msg = gmail.users().messages().get(
            userId="me", id=item["id"], format="metadata",
            metadataHeaders=["From", "Subject", "Date"],
        ).execute()
        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        emails.append({
            "from": _clip(headers.get("from", ""), 80),
            "subject": _clip(headers.get("subject", "(no subject)"), 120),
            "date": _clip(headers.get("date", ""), 40),
            "snippet": _clip(msg.get("snippet", ""), 160),
        })
    return {"unread_estimate": total, "shown": len(emails), "emails": emails}


def client_last_contact(addresses) -> dict:
    """Read-only: for each client email address, the newest message between you and them."""
    import email.utils
    gmail = _service("gmail", "v1")
    me = (gmail.users().getProfile(userId="me").execute().get("emailAddress") or "").lower()
    found = {}
    for address in [a for a in (addresses or []) if isinstance(a, str)][:25]:
        address = address.strip().lower()
        if not re.fullmatch(r"[^@\s\"']+@[^@\s\"']+\.[a-z]{2,}", address):
            continue
        listing = gmail.users().messages().list(userId="me", q=f"from:{address} OR to:{address} newer_than:120d",
                                                maxResults=1).execute()
        items = listing.get("messages", [])
        if not items:
            found[address] = {"none": True}
            continue
        msg = gmail.users().messages().get(userId="me", id=items[0]["id"], format="metadata",
                                           metadataHeaders=["From", "Subject"]).execute()
        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        sender = email.utils.parseaddr(headers.get("from", ""))[1].lower()
        found[address] = {"when": int(msg.get("internalDate", "0")) // 1000,
                          "from_them": sender != me and sender == address,
                          "subject": _clip(headers.get("subject", ""), 90)}
    return {"contacts": found}


FREE_MAIL = {"gmail.com", "yahoo.com", "yahoo.co.in", "outlook.com", "hotmail.com", "live.com", "icloud.com",
             "rediffmail.com", "proton.me", "protonmail.com", "aol.com", "ymail.com"}


def lead_from_email(query: str = "") -> dict:
    """Read-only: newest inbox email (optionally matching a name or word) turned into lead fields."""
    import email.utils
    gmail = _service("gmail", "v1")
    q = "in:inbox -from:me " + " ".join(re.findall(r"[\w@.+-]+", str(query or ""))[:6])
    items = gmail.users().messages().list(userId="me", q=q.strip(), maxResults=1).execute().get("messages", [])
    if not items:
        return {"error": "No matching email found in your inbox."}
    msg = gmail.users().messages().get(userId="me", id=items[0]["id"], format="metadata",
                                       metadataHeaders=["From", "Subject"]).execute()
    headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
    name, address = email.utils.parseaddr(headers.get("from", ""))
    domain = address.split("@")[-1].lower() if "@" in address else ""
    if domain and domain not in FREE_MAIL:
        parts = domain.split(".")
        label = parts[-3] if re.search(r"\.(?:co|com|org|net|ac|gov)\.[a-z]{2}$", domain) and len(parts) >= 3 else parts[-2] if len(parts) >= 2 else parts[0]
        company = label.replace("-", " ").title()
    else:
        company = name or address.split("@")[0]
    subject = re.sub(r"(?i)^(?:(?:re|fwd?|fw)\s*:\s*)+", "", headers.get("subject", "")).strip()
    return {"company": _clip(company, 80), "contact": _clip((name + " " + address).strip(), 100),
            "project": _clip(subject, 60), "subject": _clip(subject, 120), "snippet": _clip(msg.get("snippet", ""), 160)}


def business_mail(days: int = 1) -> dict:
    """Read-only: recent inbox emails that look like business (enquiries, quotes, invoices, payments)."""
    gmail = _service("gmail", "v1")
    days = max(1, min(int(days or 1), 7))
    q = (f"in:inbox newer_than:{days}d -from:me -category:promotions -category:social "
         '{enquiry inquiry quote quotation proposal invoice payment pricing rates order booking "price list"}')
    listing = gmail.users().messages().list(userId="me", q=q, maxResults=10).execute()
    rows = []
    for item in listing.get("messages", []):
        msg = gmail.users().messages().get(userId="me", id=item["id"], format="metadata",
                                           metadataHeaders=["From", "Subject"]).execute()
        h = {x["name"].lower(): x["value"] for x in msg.get("payload", {}).get("headers", [])}
        rows.append({"from": _clip(h.get("from", ""), 60), "subject": _clip(h.get("subject", ""), 90),
                     "unread": "UNREAD" in msg.get("labelIds", [])})
    return {"emails": rows, "estimate": listing.get("resultSizeEstimate", len(rows))}


def get_todays_schedule() -> dict:
    """Today's events on the primary Google Calendar, in local time."""
    now = dt.datetime.now().astimezone()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + dt.timedelta(days=1)
    calendar = _service("calendar", "v3")
    result = calendar.events().list(
        calendarId="primary", timeMin=start.isoformat(), timeMax=end.isoformat(),
        singleEvents=True, orderBy="startTime", maxResults=20,
    ).execute()
    events = []
    for ev in result.get("items", []):
        s, e = ev.get("start", {}), ev.get("end", {})
        if "dateTime" in s:
            begin = dt.datetime.fromisoformat(s["dateTime"]).astimezone().strftime("%H:%M")
            finish = dt.datetime.fromisoformat(e.get("dateTime", s["dateTime"])).astimezone().strftime("%H:%M")
            when = f"{begin}-{finish}"
        else:
            when = "all day"
        events.append({
            "time": when,
            "title": _clip(ev.get("summary", "(untitled)"), 100),
            "location": _clip(ev.get("location", ""), 80),
        })
    return {"date": start.strftime("%A %d %B %Y"), "now": now.strftime("%H:%M"),
            "count": len(events), "events": events}


def _q(text: str) -> str:
    return str(text).replace("\\", "\\\\").replace("'", "\\'")


_KIND = {
    "application/vnd.google-apps.document": ("Google Doc", "text/plain"),
    "application/vnd.google-apps.spreadsheet": ("Google Sheet", "text/csv"),
    "application/vnd.google-apps.presentation": ("Google Slides", "text/plain"),
    "application/vnd.google-apps.folder": ("Folder", None),
}


def _file_row(f: dict) -> dict:
    return {"id": f["id"], "name": _clip(f.get("name", ""), 100),
            "type": _KIND.get(f.get("mimeType", ""), (f.get("mimeType", "file").split("/")[-1], None))[0],
            "modified": f.get("modifiedTime", "")[:10]}


def search_drive_files(query: str = "", max_results: int = 8) -> dict:
    """Find Drive files (Docs, Sheets, Slides, PDFs...) by name or content. Empty query = recent files."""
    max_results = max(1, min(int(max_results or 8), 15))
    drive = _service("drive", "v3")
    fields = "files(id,name,mimeType,modifiedTime)"
    query = str(query or "").strip()
    if query:
        # Drive cannot sort full-text searches, so results come in relevance order.
        q = f"(name contains '{_q(query)}' or fullText contains '{_q(query)}') and trashed=false"
        res = drive.files().list(q=q, pageSize=max_results, fields=fields).execute()
    else:
        res = drive.files().list(q="trashed=false", orderBy="modifiedTime desc",
                                 pageSize=max_results, fields=fields).execute()
    files = [_file_row(f) for f in res.get("files", [])]
    return {"query": query or "(recent)", "count": len(files), "files": files}


def read_drive_file(name: str, max_chars: int = 2000) -> dict:
    """Read the text of a Google Doc, Sheet (first tab, as CSV), Slides deck or plain-text file."""
    max_chars = max(300, min(int(max_chars or 2000), 2500))
    drive = _service("drive", "v3")
    name = str(name or "").strip()
    if not name:
        return {"error": "Tell me which file to read."}
    found = None
    try:  # an exact file ID
        found = drive.files().get(fileId=name, fields="id,name,mimeType,modifiedTime").execute()
    except Exception:
        res = drive.files().list(q=f"name contains '{_q(name)}' and trashed=false",
                                 orderBy="modifiedTime desc", pageSize=1,
                                 fields="files(id,name,mimeType,modifiedTime)").execute()
        found = (res.get("files") or [None])[0]
    if not found:
        return {"error": f"No Drive file matching {name!r}."}
    mime = found.get("mimeType", "")
    export = _KIND.get(mime, (None, None))[1]
    if export:
        data = drive.files().export(fileId=found["id"], mimeType=export).execute()
    elif mime.startswith("text/") or mime in ("application/json", "text/csv"):
        data = drive.files().get_media(fileId=found["id"]).execute()
    else:
        return {"file": _file_row(found), "error": "This file type cannot be read as text (only Docs, Sheets, Slides and text files)."}
    text = data.decode("utf-8", "replace") if isinstance(data, bytes) else str(data)
    text = text.replace("\r", "").strip()
    return {"file": _file_row(found), "truncated": len(text) > max_chars, "text": text[:max_chars]}


def get_tasks(max_results: int = 20) -> dict:
    """Open (not completed) Google Tasks across the user's task lists, with due dates."""
    max_results = max(1, min(int(max_results or 20), 40))
    tasks_api = _service("tasks", "v1")
    lists = tasks_api.tasklists().list(maxResults=10).execute().get("items", [])
    out = []
    for tl in lists:
        items = tasks_api.tasks().list(tasklist=tl["id"], showCompleted=False, showHidden=False,
                                       maxResults=max_results).execute().get("items", [])
        for t in items:
            if not t.get("title"):
                continue
            out.append({"list": _clip(tl.get("title", ""), 40), "title": _clip(t["title"], 120),
                        "due": (t.get("due") or "")[:10], "notes": _clip(t.get("notes", ""), 100)})
            if len(out) >= max_results:
                break
        if len(out) >= max_results:
            break
    return {"count": len(out), "tasks": out}


# ---------------------------------------------------------------- write tools
# These run ONLY after Sir clicks Confirm on the HUD confirmation card.
EMAIL_RE = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+\.[a-zA-Z]{2,}$")


def _when(value: str) -> dt.datetime:
    """Parse an ISO-like local time ('2026-12-08T16:00' or '2026-12-08 16:00')."""
    text = str(value or "").strip().replace(" ", "T", 1)
    if not text:
        raise ValueError("A date and time is needed.")
    stamp = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return stamp.astimezone() if stamp.tzinfo else stamp.replace(tzinfo=dt.datetime.now().astimezone().tzinfo)


def _fmt(stamp: dt.datetime) -> str:
    return stamp.strftime("%a %d %b %Y, %H:%M")


def _emails(value) -> list[str]:
    items = value if isinstance(value, list) else re.split(r"[,;\s]+", str(value or ""))
    out = [str(x).strip() for x in items if str(x).strip()]
    bad = [x for x in out if not EMAIL_RE.match(x)]
    if bad:
        raise ValueError("Not valid email address(es): " + ", ".join(bad))
    return out


def _find_event(query: str, date: str = "") -> dict:
    cal = _service("calendar", "v3")
    now = dt.datetime.now().astimezone()
    if date:
        start = _when(date + ("T00:00" if "T" not in str(date) and ":" not in str(date) else ""))
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + dt.timedelta(days=1)
    else:
        start, end = now - dt.timedelta(hours=12), now + dt.timedelta(days=30)
    items = cal.events().list(calendarId="primary", timeMin=start.isoformat(), timeMax=end.isoformat(),
                              singleEvents=True, orderBy="startTime", maxResults=100).execute().get("items", [])
    q = str(query or "").lower().strip()
    for ev in items:
        if q and q in ev.get("summary", "").lower():
            return ev
    raise ValueError(f"No upcoming event matching {query!r}.")


def _event_times(ev: dict) -> str:
    s = ev.get("start", {})
    if "dateTime" in s:
        return _fmt(dt.datetime.fromisoformat(s["dateTime"]).astimezone())
    return s.get("date", "") + " (all day)"


def create_calendar_event(title: str, start: str, end: str = "", duration_minutes: int = 30,
                          attendees=None, description: str = "", location: str = "",
                          send_invites: bool = False) -> dict:
    begin = _when(start)
    finish = _when(end) if end else begin + dt.timedelta(minutes=max(5, min(int(duration_minutes or 30), 600)))
    if finish <= begin:
        raise ValueError("The meeting must end after it starts.")
    body = {"summary": str(title or "Meeting")[:200], "start": {"dateTime": begin.isoformat()},
            "end": {"dateTime": finish.isoformat()}}
    if description:
        body["description"] = str(description)[:2000]
    if location:
        body["location"] = str(location)[:200]
    people = _emails(attendees or [])
    if people:
        body["attendees"] = [{"email": e} for e in people]
    ev = _service("calendar", "v3").events().insert(
        calendarId="primary", body=body, sendUpdates="all" if (send_invites and people) else "none").execute()
    return {"message": f"Booked '{body['summary']}' for {_fmt(begin)}.", "link": ev.get("htmlLink", "")}


def phone_alert(title: str, due: int) -> dict:
    """A 5-minute 'JARVIS reminder' event with a pop-up at the exact time, so the phone's Google Calendar app notifies Sir."""
    begin = dt.datetime.fromtimestamp(int(due)).astimezone()
    body = {"summary": "\u23f0 " + str(title or "Reminder")[:180], "description": "Reminder from JARVIS.",
            "start": {"dateTime": begin.isoformat()}, "end": {"dateTime": (begin + dt.timedelta(minutes=5)).isoformat()},
            "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": 0}]},
            "transparency": "transparent"}
    _service("calendar", "v3").events().insert(calendarId="primary", body=body, sendUpdates="none").execute()
    return {"message": "Phone alert added to Google Calendar."}


def update_calendar_event(event: str, new_start: str = "", new_end: str = "", new_title: str = "",
                          event_id: str = "", notify: bool = False) -> dict:
    cal = _service("calendar", "v3")
    ev = cal.events().get(calendarId="primary", eventId=event_id).execute() if event_id else _find_event(event)
    patch = {}
    if new_title:
        patch["summary"] = str(new_title)[:200]
    if new_start:
        begin = _when(new_start)
        old_s, old_e = ev.get("start", {}).get("dateTime"), ev.get("end", {}).get("dateTime")
        length = (dt.datetime.fromisoformat(old_e) - dt.datetime.fromisoformat(old_s)) if old_s and old_e else dt.timedelta(minutes=30)
        finish = _when(new_end) if new_end else begin + length
        patch["start"], patch["end"] = {"dateTime": begin.isoformat()}, {"dateTime": finish.isoformat()}
    elif new_end:
        patch["end"] = {"dateTime": _when(new_end).isoformat()}
    if not patch:
        raise ValueError("Nothing to change.")
    cal.events().patch(calendarId="primary", eventId=ev["id"], body=patch,
                       sendUpdates="all" if notify else "none").execute()
    return {"message": f"Updated '{patch.get('summary', ev.get('summary', 'event'))}'."}


def cancel_calendar_event(event: str, event_id: str = "", notify: bool = False) -> dict:
    cal = _service("calendar", "v3")
    ev = cal.events().get(calendarId="primary", eventId=event_id).execute() if event_id else _find_event(event)
    cal.events().delete(calendarId="primary", eventId=ev["id"], sendUpdates="all" if notify else "none").execute()
    return {"message": f"Cancelled '{ev.get('summary', 'event')}'."}


def _default_list(api) -> str:
    lists = api.tasklists().list(maxResults=10).execute().get("items", [])
    if not lists:
        raise ValueError("No Google Tasks list found.")
    return lists[0]["id"]


def add_task(title: str, due: str = "", notes: str = "") -> dict:
    api = _service("tasks", "v1")
    body = {"title": str(title or "Task")[:300]}
    if notes:
        body["notes"] = str(notes)[:1000]
    if due:
        d = _when(due if "T" in str(due) or ":" in str(due) else str(due) + "T09:00")
        body["due"] = d.strftime("%Y-%m-%dT00:00:00.000Z")
    api.tasks().insert(tasklist=_default_list(api), body=body).execute()
    return {"message": f"Added task '{body['title']}'" + (f" due {body['due'][:10]}." if due else ".")}


def complete_task(title: str, task_id: str = "", list_id: str = "") -> dict:
    api = _service("tasks", "v1")
    if not (task_id and list_id):
        list_id, task_id, title = _find_task(title)
    api.tasks().patch(tasklist=list_id, task=task_id, body={"status": "completed"}).execute()
    return {"message": f"Marked '{title}' as done."}


def _find_task(query: str):
    api = _service("tasks", "v1")
    q = str(query or "").lower().strip()
    for tl in api.tasklists().list(maxResults=10).execute().get("items", []):
        for t in api.tasks().list(tasklist=tl["id"], showCompleted=False, maxResults=100).execute().get("items", []):
            if q and q in t.get("title", "").lower():
                return tl["id"], t["id"], t["title"]
    raise ValueError(f"No open task matching {query!r}.")


def create_gmail_draft(to, subject: str, body: str) -> dict:
    import base64
    from email.message import EmailMessage
    people = _emails(to)
    if not people:
        raise ValueError("Who is the email for?")
    msg = EmailMessage()
    msg["To"] = ", ".join(people)
    msg["Subject"] = str(subject or "")[:250]
    text = str(body or "")
    if "\\n" in text:  # the model sometimes sends a literal backslash-n instead of a line break
        text = text.replace("\\r\\n", "\n").replace("\\n", "\n")
    msg.set_content(text)
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    _service("gmail", "v1").users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()
    return {"message": f"Draft to {', '.join(people)} saved in Gmail Drafts. Review and send it yourself."}


def prepare(name: str, args: dict):
    """Resolve and describe a write action for the confirmation card.
    Returns (title, details, warning, resolved_args)."""
    a = dict(args or {})
    if name == "create_calendar_event":
        begin = _when(a.get("start"))
        finish = _when(a["end"]) if a.get("end") else begin + dt.timedelta(minutes=max(5, min(int(a.get("duration_minutes") or 30), 600)))
        people = _emails(a.get("attendees") or [])
        invites = bool(a.get("send_invites")) and bool(people)
        detail = f"{_fmt(begin)} – {finish.strftime('%H:%M')}"
        if people:
            detail += "\nGuests: " + ", ".join(people)
        if a.get("location"):
            detail += "\nWhere: " + str(a["location"])
        warn = "Google will email an invitation to the guests." if invites else ("Guests will NOT be emailed." if people else "")
        return f"Book meeting: {a.get('title', 'Meeting')}", detail, warn, a
    if name == "update_calendar_event":
        ev = _find_event(a.get("event", ""))
        a["event_id"] = ev["id"]
        changes = []
        if a.get("new_start"):
            changes.append(f"Time: {_event_times(ev)} → {_fmt(_when(a['new_start']))}")
        if a.get("new_title"):
            changes.append(f"Title: {ev.get('summary', '')} → {a['new_title']}")
        if a.get("new_end") and not a.get("new_start"):
            changes.append(f"New end: {_fmt(_when(a['new_end']))}")
        return f"Change meeting: {ev.get('summary', '')}", "\n".join(changes) or "(no changes)", \
            "Guests will be notified." if a.get("notify") else "", a
    if name == "cancel_calendar_event":
        ev = _find_event(a.get("event", ""))
        a["event_id"] = ev["id"]
        return f"Cancel meeting: {ev.get('summary', '')}", _event_times(ev), \
            "This removes it from your calendar." + (" Guests will be told." if a.get("notify") else ""), a
    if name == "add_task":
        return f"Add task: {a.get('title', '')}", ("Due: " + str(a["due"])) if a.get("due") else "No due date", "", a
    if name == "complete_task":
        list_id, task_id, title = _find_task(a.get("title", ""))
        a.update(list_id=list_id, task_id=task_id, title=title)
        return f"Mark done: {title}", "Google Tasks", "", a
    if name == "create_gmail_draft":
        people = _emails(a.get("to"))
        return "Gmail draft (not sent)", f"To: {', '.join(people)}\nSubject: {a.get('subject', '')}\n\n{_clip(a.get('body', ''), 500)}", \
            "Saved to Drafts only. You send it yourself from Gmail.", a
    return name, _clip(a, 300), "", a


TOOLS = {
    "get_unread_emails": get_unread_emails,
    "get_todays_schedule": get_todays_schedule,
    "client_last_contact": client_last_contact,
    "lead_from_email": lead_from_email,
    "business_mail": business_mail,
    "phone_alert": phone_alert,
    "search_drive_files": search_drive_files,
    "read_drive_file": read_drive_file,
    "get_tasks": get_tasks,
    "create_calendar_event": create_calendar_event,
    "update_calendar_event": update_calendar_event,
    "cancel_calendar_event": cancel_calendar_event,
    "add_task": add_task,
    "complete_task": complete_task,
    "create_gmail_draft": create_gmail_draft,
}
WRITE_TOOLS = {"create_calendar_event", "update_calendar_event", "cancel_calendar_event",
               "add_task", "complete_task", "create_gmail_draft"}

# Ollama /api/chat tool schemas.
TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_unread_emails",
        "description": "Read the user's newest unread Gmail inbox messages (sender, subject, snippet). Read-only.",
        "parameters": {"type": "object", "properties": {
            "max_results": {"type": "integer", "description": "How many messages, 1-10. Default 5."}},
            "required": []}}},
    {"type": "function", "function": {
        "name": "get_todays_schedule",
        "description": "List today's events on the user's Google Calendar with times. Read-only.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
        "name": "search_drive_files",
        "description": "Search the user's Google Drive (Docs, Sheets, Slides, PDFs) by name or content. Empty query lists recent files. Read-only.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "Words to search for, e.g. 'invoice' or 'pitch deck'."}},
            "required": []}}},
    {"type": "function", "function": {
        "name": "read_drive_file",
        "description": "Read the text of one Google Doc, Sheet or Slides file by its name (or file id). Read-only.",
        "parameters": {"type": "object", "properties": {
            "name": {"type": "string", "description": "File name or part of it."}},
            "required": ["name"]}}},
    {"type": "function", "function": {
        "name": "get_tasks",
        "description": "List the user's open Google Tasks (to-dos) with due dates. Read-only.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
]

_S = lambda d: {"type": "string", "description": d}  # noqa: E731
TOOL_SCHEMAS += [
    {"type": "function", "function": {"name": "create_calendar_event",
        "description": "Book a meeting on Sir's Google Calendar. Sir confirms on screen before it is created.",
        "parameters": {"type": "object", "properties": {
            "title": _S("Meeting title"), "start": _S("Local start time, ISO format e.g. 2026-12-08T16:00"),
            "end": _S("Optional local end time, ISO format"), "duration_minutes": {"type": "integer", "description": "Used when no end time. Default 30."},
            "attendees": {"type": "array", "items": {"type": "string"}, "description": "Guest email addresses"},
            "location": _S("Optional place or link"), "description": _S("Optional notes"),
            "send_invites": {"type": "boolean", "description": "Email invitations to guests. Default false."}},
            "required": ["title", "start"]}}},
    {"type": "function", "function": {"name": "update_calendar_event",
        "description": "Move or rename an upcoming meeting. Sir confirms on screen.",
        "parameters": {"type": "object", "properties": {
            "event": _S("Words from the meeting title"), "new_start": _S("New local start time, ISO format"),
            "new_end": _S("Optional new end time"), "new_title": _S("Optional new title")}, "required": ["event"]}}},
    {"type": "function", "function": {"name": "cancel_calendar_event",
        "description": "Cancel (delete) an upcoming meeting. Sir confirms on screen.",
        "parameters": {"type": "object", "properties": {"event": _S("Words from the meeting title")}, "required": ["event"]}}},
    {"type": "function", "function": {"name": "add_task",
        "description": "Add a to-do to Google Tasks. Sir confirms on screen.",
        "parameters": {"type": "object", "properties": {"title": _S("Task"), "due": _S("Optional due date YYYY-MM-DD"),
            "notes": _S("Optional notes")}, "required": ["title"]}}},
    {"type": "function", "function": {"name": "complete_task",
        "description": "Mark a Google Task as done. Sir confirms on screen.",
        "parameters": {"type": "object", "properties": {"title": _S("Words from the task title")}, "required": ["title"]}}},
    {"type": "function", "function": {"name": "create_gmail_draft",
        "description": "Write a Gmail DRAFT (never sent) for Sir to review and send himself. Sir confirms on screen.",
        "parameters": {"type": "object", "properties": {"to": _S("Recipient email address(es), comma separated"),
            "subject": _S("Subject"), "body": _S("Email text")}, "required": ["to", "subject", "body"]}}},
]

TOOL_LABELS = {"get_unread_emails": "GMAIL", "get_todays_schedule": "CALENDAR",
               "search_drive_files": "DRIVE", "read_drive_file": "DRIVE", "get_tasks": "TASKS",
               "create_calendar_event": "CALENDAR", "update_calendar_event": "CALENDAR",
               "cancel_calendar_event": "CALENDAR", "add_task": "TASKS", "complete_task": "TASKS",
               "create_gmail_draft": "GMAIL"}
TOOL_GROUPS = {"get_unread_emails": "mail", "create_gmail_draft": "mail", "get_todays_schedule": "calendar",
               "create_calendar_event": "calendar", "update_calendar_event": "calendar",
               "cancel_calendar_event": "calendar", "search_drive_files": "drive", "read_drive_file": "drive",
               "get_tasks": "tasks", "add_task": "tasks", "complete_task": "tasks"}
ROUTES = {
    "mail": r"\b(e-?mails?|mails?|inbox|unread|gmail|draft|reply|write to)\b|ईमेल|मेल",
    "calendar": r"\b(calendar|schedule|meetings?|agenda|appointments?|events?|book|reschedule|postpone|cancel|call with)\b|मीटिंग|कैलेंडर",
    "drive": r"\b(drive|docs?|document|sheets?|spreadsheet|slides?|presentation|deck|pdf)\b",
    "tasks": r"\b(tasks?|to-?dos?|remind me|reminder|done with|finished)\b|टास्क",
}


def run_tool(name: str, arguments: dict | None) -> dict:
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"Unknown tool {name!r}"}
    if isinstance(arguments, str):
        try:
            import json
            arguments = json.loads(arguments)
        except ValueError:
            arguments = {}
    args = arguments if isinstance(arguments, dict) else {}
    import inspect
    allowed = set(inspect.signature(fn).parameters)
    try:
        return fn(**{k: v for k, v in args.items() if k in allowed})
    except Exception as exc:  # report, never crash the console
        global _creds
        text = f"{type(exc).__name__}: {str(exc)}"
        if "invalid_grant" in text or "RefreshError" in text or "sign-in expired" in text:
            _creds = None
            return {"error": "Google login expired. Close JARVIS and double-click Connect-Google.cmd to sign in again.",
                    "relink": True}
        return {"error": _clip(text, 200)}


# ------------------------------------------------------------------- commands
def authorize() -> None:
    from google_auth_oauthlib.flow import InstalledAppFlow

    secrets = credentials_file()
    if secrets is None:
        DATA.mkdir(parents=True, exist_ok=True)
        print("\nNo credentials.json found.")
        print("Download your OAuth client (type: Desktop app) from Google Cloud Console,")
        print("rename it to credentials.json and put it here:\n  ", DATA)
        print("Then run this script again.")
        sys.exit(1)
    flow = InstalledAppFlow.from_client_secrets_file(str(secrets), SCOPES)
    print("Opening your browser for Google sign-in (Gmail, Calendar, Drive, Tasks).", flush=True)
    creds = flow.run_local_server(port=0, open_browser=True,
                                  authorization_prompt_message="If the browser did not open, visit: {url}",
                                  success_message="J.A.R.V.I.S. is linked. You can close this tab.")
    DATA.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(creds.to_json(), encoding="utf-8")
    print("Saved:", TOKEN)


def self_test() -> None:
    mail = get_unread_emails(3)
    cal = get_todays_schedule()
    print(f"PASS  Gmail: about {mail['unread_estimate']} unread, showing {mail['shown']}.")
    for m in mail["emails"]:
        print("   -", m["from"], "|", m["subject"])
    print(f"PASS  Calendar: {cal['count']} event(s) on {cal['date']}.")
    for e in cal["events"]:
        print("   -", e["time"], e["title"])
    drive = search_drive_files("", 3)
    print(f"PASS  Drive: {drive['count']} recent file(s).")
    for f in drive["files"]:
        print("   -", f["type"], "|", f["name"])
    tasks = get_tasks(5)
    print(f"PASS  Tasks: {tasks['count']} open task(s).")
    for t in tasks["tasks"]:
        print("   -", t["title"], t["due"])


def main() -> None:
    if "--revoke" in sys.argv:
        if TOKEN.exists():
            TOKEN.unlink()
            print("Removed", TOKEN)
        else:
            print("No saved token.")
        return
    if not libraries_ready():
        install_libraries()
        if not libraries_ready():
            print("The Google libraries did not install. Check the messages above.")
            sys.exit(1)
    if "--test" in sys.argv:
        self_test()
        return
    authorize()
    self_test()


if __name__ == "__main__":
    main()
