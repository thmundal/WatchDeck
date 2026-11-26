"""Entry point for the packaged Windows app.

Starts the FastAPI server, opens the browser, and keeps a small tray icon so the
app can be reopened or quit without a console window. Flags --no-tray and
--no-browser are used by the packaged-app smoke test in CI.
"""

from __future__ import annotations

import logging
import os
import sys
import threading
import time
import webbrowser
from urllib.error import URLError
from urllib.request import urlopen

import uvicorn

from app.config import DATA_DIR, get_settings
from app.main import app

LOG = logging.getLogger("watchdeck.launcher")


def _browser_url(cfg) -> str:
    host = cfg.host
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    return f"http://{host}:{cfg.port}/"


def _already_running(url: str) -> bool:
    try:
        with urlopen(url + "api/health", timeout=1) as response:
            return response.status == 200
    except (URLError, OSError, ValueError):
        return False


def _wait_until_ready(url: str, server, timeout: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and not server.should_exit:
        if _already_running(url):
            return True
        time.sleep(0.25)
    return False


def _run_tray(server, server_thread: threading.Thread, url: str) -> bool:
    """Run the tray icon on the main thread. False if tray support is absent."""
    try:
        from PIL import Image, ImageDraw
        import pystray
    except ImportError:
        LOG.warning("Tray dependencies unavailable; running without a tray icon")
        return False

    image = Image.new("RGBA", (64, 64), (37, 99, 235, 255))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4, 4, 60, 60), radius=12, fill=(37, 99, 235, 255))
    draw.line(
        [(14, 20), (22, 45), (32, 28), (42, 45), (50, 20)],
        fill=(255, 255, 255, 255),
        width=5,
        joint="curve",
    )

    def open_app(icon, item):
        webbrowser.open(url)

    def quit_app(icon, item):
        server.should_exit = True
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("Open watchdeck", open_app),
        pystray.MenuItem("Quit watchdeck", quit_app),
    )
    icon = pystray.Icon("watchdeck", image, "watchdeck", menu)

    def watch_server():
        while server_thread.is_alive() and not server.should_exit:
            time.sleep(0.5)
        icon.stop()

    threading.Thread(target=watch_server, name="watchdeck-watch", daemon=True).start()
    icon.run()
    return True


def main() -> None:
    cfg = get_settings()
    logging.basicConfig(
        filename=DATA_DIR / "watchdeck.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    url = _browser_url(cfg)
    no_tray = "--no-tray" in sys.argv or os.environ.get("WATCHDECK_NO_TRAY") == "1"
    no_browser = (
        "--no-browser" in sys.argv
        or os.environ.get("WATCHDECK_NO_BROWSER") == "1"
        or no_tray
    )

    if _already_running(url):
        LOG.info("watchdeck is already running at %s", url)
        if not no_browser:
            webbrowser.open(url)
        return

    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host=cfg.host,
            port=cfg.port,
            log_config=None,
            access_log=False,
        )
    )

    if no_tray:
        server.run()
        return

    server_thread = threading.Thread(
        target=server.run, name="watchdeck-server", daemon=True
    )
    server_thread.start()

    if _wait_until_ready(url, server):
        LOG.info("watchdeck ready at %s", url)
        if not no_browser:
            webbrowser.open(url)
    else:
        LOG.warning("watchdeck did not become ready within the startup window")

    if not _run_tray(server, server_thread, url):
        server_thread.join()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        LOG.exception("watchdeck failed to start")
        raise
