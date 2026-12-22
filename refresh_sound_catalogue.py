"""Refresh only the sound catalogue, using Drive downloads and Dropbox playback."""
from __future__ import annotations

from refresh_drive_catalogue import (
    add_dropbox_playback_links,
    auth,
    make_sound_entries,
    write_js,
)


def main() -> None:
    service = auth()
    sounds = make_sound_entries(service)
    matched = add_dropbox_playback_links(sounds)
    write_js(
        "sound-catalogue.js",
        "VRARK_SOUND_CATALOGUE",
        sounds,
        "Generated from Google Drive downloads with Dropbox playback links.",
    )
    print(f"Updated {len(sounds)} sounds with {matched} Dropbox playback links.")


if __name__ == "__main__":
    main()
