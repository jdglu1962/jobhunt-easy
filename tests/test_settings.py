from jobhunt.config import get_config


def test_settings_roundtrip_and_quit_is_desktop_only(db, client):
    saved = client.put(
        "/api/settings",
        json={
            "notify_channel": "slack",
            "slack_webhook_url": "https://hooks.slack.com/services/T/B/x",
            "smtp_url": "",
            "notify_from": "jobhunt@localhost",
            "notify_to": "me@example.test",
            "sync_interval_minutes": 30,
        },
    )
    assert saved.status_code == 200
    body = client.get("/api/settings").json()["settings"]
    assert body["notify_channel"] == "slack"
    assert body["sync_interval_minutes"] == 30
    assert get_config().notify_to == "me@example.test"
    row = db.execute("SELECT value FROM settings WHERE key = 'notify_to'").fetchone()
    assert row["value"] == "me@example.test"

    refused = client.put("/api/settings", json={"smtp_url": "http://example.test"})
    assert refused.status_code == 400
    assert client.post("/api/shutdown").status_code == 403


def test_about_names_the_local_database(client):
    about = client.get("/api/about").json()
    assert about["database"].endswith("test.sqlite")
    assert about["license"] == "MIT"
    assert "github.com/xcarolan/jobhunt" in about["original_project"]
    assert about["desktop"] is False
