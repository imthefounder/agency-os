"""quickbooks — four credentials, one honest connection test.

Intuit does not issue "an API key". A QuickBooks Online app has a client id and
client secret (the app), a realm id (the company), and a refresh token (the grant
that says this app may act for that company). All four are needed before a single
request can be made, which is why this is not a one-box key field.

The test is a real token exchange against Intuit. It is the only way to tell
"pasted" from "works", and a workplace that claimed a connection it had not made
would be worse than one that admits it has none.
"""
from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request

ENV_NAMES = ("QB_CLIENT_ID", "QB_CLIENT_SECRET", "QB_REALM_ID", "QB_REFRESH_TOKEN")
LABELS = {
    "QB_CLIENT_ID": "Client ID",
    "QB_CLIENT_SECRET": "Client Secret",
    "QB_REALM_ID": "Realm ID (Company ID)",
    "QB_REFRESH_TOKEN": "Refresh Token",
}
TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
SANDBOX_URL = "https://sandbox-quickbooks.api.intuit.com"
TIMEOUT = 20


def _refresh(config):
    """The refresh token, from the card or from the Services key box.

    The services catalogue derives one variable per tool (QUICKBOOKS_API_KEY), so
    a refresh token pasted there must work rather than sit in .env unread. Two
    names, one meaning, the card's wins.
    """
    return (config.env("QB_REFRESH_TOKEN") or config.env("QUICKBOOKS_API_KEY") or "")


def state(config):
    """What is on file, masked, and what is still missing."""
    from .config import mask_secret
    fields = {}
    for name in ENV_NAMES:
        # the refresh token may have been pasted in the Services box instead
        value = _refresh(config) if name == "QB_REFRESH_TOKEN" else config.env(name)
        fields[name] = {"label": LABELS[name], "set": bool(value),
                        "masked": mask_secret(value) if value else ""}
    missing = [name for name in ENV_NAMES
               if not (_refresh(config) if name == "QB_REFRESH_TOKEN" else config.env(name))]
    return {"fields": fields, "ready": not missing, "missing": missing,
            "realm": config.env("QB_REALM_ID") or "",
            "what": "Read invoices, expenses and receipts; prepare tax and filing "
                    "work. Nothing is posted without the approval gate."}


def save(config, values):
    """Write only the four names this module owns. Anything else is refused."""
    updates, refused = {}, []
    for raw, value in (values or {}).items():
        name = str(raw).strip().upper()
        if name not in ENV_NAMES:
            refused.append(str(raw))
            continue
        text = str(value or "").strip()
        updates[name] = "" if text in ("-", "clear", "/clear") else text
    if refused:
        return {"ok": False, "refused": refused}
    if not updates:
        return {"ok": False, "refused": [], "error": "nothing to save"}
    out = config.write_env(updates)
    return {"ok": True, "written": out.get("written", []),
            "cleared": out.get("cleared", []), "state": state(config)}


def test(config):
    """Exchange the refresh token for an access token. Never returns a secret."""
    if os.environ.get("AGENCY_OFFLINE") == "1":
        return {"ok": False, "reason": "offline",
                "detail": "this workspace runs offline; the test needs Intuit"}
    values = {name: config.env(name) for name in ENV_NAMES}
    values["QB_REFRESH_TOKEN"] = _refresh(config)
    missing = [name for name, value in values.items() if not value]
    if missing:
        return {"ok": False, "reason": "missing", "missing": missing}
    body = urllib.parse.urlencode({"grant_type": "refresh_token",
                                   "refresh_token": values["QB_REFRESH_TOKEN"]}).encode()
    pair = values["QB_CLIENT_ID"] + ":" + values["QB_CLIENT_SECRET"]
    headers = {
        "Authorization": "Basic " + base64.b64encode(pair.encode()).decode(),
        "Accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    request = urllib.request.Request(TOKEN_URL, data=body, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
            status = response.status
    except urllib.error.HTTPError as err:
        detail = ""
        try:
            detail = (json.loads(err.read().decode("utf-8", "replace"))
                      .get("error_description") or "")
        except Exception:
            detail = ""
        return {"ok": False, "status": err.code,
                "reason": "Intuit refused these credentials", "detail": detail[:200]}
    except Exception as err:
        return {"ok": False, "reason": "no connection to Intuit",
                "detail": type(err).__name__}
    return {"ok": True, "status": status, "realm": values["QB_REALM_ID"],
            "token_type": data.get("token_type", "bearer"),
            "expires_in": data.get("expires_in"),
            "note": "Intuit issued an access token. The refresh token rotates, so "
                    "paste the new one here when it does."}
