"""Connect the Dropbox sound-catalogue app using OAuth 2.0 PKCE.

This script stores only the app key and refresh token in dropbox_token.json,
which is ignored by Git. It never writes an access token into the site.
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOKEN_FILE = ROOT / "dropbox_token.json"
SCOPES = "files.metadata.read sharing.read sharing.write"


def api_call(endpoint: str, access_token: str, payload: dict) -> dict:
    request = urllib.request.Request(
        f"https://api.dropboxapi.com/2/{endpoint}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Dropbox API {endpoint} returned HTTP {error.code}: {detail}") from error


def main() -> int:
    print("This connects only the Dropbox app folder. The app key is stored locally; no secret is needed.")
    app_key = input("Enter the Dropbox app key from the app's Settings tab: ").strip()
    if not app_key:
        print("No app key entered.")
        return 1

    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
    query = urllib.parse.urlencode({
        "client_id": app_key,
        "response_type": "code",
        "token_access_type": "offline",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "scope": SCOPES,
    })
    authorize_url = "https://www.dropbox.com/oauth2/authorize?" + query
    print("\nOpen this Dropbox authorization page and approve the app:\n")
    print(authorize_url)
    print("\nDropbox will show an authorization code. Paste that code below.")
    code = input("Authorization code: ").strip()
    if not code:
        print("No authorization code entered.")
        return 1

    form = urllib.parse.urlencode({
        "code": code,
        "grant_type": "authorization_code",
        "client_id": app_key,
        "code_verifier": verifier,
    }).encode("ascii")
    request = urllib.request.Request(
        "https://api.dropboxapi.com/oauth2/token",
        data=form,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            token = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        print(f"Dropbox authorization failed (HTTP {error.code}): {detail}")
        return 1

    refresh_token = token.get("refresh_token")
    access_token = token.get("access_token")
    if not refresh_token or not access_token:
        print("Dropbox did not return an offline refresh token. Check that offline access was approved.")
        return 1
    try:
        listing = api_call("files/list_folder", access_token, {"path": "", "recursive": False, "limit": 20})
    except RuntimeError as error:
        print(str(error))
        return 1

    TOKEN_FILE.write_text(json.dumps({
        "app_key": app_key,
        "refresh_token": refresh_token,
        "scopes": SCOPES.split(),
    }, indent=2), encoding="utf-8")
    print(f"Connected successfully. Dropbox returned {len(listing.get('entries', []))} items in the app folder.")
    print(f"Local token saved to {TOKEN_FILE.name} (ignored by Git).")
    print("In Dropbox on the web, look under Apps for the folder named after your app.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
