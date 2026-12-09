# -*- coding: utf-8 -*-
"""
Desktop Application Launcher (pywebview + embedded Flask server)
Packages Taiwan Wang Lai Biotech Enterprise Platform as a native Windows/macOS desktop app.
"""
import socket
import threading
import time

import webview

from app import app


def _find_free_port(preferred: int = 5088) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _start_server(port: int):
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)


def main():
    port = _find_free_port()
    server_thread = threading.Thread(target=_start_server, args=(port,), daemon=True)
    server_thread.start()
    time.sleep(0.8)

    webview.create_window(
        title="台灣旺萊生技股份有限公司 — 企業官網暨智慧詢價平台",
        url=f"http://127.0.0.1:{port}/",
        width=1360,
        height=880,
        min_size=(1024, 680),
        resizable=True,
    )
    webview.start()


if __name__ == "__main__":
    main()
