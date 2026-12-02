# Security

jobHunt is a single-user app bound to your own computer. It has no accounts and no telemetry.

- The server listens on `127.0.0.1` unless you change `HOST`.
- Binding to any other address requires `JOBHUNT_TOKEN`. The browser will ask for that password (any username).
- State-changing requests must come from the app's own pages.
- Resumes and LinkedIn files are read in memory and not saved.
- Alert email passwords and Slack webhooks, if you set them, stay in the local SQLite file. Do not commit that file or a backup.

Contacts are other people's personal data. Keep the database file private.

Report a vulnerability privately to the maintainers of the repository you downloaded. Please do not open a public issue for an unfixed security bug.
