# Refreshing the Vrark Art catalogue

1. Copy the Google Drive OAuth desktop-client file into this repository folder and name it `credentials.json`. It is ignored by Git and will not be published.
2. The first run opens a browser for Google authorisation and creates `token.json` here. You can instead copy your existing `token.json` from another working folder to avoid authorising again; token files are also ignored by Git.
3. Install the dependencies once:

   `py -m pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib`

4. Double-click `refresh_drive_catalogue.bat`. This single run refreshes the Drive-backed catalogues and the sound catalogue, adding Dropbox playback links to the sound entries.

The script rebuilds these files in this repository folder: `drive-catalogue.js`, `drive-contributors.js`, `drive-dates.js`, `static-catalogue.js`, `gump-catalogue.js`, `sound-catalogue.js`, `maps-catalogue.js`, `misc-catalogue.js`, `tool-catalogue.js`, `site-catalogue.js`, and `program-updates.js`. Run this copy of the refresher, then review the generated files in GitHub Desktop and push them to publish the latest catalogue.

The Equipment Drive folder is scanned recursively. `.vd` files are marked as P-slot animations even when their filenames have no P tag; adjacent preview/miniature images are paired by filename. Image files ending in `_static` and `_gump` are added to the Equipment static-art and gump catalogues, including when they are inside subfolders. The Static Art `Doors` folder is read as paired ZIP downloads and `*_preview` images, so each door appears once with its matching preview. If the same contributor has multiple gump files with the same name, the newest Drive version is kept so old replacements do not create duplicate cards or download links.

Optional local files:

- `catalogue_snapshot.json` preserves the previous refresh baseline used to identify newly added assets for notifications. If absent, the first refresh creates a new baseline.
- `discord_webhook.txt` enables Discord notifications. Do not commit it.
- `dropbox_link_cache.json` stores public playback links locally so later refreshes can reuse them instead of requesting each link again. It is ignored by Git; do not commit it.

These local files are excluded by `.gitignore`. Deleted Drive files disappear from the page, newly uploaded files are added on the next refresh, and the `Sliced art` branch is intentionally excluded.

## Sound catalogue sources

The main refresher reads downloadable sounds from the Google Drive `Sounds` folder and playback files from the Dropbox app folder `Sounds/`. Effects and Music are standalone audio files; Creatures ZIP sets remain in Drive with matching preview WAVs in Dropbox, such as `Badger.zip` and `Badger_preview.wav`. Drive IDs remain on download links so the existing site counter can count them. The optional `refresh_sound_catalogue.py` updates only this catalogue. Do not add `dropbox_token.json`, `dropbox_link_cache.json` or `assets/sounds/` to Git.
