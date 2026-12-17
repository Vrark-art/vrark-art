# Refreshing the Vrark Art catalogue

1. Copy the Google Drive OAuth desktop-client file into this repository folder and name it `credentials.json`. It is ignored by Git and will not be published.
2. The first run opens a browser for Google authorisation and creates `token.json` here. You can instead copy your existing `token.json` from another working folder to avoid authorising again; token files are also ignored by Git.
3. Install the dependencies once:

   `py -m pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib`

4. Double-click `refresh_drive_catalogue.bat`.

The script rebuilds these files in this repository folder: `drive-catalogue.js`, `drive-contributors.js`, `drive-dates.js`, `static-catalogue.js`, `gump-catalogue.js`, `tool-catalogue.js`, `site-catalogue.js`, and `program-updates.js`. Run this copy of the refresher, then review the generated files in GitHub Desktop and push them to publish the latest catalogue.

Optional local files:

- `catalogue_snapshot.json` preserves the previous refresh baseline used to identify newly added assets for notifications. If absent, the first refresh creates a new baseline.
- `discord_webhook.txt` enables Discord notifications. Do not commit it.

These local files are excluded by `.gitignore`. Deleted Drive files disappear from the page, newly uploaded files are added on the next refresh, and the `Sliced art` branch is intentionally excluded.
