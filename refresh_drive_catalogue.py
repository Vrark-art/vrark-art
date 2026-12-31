"""Rebuild the Vrark Art Drive-backed catalogue.

Setup once:
  1. Place a Google Drive OAuth desktop-client file beside this script as credentials.json.
  2. Install dependencies: py -m pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
  3. Run refresh_drive_catalogue.bat. The first run opens a browser for authorization.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parent
VD_README = Path(r"E:\Repos\Game extraction\tools\dragon-age\vd_studio\release\README.md")
STATIC_README = Path(r"E:\Repos\UO static render studio\release\README.md")
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
ROOT_ID = "1Ul1f-0Q7wg9_R19sMJXd4LPbbtc5Fwo2"
WOW_EXPORT_ID = "1bd1EjfHBvbawVvwzMkYFwZIh3E4NxRfx"
EQUIPMENT_ID = "1o4bDBFEEvejpungLx23uYFULPAgNrtyU"
STATIC_ART_ID = "1bjh2n_k0BG-dkIqCAr8m_rJTR-VPxiwc"
DOORS_ID = "1oWMeS7N4y8AWqwU5AvXG9KBHzsNgc0-6"
SLICED_ART_ID = "1GgBNBylziHEEIu29JEjV4lgiCUEaZzrR"
ANIMATED_STATICS_ID = "147CNeWolbxxNbhaZWlc2ehc9MeHZoV6U"
SPELL_EFFECTS_ID = "1otxIR-lr0h118pmL_YANSkyg7RwAMwhn"
WALLS_ID = "1Jk9bfh6Q_Y6zNXFC7a0mozIJXRHkq4eO"
SOUNDS_ROOT_ID = "1u99X4Q8Jmlb6oTuaJhmqfU9opdM7UTUa"
MAPS_ID = "1FAW2USSAHRIQiBQ3pjIy4m2CPgVHXxRR"
MISC_ID = "1J4jzkZPFi40-zB2aHXOmSMWn2jHfquyt"
TOOLS_ID = "1Wi9sdRWDykyNSpauoq_yf8dCtqEcI5ZH"
GUMPS_ID = "1S1N2u18SzLNG4mVgDjsquFVL7x5u95np"
PRAPILK_GUMP_ID = "10l39L46tqVuKpjjHamg6SACH1Xa0u5EI"
SITE_URL = "https://vrark-art.github.io/vrark-art/"
UO_DRAGON_ADDED = "2026-12-09T00:00:00Z"
UO_HORIZON_ADDED = "2026-12-09T00:00:00Z"
SNAPSHOT = ROOT / "catalogue_snapshot.json"
WEBHOOK_FILE = ROOT / "discord_webhook.txt"
CONTRIBUTORS = {
    "Dramoor": "1hT_wAPI-IBsYqkK7Y7E_ntFqyYX9RXlq",
    "Lassa": "1ApEvnlp74ts0aB6tSaC34VeADR9pttAO",
    "Prapilk": "1o-F_IiKbULZZRAem8n7eXy8UnXpwNUwQ",
    "Levy": "1p2fL7yOVncGpMY_OSN7X7VKk7iOOvt2d",
    "Senzaiken": "1Sam6G_m2uzVDmLiOhIWMpAK2txW7t9Cu",
}


def auth():
    token = ROOT / "token.json"
    creds = Credentials.from_authorized_user_file(token, SCOPES) if token.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            creds = InstalledAppFlow.from_client_secrets_file(ROOT / "credentials.json", SCOPES).run_local_server(port=0)
        token.write_text(creds.to_json(), encoding="utf-8")
    return build("drive", "v3", credentials=creds)


def children(service, parent_id):
    result, token = [], None
    while True:
        response = service.files().list(
            q=f"'{parent_id}' in parents and trashed = false",
            fields="nextPageToken, files(id,name,mimeType,createdTime,modifiedTime)",
            pageSize=1000, pageToken=token,
        ).execute()
        result.extend(response.get("files", []))
        token = response.get("nextPageToken")
        if not token:
            return result


def stem(name):
    return re.sub(r"(?:[_ -]+)(?:Preview|Miniature)$", "", Path(name).stem, flags=re.I).strip()


def latest_drive_time(item):
    """Use the later of Drive creation and modification times for recent sorting."""
    values = [value for value in (item.get("createdTime"), item.get("modifiedTime")) if value]
    if not values:
        return None
    return max(values, key=lambda value: datetime.fromisoformat(value.replace("Z", "+00:00")))


def make_entries(service, parent_id, contributor=None):
    files = children(service, parent_id)
    vds = [f for f in files if f["name"].lower().endswith(".vd")]
    folders = {f["name"].lower(): f["id"] for f in files if f["mimeType"] == "application/vnd.google-apps.folder"}
    previews = {stem(f["name"]): f for f in children(service, folders["previews"])} if "previews" in folders else {}
    miniatures = {stem(f["name"]): f for f in children(service, folders["miniatures"])} if "miniatures" in folders else {}
    entries = []
    dates = {}
    for vd in vds:
        name = Path(vd["name"]).stem
        entries.append({"name": name, "vdId": vd["id"], "previewId": previews.get(name, {}).get("id"), "miniatureId": miniatures.get(name, {}).get("id"), **({"contributor": contributor} if contributor else {})})
        dates[vd["id"]] = latest_drive_time(vd)
    return entries, dates


def make_wow_entries(service):
    """Import the large WoW-exporter collection using its generated suffixes."""
    files = children(service, WOW_EXPORT_ID)
    folders = {f["name"].lower(): f["id"] for f in files if f["mimeType"] == "application/vnd.google-apps.folder"}
    vds = []
    excluded = {"gif previews", "shrink miniatures"}
    for kind, folder_id in folders.items():
        if kind not in excluded:
            vds.extend(children(service, folder_id))
    previews = {Path(f["name"]).stem.removesuffix("_walk_direction-1"): f for f in children(service, folders["gif previews"])}
    miniatures = {Path(f["name"]).stem.removesuffix("_idle_action-1_direction-1_frame-0"): f for f in children(service, folders["shrink miniatures"])}
    entries, dates = [], {}
    for vd in (f for f in vds if f["name"].lower().endswith(".vd")):
        name = Path(vd["name"]).stem
        entries.append({"name": name, "vdId": vd["id"], "previewId": previews.get(name, {}).get("id"), "miniatureId": miniatures.get(name, {}).get("id"), "contributor": "Vrark"})
        dates[vd["id"]] = latest_drive_time(vd)
    return entries, dates


def make_equipment_entries(service):
    """Import P-slot equipment recursively, pairing previews beside each .vd file."""
    entries, dates = [], {}

    def walk(folder_id):
        files = children(service, folder_id)
        images = [
            item for item in files
            if item["mimeType"].startswith("image/")
            and Path(item["name"]).suffix.lower() in {".gif", ".png", ".bmp"}
        ]
        previews = {
            Path(item["name"]).stem: item for item in images
            if Path(item["name"]).stem.lower().endswith("_p")
        }
        miniatures = {
            Path(item["name"]).stem: item for item in images
            if Path(item["name"]).suffix.lower() in {".png", ".bmp"}
            and Path(item["name"]).stem.lower().endswith("_p")
        }
        for vd in (item for item in files if item["name"].lower().endswith(".vd")):
            name = Path(vd["name"]).stem
            preview = next((
                item for item in images
                if Path(item["name"]).stem.casefold() == name.casefold()
                and Path(item["name"]).suffix.lower() == ".gif"
            ), previews.get(name))
            miniature = next((
                item for item in images
                if Path(item["name"]).stem.casefold() == name.casefold()
                and Path(item["name"]).suffix.lower() in {".png", ".bmp"}
            ), miniatures.get(name))
            entries.append({
                "name": name,
                "slot": "P",
                "vdId": vd["id"],
                "previewId": preview.get("id") if preview else None,
                "miniatureId": miniature.get("id") if miniature else None,
                "contributor": "Vrark",
            })
            dates[vd["id"]] = latest_drive_time(vd)

        for folder in (item for item in files if item["mimeType"] == "application/vnd.google-apps.folder"):
            walk(folder["id"])

    walk(EQUIPMENT_ID)
    return entries, dates


def make_static_entries(service):
    """Collect ordinary static-art files recursively, excluding the sliced-art branch."""
    entries = []

    def walk(folder_id, category):
        for item in children(service, folder_id):
            if item["mimeType"] == "application/vnd.google-apps.folder":
                if item["name"].strip().lower() not in {"sliced art", "walls", "doors"}:
                    walk(item["id"], category or item["name"])
                continue
            name = item["name"]
            lower = name.lower()
            is_image = item["mimeType"].startswith("image/")
            is_archive = lower.endswith((".zip", ".rar", ".7z")) or "zip" in item["mimeType"] or "rar" in item["mimeType"]
            if is_image or is_archive:
                entries.append({"name": Path(name).stem, "id": item["id"], "previewId": item["id"] if is_image else None, "category": category or "Static art", "contributor": "Vrark", "mimeType": item["mimeType"], "createdTime": item.get("createdTime"), "modifiedTime": item.get("modifiedTime")})

    walk(STATIC_ART_ID, "")
    def walk_equipment(folder_id):
        for item in children(service, folder_id):
            if item["mimeType"] == "application/vnd.google-apps.folder":
                walk_equipment(item["id"])
                continue
            if item["mimeType"].startswith("image/") and Path(item["name"]).stem.casefold().endswith("_static"):
                entries.append({"name": Path(item["name"]).stem[:-7].rstrip(" _-"), "id": item["id"], "previewId": item["id"], "category": "Equipment", "contributor": "Vrark", "mimeType": item["mimeType"], "createdTime": item.get("createdTime"), "modifiedTime": item.get("modifiedTime")})

    walk_equipment(EQUIPMENT_ID)
    return entries


def make_paired_static_entries(service, folder_id, category, contributor="Vrark"):
    """Import ZIP files from a category folder and pair them with *_preview images."""
    files = children(service, folder_id)
    previews = {
        Path(item["name"]).stem[:-8].rstrip(" _-"): item
        for item in files
        if item["mimeType"].startswith("image/")
        and Path(item["name"]).stem.lower().endswith("_preview")
    }
    entries = []
    for item in files:
        name = item["name"]
        lower = name.lower()
        if not (lower.endswith(".zip") or "zip" in item["mimeType"]):
            continue
        base = Path(name).stem
        preview = previews.get(base)
        entries.append({
            "name": base,
            "id": item["id"],
            "previewId": preview.get("id") if preview else None,
            "category": category,
            "contributor": contributor,
            "mimeType": item["mimeType"],
            "createdTime": item.get("createdTime"),
            "modifiedTime": item.get("modifiedTime"),
        })
    return entries


def make_sliced_static_entries(service):
    return make_paired_static_entries(service, SLICED_ART_ID, "sliced art")


def make_tool_entries(service, fiddler_release=None, rigtransfer_repo=None):
    """Import tool ZIPs and optional *_preview images for the recent-upload page."""
    files = children(service, TOOLS_ID)
    previews = {
        Path(item["name"]).stem[:-8].rstrip(" _-"): item
        for item in files
        if item["mimeType"].startswith("image/")
        and Path(item["name"]).stem.lower().endswith("_preview")
    }
    names = {
        "uo_static_render_studio": "Static Studio",
        "vd_studio_by_vrark": "VD Studio",
        "vrark-viewer": "Levy's download tool for Vrark-Art",
        "vrark's gif tools v.46": "Vrark's GIF tools",
        "statictools": "Blender static tool",
        "animationtools": "Blender animation tool",
        "vrarks_vd_exporter_install": "Blender .vd add-on",
    }
    entries = []
    zip_bases = set()
    for item in files:
        name = item["name"]
        lower = name.lower()
        if not (lower.endswith(".zip") or "zip" in item["mimeType"]):
            continue
        base = Path(name).stem
        zip_bases.add(base.casefold())
        entries.append({
            "name": names.get(base.casefold(), base),
            "id": item["id"],
            "previewId": previews.get(base, {}).get("id"),
            "kind": "Tool",
            "category": "Tools",
            "contributor": "Vrark",
            "mimeType": item["mimeType"],
            "createdTime": item.get("createdTime"),
            "modifiedTime": item.get("modifiedTime"),
        })

    fiddler_preview = next((item for base, item in previews.items() if "fiddler" in base.casefold()), None)
    if fiddler_preview and "dramoor's fiddler" not in zip_bases:
        release_id = str((fiddler_release or {}).get("id") or (fiddler_release or {}).get("tag_name") or "preview")
        entries.append({
            "name": "Dramoor's Fiddler",
            "previewId": fiddler_preview["id"],
            "url": "https://github.com/Dramoor/UOFiddler/releases",
            "snapshotId": "github:dramoor-uofiddler:" + release_id,
            "releaseId": release_id,
            "kind": "Tool",
            "category": "Tools",
            "contributor": "Dramoor",
            "createdTime": fiddler_preview.get("createdTime"),
            "modifiedTime": (fiddler_release or {}).get("published_at") or fiddler_preview.get("modifiedTime"),
        })
    if rigtransfer_repo:
        entries.append({
            "name": "RigTransfer Studio",
            "previewId": "assets/tools/rigtransfer-studio.png",
            "url": "https://github.com/PerseidesAI/rigtransfer-studio",
            "snapshotId": "github:perseidesai-rigtransfer-studio:" + str(rigtransfer_repo.get("pushed_at") or rigtransfer_repo.get("updated_at") or "unknown"),
            "kind": "Tool",
            "category": "Tools",
            "contributor": "PerseidesAI",
            "createdTime": rigtransfer_repo.get("created_at"),
            "modifiedTime": rigtransfer_repo.get("pushed_at") or rigtransfer_repo.get("updated_at"),
        })
    return entries


def fetch_github_latest_release():
    url = "https://api.github.com/repos/Dramoor/UOFiddler/releases/latest"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "VrarkArtCatalogue/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as error:
        print(f"GitHub release check failed: {error}")
        return None


def fetch_github_releases(owner="Dramoor", repo="UOFiddler", limit=10):
    url = f"https://api.github.com/repos/{owner}/{repo}/releases?per_page={limit}"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "VrarkArtCatalogue/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as error:
        print(f"GitHub release-history check failed for {owner}/{repo}: {error}")
        return []


def fetch_github_repo(owner, repo):
    url = f"https://api.github.com/repos/{owner}/{repo}"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "VrarkArtCatalogue/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as error:
        print(f"GitHub repository check failed for {owner}/{repo}: {error}")
        return None


def markdown_lines(text):
    lines = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("<!--"):
            continue
        line = re.sub(r"^[-*+]\s+", "", line)
        line = re.sub(r"`([^`]+)`", r"\1", line)
        line = re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", line)
        lines.append(line)
    return lines


def readme_changelog(path, program):
    if not path.exists():
        return [{"program": program, "title": "Changelog unavailable", "body": [f"The {program} README was not found on this computer."]}]
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    start = next((index + 1 for index, line in enumerate(lines) if re.match(r"^##\s+(?:Changelog|Recent changes|Changes|Release notes)\s*$", line, re.I)), None)
    if start is None:
        return [{"program": program, "title": "No changelog entries yet", "body": ["Add a ## Changelog section to the README to show dated changes here."], "date": datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat()}]
    section = []
    for line in lines[start:]:
        if re.match(r"^##\s+", line):
            break
        section.append(line)
    entries = []
    current = None
    for line in section:
        heading = re.match(r"^###\s+(.+?)\s*$", line)
        date_heading = re.match(r"^\*\*(\d{4}-\d{2}-\d{2})\*\*\s*$", line)
        if heading or date_heading:
            if current:
                entries.append(current)
            if date_heading:
                current = {"program": program, "title": date_heading.group(1), "date": date_heading.group(1), "body": []}
            else:
                current = {"program": program, "title": heading.group(1), "body": []}
            continue
        if current:
            current["body"].extend(markdown_lines(line))
    if current:
        entries.append(current)
    return entries or [{"program": program, "title": "No changelog entries yet", "body": ["The README has a Changelog heading but no entries below it."]}]


def make_program_updates(releases, rigtransfer_releases=None, prapilk_releases=None):
    entries = []
    release_sources = [
        (releases, "Dramoor's Fiddler", "https://github.com/Dramoor/UOFiddler/releases"),
        (rigtransfer_releases or [], "RigTransfer Studio", "https://github.com/PerseidesAI/rigtransfer-studio/releases"),
        (prapilk_releases or [], "Prapilk's Fiddler plugin", "https://github.com/Prapilk/Granny3D/releases"),
    ]
    for source_releases, program, fallback_url in release_sources:
        for release in source_releases:
            if release.get("draft") or release.get("prerelease"):
                continue
            entries.append({
                "program": program,
                "title": release.get("name") or release.get("tag_name") or "Release",
                "date": release.get("published_at") or release.get("created_at"),
                "body": markdown_lines(release.get("body")) or ["See the GitHub release for details."],
                "url": release.get("html_url") or fallback_url,
            })
    entries.extend(readme_changelog(VD_README, "VD Studio"))
    entries.extend(readme_changelog(STATIC_README, "Static Studio"))
    return entries


def fetch_site_version(url, fallback):
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "VrarkArtCatalogue/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            last_modified = response.headers.get("Last-Modified")
            etag = response.headers.get("ETag")
        modified = parsedate_to_datetime(last_modified).astimezone().isoformat() if last_modified else fallback
        return modified, etag or last_modified or fallback
    except Exception as error:
        print(f"Site update check failed for {url}: {error}")
    return fallback, fallback


def make_external_entries(service):
    tool_files = children(service, TOOLS_ID)
    previews = {
        Path(item["name"]).stem[:-8].rstrip(" _-").casefold(): item
        for item in tool_files
        if item["mimeType"].startswith("image/")
        and Path(item["name"]).stem.lower().endswith("_preview")
    }
    sites = [
        {
            "key": "uo-dragon",
            "name": "The UO Dragon shard",
            "description": "A heavily customised shard by Laravel. Check it out!",
            "url": "https://uodragon.com/en/",
            "added": UO_DRAGON_ADDED,
            "contributor": "Laravel",
            "preview": "uodragon-logo",
        },
        {
            "key": "uo-horizon",
            "name": "UO Horizon",
            "description": "Home shard by Alkh3m and Vrark.",
            "url": "https://www.uohorizon.com/",
            "added": UO_HORIZON_ADDED,
            "contributor": "UO Horizon",
            "preview": "Horizon-logo",
        },
    ]
    entries = []
    for site in sites:
        modified, fingerprint = fetch_site_version(site["url"], site["added"])
        entries.append({
            "name": site["name"],
            "description": site["description"],
            "url": site["url"],
            "previewId": previews.get(site["preview"].casefold(), {}).get("id"),
            "snapshotId": "site:" + site["key"] + ":" + fingerprint,
            "kind": "Site",
            "contributor": site["contributor"],
            "createdTime": site["added"],
            "modifiedTime": modified,
        })
    return entries


def make_contributor_static_entries(service):
    """Import Static art subfolders from contributor directories."""
    entries = []

    def walk(folder_id, contributor, category="Static art"):
        for item in children(service, folder_id):
            if item["mimeType"] == "application/vnd.google-apps.folder":
                walk(item["id"], contributor, category)
                continue
            name = item["name"]
            lower = name.lower()
            is_image = item["mimeType"].startswith("image/")
            is_archive = lower.endswith((".zip", ".rar", ".7z")) or "zip" in item["mimeType"] or "rar" in item["mimeType"]
            if is_image or is_archive:
                entries.append({
                    "name": Path(name).stem,
                    "id": item["id"],
                    "previewId": item["id"] if is_image else None,
                    "category": category,
                    "contributor": contributor,
                    "mimeType": item["mimeType"],
                    "createdTime": item.get("createdTime"),
                    "modifiedTime": item.get("modifiedTime"),
                })

    for contributor, folder_id in CONTRIBUTORS.items():
        for item in children(service, folder_id):
            if item["mimeType"] == "application/vnd.google-apps.folder" and item["name"].strip().lower() == "static art":
                walk(item["id"], contributor)
    return entries


def make_contributor_sliced_entries(service):
    """Import sliced-art ZIPs and previews from contributor Sliced art folders."""
    entries = []
    for contributor, folder_id in CONTRIBUTORS.items():
        for item in children(service, folder_id):
            if item["mimeType"] == "application/vnd.google-apps.folder" and item["name"].strip().lower() == "sliced art":
                entries.extend(make_paired_static_entries(service, item["id"], "sliced art", contributor))
    return entries


def make_gump_entries(service):
    entries = []
    for folder_id, contributor in ((GUMPS_ID, "Vrark"), (PRAPILK_GUMP_ID, "Prapilk")):
        for item in children(service, folder_id):
            if item["mimeType"].startswith("image/"):
                entries.append({"name": Path(item["name"]).stem, "id": item["id"], "previewId": item["id"], "contributor": contributor, "createdTime": item.get("createdTime"), "modifiedTime": item.get("modifiedTime")})
    return entries


def make_named_gump_entries(service, sources):
    """Also expose explicitly named *_gump image files from catalogue source folders."""
    entries = []
    def walk(folder_id, contributor):
        for item in children(service, folder_id):
            if item["mimeType"] == "application/vnd.google-apps.folder":
                walk(item["id"], contributor)
                continue
            if not item["mimeType"].startswith("image/"):
                continue
            stem_name = Path(item["name"]).stem
            if not stem_name.lower().endswith("_gump"):
                continue
            entries.append({"name": stem_name[:-5].rstrip(" _-"), "id": item["id"], "previewId": item["id"], "contributor": contributor, "createdTime": item.get("createdTime"), "modifiedTime": item.get("modifiedTime")})
    for folder_id, contributor in sources:
        walk(folder_id, contributor)
    return entries


def make_sound_entries(service):
    """Collect standalone sound files and ZIP sets with adjacent preview audio."""
    def audio_file(item):
        return item.get("mimeType", "").startswith("audio/") or Path(item["name"]).suffix.lower() in {".wav", ".mp3", ".ogg", ".m4a", ".flac"}

    def sound_stem(name):
        value = Path(name).stem
        value = re.sub(r"(?:[_ -]+)preview$", "", value, flags=re.I)
        return re.sub(r"[^a-z0-9]", "", value.casefold())

    entries = []
    for category in children(service, SOUNDS_ROOT_ID):
        if category["mimeType"] != "application/vnd.google-apps.folder":
            continue
        files = children(service, category["id"])
        previews = {sound_stem(item["name"]): item for item in files if audio_file(item)}
        used_previews = set()
        for archive in (item for item in files if Path(item["name"]).suffix.lower() == ".zip"):
            key = sound_stem(archive["name"])
            preview = previews.get(key)
            if not preview and key.startswith("demonic"):
                preview = previews.get(key[len("demonic"):])
            entries.append({
                "name": Path(archive["name"]).stem.replace("_", " "),
                "category": category["name"],
                "kind": "set",
                "downloadId": archive["id"],
                "previewId": preview["id"] if preview else None,
                "previewName": preview["name"] if preview else None,
                "previewPath": f"assets/sounds/{preview['id']}{Path(preview['name']).suffix.lower()}" if preview else None,
            })
            if preview:
                used_previews.add(preview["id"])
        for item in files:
            if not audio_file(item) or item["id"] in used_previews:
                continue
            entries.append({
                "name": Path(item["name"]).stem,
                "category": category["name"],
                "kind": "single",
                "audioId": item["id"],
                "downloadId": item["id"],
                "audioPath": f"assets/sounds/{item['id']}{Path(item['name']).suffix.lower()}",
            })
    return sorted(entries, key=lambda item: (item["category"].casefold(), item["name"].casefold()))


def make_map_entries(service):
    files = children(service, MAPS_ID)
    by_name = {item["name"].casefold(): item for item in files}
    package = by_name.get("ilshenar_flat.zip")
    preview = by_name.get("ilshenar_flat_preview.png")
    readme = by_name.get("ilshenar_flat_readme.txt")
    if not package:
        return []
    return [{
        "name": "Flattened Ilshenar map",
        "downloadId": package["id"],
        "previewId": preview["id"] if preview else None,
        "readmeId": readme["id"] if readme else None,
        "description": "A flattened version of the original 2,304 × 1,600 Ilshenar map, with outdoor grass and forest ground levelled for house placement. The package includes matching client map files and optional ServUO decoration, region, teleporter and spawn updates. Read the included instructions and back up existing files before installing."
    }]


def make_misc_entries(service):
    descriptions = {
        "names.xml": "An expanded ServUO name list. It adds 27 creature and faction name categories, including trolls, ogres, goblins, yeti, wendigo, barbarians, bugbears, hobgoblins and gnolls, and substantially expands existing male, female and creature lists."
    }
    entries = []
    for item in children(service, MISC_ID):
        if item["mimeType"] == "application/vnd.google-apps.folder":
            continue
        description = descriptions.get(item["name"].casefold())
        if not description:
            continue
        entries.append({"name": item["name"], "downloadId": item["id"], "description": description})
    return entries


DROPBOX_TOKEN_FILE = ROOT / "dropbox_token.json"
DROPBOX_LINK_CACHE_FILE = ROOT / "dropbox_link_cache.json"
DROPBOX_SOUNDS_PATH = "/Sounds"
SOUND_AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".m4a", ".flac"}


def dropbox_post_json(endpoint, payload, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"https://api.dropboxapi.com/2/{endpoint}",
        data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Dropbox API {endpoint} returned HTTP {error.code}: {detail}") from error


def dropbox_access_token():
    if not DROPBOX_TOKEN_FILE.exists():
        raise RuntimeError("Dropbox is not connected. Run connect_dropbox.py once before refreshing the catalogue.")
    credentials = json.loads(DROPBOX_TOKEN_FILE.read_text(encoding="utf-8"))
    form = urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "refresh_token": credentials["refresh_token"],
        "client_id": credentials["app_key"],
    }).encode("ascii")
    request = urllib.request.Request(
        "https://api.dropboxapi.com/oauth2/token", data=form,
        headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))["access_token"]
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Dropbox token refresh returned HTTP {error.code}: {detail}") from error


def dropbox_list_folder(token, path):
    result = dropbox_post_json("files/list_folder", {"path": path, "recursive": False, "limit": 2000}, token)
    entries = result.get("entries", [])
    while result.get("has_more"):
        result = dropbox_post_json("files/list_folder/continue", {"cursor": result["cursor"]}, token)
        entries.extend(result.get("entries", []))
    return entries


def sound_key(name):
    stem_name = Path(name).stem
    stem_name = re.sub(r"(?:[_ -]+)preview$", "", stem_name, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", stem_name.casefold())


def dropbox_playback_url(token, path, cache):
    if path not in cache:
        try:
            result = dropbox_post_json("sharing/create_shared_link_with_settings", {
                "path": path, "settings": {"requested_visibility": "public"},
            }, token)
        except RuntimeError as error:
            if "shared_link_already_exists" not in str(error):
                raise RuntimeError(f"Could not create a public playback link for {path}: {error}") from error
            result = dropbox_post_json("sharing/list_shared_links", {"path": path, "direct_only": True}, token)
            if not result.get("links"):
                raise RuntimeError(f"Dropbox reported an existing link but returned none for {path}") from error
            result = result["links"][0]
        cache[path] = result["url"]
        DROPBOX_LINK_CACHE_FILE.write_text(
            json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if len(cache) % 10 == 0:
            print(f"Saved {len(cache)} Dropbox playback links in the local cache...", flush=True)
    parsed = urllib.parse.urlsplit(cache[path])
    query = urllib.parse.parse_qs(parsed.query)
    query.pop("dl", None)
    query["raw"] = ["1"]
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(query, doseq=True), parsed.fragment))


def add_dropbox_playback_links(entries):
    token = dropbox_access_token()
    print(f"Reading Dropbox playback files under {DROPBOX_SOUNDS_PATH}...", flush=True)
    categories = [item for item in dropbox_list_folder(token, DROPBOX_SOUNDS_PATH) if item[".tag"] == "folder"]
    audio_urls = {}
    links = json.loads(DROPBOX_LINK_CACHE_FILE.read_text(encoding="utf-8")) if DROPBOX_LINK_CACHE_FILE.exists() else {}
    for index, category in enumerate(sorted(categories, key=lambda x: x["name"].casefold()), 1):
        files = dropbox_list_folder(token, category["path_lower"])
        audio_files = [item for item in files if item[".tag"] == "file" and Path(item["name"]).suffix.casefold() in SOUND_AUDIO_EXTENSIONS]
        cached = sum(item["path_lower"] in links for item in audio_files)
        print(f"[{index}/{len(categories)}] {category['name']}: {len(audio_files)} audio files ({cached} cached links)", flush=True)
        for item in audio_files:
            audio_urls[(category["name"].casefold(), sound_key(item["name"]))] = dropbox_playback_url(token, item["path_lower"], links)

    matched = 0
    missing = []
    for item in entries:
        item.pop("audioPath", None)
        item.pop("previewPath", None)
        source_name = item.get("previewName") if item["kind"] == "set" else item["name"]
        playback = audio_urls.get((item["category"].casefold(), sound_key(source_name or item["name"])))
        if not playback:
            playback = audio_urls.get((item["category"].casefold(), sound_key(item["name"])))
        if playback:
            item["audioUrl"] = playback
            matched += 1
        else:
            item.pop("audioUrl", None)
            missing.append(f"{item['category']}/{item['name']}")
    print(f"Matched {matched} Dropbox playback files to {len(entries)} Google Drive downloads.", flush=True)
    if missing:
        print("No Dropbox playback filename match for: " + ", ".join(missing[:20]), flush=True)
    return matched


def write_js(filename, variable, value, header):
    (ROOT / filename).write_text(f"/* {header} */\nif(!document.querySelector('link[data-vrark-favicon]')){{const siteFavicon=document.createElement('link');siteFavicon.rel='icon';siteFavicon.type='image/png';siteFavicon.dataset.vrarkFavicon='';siteFavicon.href='assets/legacy/sigil.png';document.head.appendChild(siteFavicon);}}\nwindow.{variable}={json.dumps(value, ensure_ascii=False, separators=(',', ':'))};\n", encoding="utf-8")


def notify_discord(added):
    if not added or not WEBHOOK_FILE.exists():
        return
    webhook = WEBHOOK_FILE.read_text(encoding="utf-8").strip()
    if not webhook:
        return
    counts = {}
    for item in added:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    summary = "\n".join(f"- {count} {kind.lower()}" for kind, count in counts.items())
    examples = ", ".join(item["name"] for item in added[:5])
    if len(added) > 5:
        examples += f" and {len(added) - 5} more"
    message = f"Vrark Art downloads updated.\n\n{summary}\n\nExamples: {examples}\n\n{SITE_URL}"
    request = urllib.request.Request(webhook, data=json.dumps({"content": message}).encode("utf-8"), headers={"Content-Type": "application/json", "User-Agent": "VrarkArtCatalogue/1.0 (https://vrark-art.github.io/vrark-art/)"}, method="POST")
    with urllib.request.urlopen(request, timeout=20):
        pass


def main():
    service = auth()
    base, dates = make_entries(service, ROOT_ID)
    extras = []
    for contributor, folder_id in CONTRIBUTORS.items():
        entries, contributor_dates = make_entries(service, folder_id, contributor)
        extras.extend(entries)
        dates.update(contributor_dates)
    wow, wow_dates = make_wow_entries(service)
    dates.update(wow_dates)
    equipment, equipment_dates = make_equipment_entries(service)
    dates.update(equipment_dates)
    base.extend(wow)
    base.extend(equipment)
    static = (
        make_static_entries(service)
        + make_sliced_static_entries(service)
        + make_paired_static_entries(service, DOORS_ID, "doors")
        + make_paired_static_entries(service, ANIMATED_STATICS_ID, "animated statics")
        + make_paired_static_entries(service, SPELL_EFFECTS_ID, "spell effects")
        + make_paired_static_entries(service, WALLS_ID, "walls")
        + make_contributor_static_entries(service)
        + make_contributor_sliced_entries(service)
    )
    gumps = make_gump_entries(service)
    gumps.extend(make_named_gump_entries(service, [(ROOT_ID, "Vrark"), (EQUIPMENT_ID, "Vrark")] + [(folder_id, contributor) for contributor, folder_id in CONTRIBUTORS.items()]))
    unique_gumps = {}
    for item in gumps:
        unique_gumps.setdefault(item["id"], item)
    sorted_gumps = sorted(unique_gumps.values(), key=lambda item: latest_drive_time(item) or "", reverse=True)
    unique_gump_names = {}
    for item in sorted_gumps:
        key = (str(item.get("contributor", "")).strip().casefold(), str(item.get("name", "")).strip().casefold())
        unique_gump_names.setdefault(key, item)
    gumps = list(unique_gump_names.values())
    sounds = make_sound_entries(service)
    sound_playbacks = add_dropbox_playback_links(sounds)
    maps = make_map_entries(service)
    misc = make_misc_entries(service)
    fiddler_release = fetch_github_latest_release()
    fiddler_releases = fetch_github_releases()
    rigtransfer_releases = fetch_github_releases("PerseidesAI", "rigtransfer-studio")
    prapilk_releases = fetch_github_releases("Prapilk", "Granny3D")
    rigtransfer_repo = fetch_github_repo("PerseidesAI", "rigtransfer-studio")
    tools = make_tool_entries(service, fiddler_release, rigtransfer_repo)
    external = make_external_entries(service)
    program_updates = make_program_updates(fiddler_releases, rigtransfer_releases, prapilk_releases)
    write_js("drive-catalogue.js", "VRARK_DRIVE_CATALOGUE", base, "Generated from the current Vrark Art root Drive folder.")
    write_js("drive-contributors.js", "VRARK_CONTRIBUTOR_CATALOGUE", extras, "Generated from the Dramoor, Lassa, Prapilk, Levy and Senzaiken Drive folders.")
    write_js("drive-dates.js", "VRARK_DRIVE_DATES", dates, "Drive timestamps for chronological catalogue ordering.")
    write_js("static-catalogue.js", "VRARK_STATIC_CATALOGUE", static, "Generated from site and contributor static-art and sliced-art folders.")
    write_js("gump-catalogue.js", "VRARK_GUMP_CATALOGUE", gumps, "Generated from the root Gumps folder and contributor Gump art files.")
    write_js("sound-catalogue.js", "VRARK_SOUND_CATALOGUE", sounds, "Generated from Google Drive downloads with Dropbox playback links.")
    write_js("maps-catalogue.js", "VRARK_MAP_CATALOGUE", maps, "Generated from the Maps Drive folder.")
    write_js("misc-catalogue.js", "VRARK_MISC_CATALOGUE", misc, "Generated from the Misc Drive folder.")
    write_js("tool-catalogue.js", "VRARK_TOOL_CATALOGUE", tools, "Generated from the Tools and addons Drive folder.")
    write_js("site-catalogue.js", "VRARK_SITE_CATALOGUE", external, "Generated from configured external site update checks.")
    write_js("program-updates.js", "VRARK_PROGRAM_UPDATES", program_updates, "Generated from community GitHub releases and the Studio README changelogs.")
    current = ({"id": x["vdId"], "name": x["name"], "kind": "Animation"} for x in base + extras)
    current = list(current) + [{"id": x["id"], "name": x["name"], "kind": "Static art"} for x in static] + [{"id": x["id"], "name": x["name"], "kind": "Gump art"} for x in gumps] + [{"id": x.get("snapshotId") or x.get("id") or x.get("url"), "name": x["name"], "kind": x.get("kind", "Tool")} for x in tools + external] + [{"id": x["downloadId"], "name": x["name"], "kind": "Sound"} for x in sounds] + [{"id": x["downloadId"], "name": x["name"], "kind": "Map"} for x in maps] + [{"id": x["downloadId"], "name": x["name"], "kind": "Misc"} for x in misc]
    previous = json.loads(SNAPSHOT.read_text(encoding="utf-8")) if SNAPSHOT.exists() else []
    previous_ids = {x["id"] for x in previous}
    added = [x for x in current if x["id"] not in previous_ids]
    SNAPSHOT.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        notify_discord(added)
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        print(f"Discord notification failed: HTTP {error.code} {error.reason}. Discord response: {detail}")
    except Exception as error:
        print(f"Discord notification failed: {error}")
    print(f"Updated {len(base) + len(extras)} animations ({len(base)} Vrark, {len(extras)} contributor uploads), {len(static)} static-art files, {len(gumps)} gumps, {len(tools)} tools and {len(sounds)} sounds ({sound_playbacks} Dropbox playback links).")


if __name__ == "__main__":
    main()
