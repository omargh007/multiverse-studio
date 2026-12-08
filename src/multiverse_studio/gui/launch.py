"""Start the app on this computer only.

``multiverse-studio``, ``python -m multiverse_studio`` and the Windows ``.exe`` call
:func:`run_window`: Streamlit's local server starts in the background on
``localhost`` (never on the network) and the app opens in its own window, like any
desktop program. Without pywebview (``pip install multiverse-studio[desktop]``) it
opens in the browser instead.

:func:`run` starts the server itself: usage statistics off, the design tokens as
Streamlit's light and dark themes. Command-line options go to Streamlit and keep the
browser, for example ``multiverse-studio --server.port 8600``.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from .theme import FONT_STACK, streamlit_theme_flags, tokens

APP = Path(__file__).with_name("app.py")
FROZEN = getattr(sys, "frozen", False)  # running from the PyInstaller .exe


def streamlit_args(extra: list[str] | None = None) -> list[str]:
    """The full ``streamlit run`` command line (without the program name)."""
    return [
        "run",
        str(APP),
        "--server.address=localhost",
        "--browser.serverAddress=localhost",
        "--browser.gatherUsageStats=false",
        "--server.fileWatcherType=none",
        "--server.runOnSave=false",
        "--server.maxUploadSize=500",
        "--client.toolbarMode=minimal",
        "--client.showErrorDetails=true",
        # Streamlit takes a bundled copy for its own source tree and would skip the web page
        *(["--global.developmentMode=false"] if FROZEN else []),
        *streamlit_theme_flags(),
        *(extra or []),
    ]


def server_command(port: int) -> list[str]:
    """How the window starts the server: this program again, with no browser."""
    me = [sys.executable] if FROZEN else [sys.executable, "-m", "multiverse_studio"]
    return [*me, "--server.headless=true", f"--server.port={port}"]


def run(extra: list[str] | None = None) -> None:
    from streamlit.web import cli as stcli

    if sys.stdout is None:  # the .exe has no console to print to
        sys.stdout = sys.stderr = open(os.devnull, "w")  # noqa: SIM115
    sys.argv = ["streamlit", *streamlit_args(extra if extra is not None else sys.argv[1:])]
    sys.exit(stcli.main())


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("localhost", 0))
        return s.getsockname()[1]


def _wait_for(server: subprocess.Popen, url: str, window, timeout: float = 120) -> None:
    """Show the app once the server answers, or say why it didn't."""
    end = time.monotonic() + timeout
    while time.monotonic() < end and server.poll() is None:
        try:
            with urllib.request.urlopen(f"{url}/_stcore/health", timeout=2):
                window.load_url(url)
                return
        except OSError:
            time.sleep(0.3)
    window.load_html(
        PAGE.format(text="Multiverse Studio could not start. Close this window and try again.")
    )


_T = tokens()
# shown in the window while the server starts; doubled braces survive .format
PAGE = (
    f"<body style='font-family:{FONT_STACK.replace(chr(34), '')};display:grid;place-items:center;"
    f"height:90vh;margin:0;background:{_T['bg']};color:{_T['text']}'>"
    "<p style='font-size:18px'>{text}</p></body>"
)


def run_window() -> None:
    try:
        import webview
    except ImportError:
        run([])
        return
    port = _free_port()
    url = f"http://localhost:{port}"
    no_console = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    server = subprocess.Popen(server_command(port), creationflags=no_console)
    try:
        webview.settings["ALLOW_DOWNLOADS"] = True  # the report, script and saved analysis
        window = webview.create_window(
            "Multiverse Studio",
            html=PAGE.format(text="Starting Multiverse Studio…"),
            width=1440,
            height=900,
            min_size=(900, 600),
            maximized=True,
        )
        webview.start(_wait_for, (server, url, window))
    finally:
        server.terminate()
