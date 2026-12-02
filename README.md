# jobHunt

jobHunt watches company career pages for you, ranks open roles against the titles and skills you care about, and keeps your applications and contacts on your own computer.

This is an easy-to-install edition of [jobHunt](https://github.com/xcarolan/jobhunt) by the jobHunt contributors. The original is MIT-licensed and expects Docker plus PostgreSQL. This edition keeps that license, that credit, and the same job-board behavior, and stores everything in one SQLite file. There is no account, no telemetry, and no separate database to install.

## Download and open

When a release is published, open the **Releases** page for this project and download the file for your computer:

| Computer | File | What you open |
| --- | --- | --- |
| Windows | `jobHunt-windows.zip` | `jobHunt.exe` |
| Mac | `jobHunt-macos.zip` | `jobHunt` (the application) |
| Linux | `jobHunt-linux.tar.gz` | `jobHunt` |

Unzip it, then double-click. Your browser opens jobHunt, and a small window stays open so you can open the page again or quit.

The first time you open it, a starter list of companies is added. Press **Check for jobs**. That first check can take a few minutes. After that, jobHunt looks again every 3 hours while it is open.

### Windows says “Windows protected your PC”

These builds are not code-signed, so SmartScreen warns you once.

1. Click **More info**.
2. Click **Run anyway**.

### Mac says the developer cannot be verified

These builds are not signed with an Apple certificate, so Gatekeeper warns you once.

1. Close the warning.
2. Open **System Settings → Privacy & Security**.
3. Scroll to the message about jobHunt and click **Open Anyway**, then **Open**.

You can also Control-click the app, choose **Open**, then **Open** again.

## What it looks like

![Jobs, after a check of Cloudflare, Notion, and Spotify](docs/screenshots/jobs.png)

![Ranked matches, with application stages and a draft intro](docs/screenshots/matches.png)

## First steps

1. **Profile.** Enter your name, the job titles you want, and your skills. Or choose a resume (PDF, Word, or plain text). jobHunt fills in what it can and does not keep the file. Review it before you save.
2. **Companies.** Remove starter companies you do not want. To add one, paste the address of its careers page. jobHunt looks for a Greenhouse, Lever, Ashby, or Workday job board behind that page.
3. **Jobs.** Press **Check for jobs**. New roles are marked, roles that leave a complete feed are marked closed, and a role that comes back is marked as a repost.
4. **My matches.** This is the shortlist, best fit first. Choose a stage (saved, applied, interviewing, and so on) to track an application. The percentage is a sorting aid from shared words, not a judgment of you. Open the original posting before you apply.
5. **Contacts.** Add someone you already know, or import the `Connections.csv` file from LinkedIn (Settings → Data privacy → Get a copy of your data, then the connections file). Only people at companies you track are kept. **Draft intro** copies a note for you to edit and send. jobHunt never emails or messages anyone.

## Alerts

Settings can send *you* an email or a Slack message when a new role matches, after the first check of that company. The first check is only a baseline. Leave alerts on “Keep them in the app log” if you do not want that. A webhook or mail password is stored only in your local database.

## Where your data lives

- **Windows:** `C:\Users\YourName\AppData\Roaming\jobHunt\`
- **Mac:** `Macintosh HD → Users → YourName → Library → Application Support → jobHunt`  
  (In Finder, hold Option and choose Go → Library if Library is hidden.)
- **Linux:** `Home → .local → share → jobhunt`

`jobhunt.sqlite` is the whole search: profile, companies, roles, applications, and contacts. Copy that file to make a backup. `jobhunt.log` is the log. Uploaded resumes and LinkedIn files are read and not stored.

The app accepts connections only from your own computer (`127.0.0.1`).

## Quit and uninstall

Quit from the small jobHunt window, or from **Settings → Quit jobHunt** in the browser. Closing the browser tab leaves the app running.

To uninstall, quit, then delete the downloaded app. To erase your data as well, delete the folder above.

## Limits

- Salary, remote, and tags are guessed from the job text and can be wrong.
- Matching does not filter by city or pay. Use the filters on the Jobs page.
- A feed that comes back much smaller than last time is treated as incomplete, and nothing is marked closed. Large Workday boards are capped and never mark roles closed.
- Those job feeds belong to their companies. They can change or go away. Be polite: the app checks every few hours, not every minute.

## For developers

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
jobhunt init-db
jobhunt seed
jobhunt desktop
```

`JOBHUNT_NO_WINDOW=1 jobhunt desktop` serves the app without the small window. `jobhunt serve` does the same and does not open a browser. Tests and lint:

```bash
pytest
ruff check src tests
```

Useful commands are the same ideas as the original: `jobhunt sync`, `jobhunt matches`, `jobhunt boards`, `jobhunt import-linkedin`, `jobhunt parse-resume`. Run `jobhunt --help`.

Optional environment variables (the Settings page is the normal way to change alerts):

| Variable | Meaning |
| --- | --- |
| `JOBHUNT_DATA_DIR` | Folder for the database and log |
| `JOBHUNT_DB` | Exact path of the SQLite file |
| `SYNC_INTERVAL_MINUTES` | Re-check interval while the app is open. `0` checks only when you ask. The desktop app defaults to 180. |
| `HOST` | Defaults to `127.0.0.1`. Listening on another address requires `JOBHUNT_TOKEN`. |
| `JOBHUNT_TOKEN` | Password (any username) if you bind beyond this computer |

To build a double-clickable app on the computer you are using:

```bash
pip install -e ".[package]"
python scripts/build_app.py
```

Windows and Mac builds cannot be produced on Linux. The **Build desktop apps** GitHub Actions workflow builds all three when you push a tag such as `v1.0.0`, and attaches the zip files to the GitHub release. Those builds are unsigned.

## Credit and license

Copyright (c) 2026 jobHunt contributors.

Derived from [jobHunt](https://github.com/xcarolan/jobhunt) by the jobHunt contributors, used under the MIT License. The copyright notice and permission notice are in [LICENSE](LICENSE). See also [NOTICE](NOTICE).
