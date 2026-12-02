"use strict";

const FIELDS = ["notify_channel", "notify_to", "notify_from", "smtp_url", "slack_webhook_url", "sync_interval_minutes"];

async function load() {
  const [{ settings }, about] = await Promise.all([api("/api/settings"), api("/api/about")]);
  FIELDS.forEach((key) => {
    form.elements[key].value = settings[key] ?? "";
  });
  $("about").textContent = `jobHunt ${about.version}. Your database is ${about.database}. Deleting that folder removes your profile, contacts and tracker. Nothing is uploaded.`;
  if (about.desktop) $("quit").hidden = false;
}

const form = $("form");
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = {};
  FIELDS.forEach((key) => { body[key] = form.elements[key].value; });
  body.sync_interval_minutes = Number(body.sync_interval_minutes || 0);
  try {
    await api("/api/settings", { method: "PUT", body });
    message($("result"), "good", "Saved. Alerts still only go to you, and only if you chose email or Slack.");
  } catch (error) {
    message($("result"), "bad", error.message);
  }
});

$("quit").addEventListener("click", async () => {
  if (!window.confirm("Quit jobHunt? Your data stays on this computer.")) return;
  try {
    await api("/api/shutdown", { method: "POST", body: {} });
    message($("result"), "good", "jobHunt is closing. You can close this tab.");
  } catch (error) {
    message($("result"), "bad", error.message);
  }
});

load().catch((error) => message($("result"), "bad", error.message));
