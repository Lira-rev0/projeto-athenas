"""Read-only Google Workspace API projections. Data never enters prompts or logs."""

import re
from datetime import UTC, date, datetime, time, timedelta
from time import monotonic
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

import httpx2

SCOPES = {
    "calendar": "https://www.googleapis.com/auth/calendar.events.owned.readonly",
    "gmail": "https://www.googleapis.com/auth/gmail.metadata",
    "chat": "https://www.googleapis.com/auth/chat.spaces.readonly "
    "https://www.googleapis.com/auth/chat.messages.readonly",
}
AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
REVOKE = "https://oauth2.googleapis.com/revoke"
USERINFO = "https://openidconnect.googleapis.com/v1/userinfo"
EVENTS = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
MAIL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"


class ProviderError(Exception):
    """Only sanitized reason codes leave provider adapters."""

    def __init__(self, reason: str = "indisponivel"):
        self.reason = reason
        super().__init__(reason)


def reason(status: int) -> str:
    return {401: "permissao", 403: "permissao", 429: "limite"}.get(status, "indisponivel")


def read(client, url: str, token: str, deadline: float, params=None) -> dict:
    for attempt in range(2):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise ProviderError()
        try:
            reply = client.get(
                url,
                params=params,
                headers={"Authorization": f"Bearer {token}"},
                timeout=min(2.0, remaining),
            )
            if attempt == 0 and reply.status_code in (502, 503, 504):
                continue
            if not reply.is_success:
                raise ProviderError(reason(reply.status_code))
            if reply.status_code == 204:
                return {}
            payload = reply.json()
            if not isinstance(payload, dict):
                raise ProviderError()
            return payload
        except (httpx2.HTTPError, ValueError):
            if attempt == 1:
                raise ProviderError() from None
    raise ProviderError()


def token_exchange(client, data: dict) -> dict:
    try:
        response = client.post(TOKEN, data=data, timeout=3)
        if not response.is_success:
            raise ProviderError(
                "permissao" if response.status_code == 400 else reason(response.status_code)
            )
        payload = response.json()
        if not isinstance(payload, dict):
            raise ProviderError()
        return payload
    except (httpx2.HTTPError, ValueError):
        raise ProviderError() from None


def revoke(client, token: str) -> bool:
    try:
        reply = client.post(REVOKE, data={"token": token}, timeout=3)
        return reply.is_success
    except httpx2.HTTPError:
        return False


def event_time(value: dict):
    if value.get("dateTime"):
        dt = datetime.fromisoformat(value["dateTime"])
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo(value["timeZone"]))
        return dt.isoformat()
    return date.fromisoformat(value["date"]).isoformat()


def calendar_events(client, token: str, owner: UUID, zone: ZoneInfo, deadline: float) -> list[dict]:
    now = datetime.now(zone)
    start = datetime.combine(now.date(), time.min, tzinfo=zone)
    params = {
        "timeMin": now.isoformat(),
        "timeMax": (start + timedelta(days=7)).isoformat(),
        "timeZone": zone.key,
        "singleEvents": "true",
        "orderBy": "startTime",
        "showDeleted": "false",
        "maxResults": 25,
        "fields": "nextPageToken,items(id,summary,start,end,status)",
    }
    events = {}
    for _ in range(3):
        payload = read(client, EVENTS, token, deadline, params)
        for event in payload.get("items", [])[:25]:
            if event.get("status") == "cancelled":
                continue
            key = str(uuid5(owner, "calendar:" + event["id"]))
            events[key] = {
                "id": key,
                "title": (event.get("summary") or "Compromisso")[:240],
                "start": event_time(event["start"]),
                "end": event_time(event["end"]),
                "all_day": "date" in event["start"],
                "source": "calendar",
            }
        if not (page := payload.get("nextPageToken")):
            break
        params["pageToken"] = page
    return list(events.values())


def gmail_messages(client, token: str, owner: UUID, deadline: float) -> list[dict]:
    # gmail.metadata forbids q. Opt for up to five explicitly starred messages.
    selected = read(
        client,
        MAIL,
        token,
        deadline,
        {"labelIds": "STARRED", "maxResults": 5, "fields": "messages(id),resultSizeEstimate"},
    )
    messages = []
    for item in selected.get("messages", [])[:5]:
        identifier = item.get("id", "")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", identifier):
            continue
        payload = read(
            client,
            f"{MAIL}/{identifier}",
            token,
            deadline,
            [
                ("format", "metadata"),
                ("metadataHeaders", "Subject"),
                ("metadataHeaders", "From"),
                ("fields", "id,internalDate,payload/headers"),
            ],
        )
        headers = {
            h["name"].lower(): h["value"] for h in payload.get("payload", {}).get("headers", [])
        }
        received = datetime.fromtimestamp(int(payload["internalDate"]) / 1000, UTC)
        messages.append(
            {
                "id": str(uuid5(owner, f"gmail:{identifier}")),
                "source": "gmail",
                "subject": headers.get("subject", "Sem assunto")[:240],
                "sender": headers.get("from", "Remetente desconhecido")[:254],
                "received_at": received.isoformat(),
                "task_ids": [],
            }
        )
    return messages
