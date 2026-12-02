"""Open jobHunt on this computer: local database, local web page, no installer stack.

Double-clicking the packaged app runs this module. It listens only on 127.0.0.1.
"""

from __future__ import annotations

import logging
import os
import socket
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_until_up(url: str, timeout: float = 20.0) -> bool:
    import urllib.error
    import urllib.request

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=0.5) as resp:  # noqa: S310
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.15)
    return False


def _open_control_window(url: str, server) -> bool:
    """A small window with Open and Quit. Returns False when no window can be shown."""
    try:
        import tkinter as tk

        root = tk.Tk()
    except Exception:
        logging.getLogger("jobhunt.desktop").warning("No window toolkit; use Settings to quit")
        return False

    root.title("jobHunt")
    root.geometry("440x240")
    root.minsize(360, 200)
    frame = tk.Frame(root, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Label(frame, text="jobHunt is running", font=("Georgia", 18)).pack(anchor="w")
    tk.Label(
        frame,
        text="Your job search stays on this computer.\n"
        "The app is open in your browser. You can close that tab\n"
        "and open it again from here.",
        justify="left",
    ).pack(anchor="w", pady=(10, 16))

    buttons = tk.Frame(frame)
    buttons.pack(anchor="w")

    def open_browser() -> None:
        webbrowser.open(url)

    def quit_app() -> None:
        server.should_exit = True
        root.destroy()

    tk.Button(buttons, text="Open jobHunt", command=open_browser).pack(side="left")
    tk.Button(buttons, text="Quit", command=quit_app).pack(side="left", padx=(8, 0))
    root.protocol("WM_DELETE_WINDOW", quit_app)
    root.mainloop()
    return True


def _main() -> int:
    os.environ.setdefault("JOBHUNT_DESKTOP", "1")
    os.environ.setdefault("HOST", "127.0.0.1")
    os.environ.setdefault("SYNC_INTERVAL_MINUTES", "180")

    from jobhunt.config import data_dir, get_config
    from jobhunt.db import connection, init_db
    from jobhunt.seed import seed_boards
    from jobhunt.server import app, set_server
    from jobhunt.settings_store import load_settings

    log_path = data_dir() / "jobhunt.log"
    handlers: list[logging.Handler] = [logging.FileHandler(log_path, encoding="utf-8")]
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )
    log = logging.getLogger("jobhunt.desktop")

    init_db()
    with connection() as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM target_companies").fetchone()["n"]
        if count == 0:
            added = seed_boards(conn)
            log.info("Added %d starter companies", added)

    cfg = get_config()
    load_settings(cfg)
    if os.environ.get("PORT", "").strip() == "":
        cfg.port = _free_port()
    cfg.host = "127.0.0.1"
    cfg.public_base_url = f"http://127.0.0.1:{cfg.port}"

    import uvicorn

    config = uvicorn.Config(app, host=cfg.host, port=cfg.port, log_level="info")
    server = uvicorn.Server(config)
    set_server(server)
    url = cfg.public_base_url + "/"
    log.info("jobHunt at %s — data in %s", url, Path(cfg.database_path).parent)

    if os.environ.get("JOBHUNT_NO_WINDOW") == "1":
        if os.environ.get("JOBHUNT_OPEN_BROWSER") == "1":

            def _open_when_ready() -> None:
                if _wait_until_up(cfg.public_base_url + "/api/health"):
                    webbrowser.open(url)

            threading.Thread(target=_open_when_ready, daemon=True).start()
        server.run()
        return 0

    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    if _wait_until_up(cfg.public_base_url + "/api/health"):
        webbrowser.open(url)
    else:
        log.error("jobHunt did not start. See %s", log_path)
    showed = _open_control_window(url, server)
    if not showed:
        # Keep the process alive until Settings → Quit, or Ctrl+C.
        try:
            thread.join()
        except KeyboardInterrupt:
            server.should_exit = True
        return 0
    server.should_exit = True
    thread.join(timeout=5)
    return 0


def main() -> int:
    try:
        return _main()
    except Exception:
        path = Path.home() / "jobhunt-startup-error.log"
        path.write_text(traceback.format_exc(), encoding="utf-8")
        return 1


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    raise SystemExit(main())
