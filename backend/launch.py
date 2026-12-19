from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import time
import webbrowser

import uvicorn


def resolve_port(value: str | None) -> int:
    port_text = "8765" if value is None else value.strip()
    if not port_text.isascii() or not port_text.isdecimal() or not 1 <= int(port_text) <= 65535:
        raise ValueError("VIET_VOICE_PORT phải là số nguyên từ 1 đến 65535.")
    return int(port_text)


def main() -> int:
    parser = argparse.ArgumentParser(description="Chạy Viet Voice local; đọc cổng từ VIET_VOICE_PORT.")
    parser.add_argument("--open-browser", action="store_true", help="Mở trình duyệt sau khi Studio sẵn sàng.")
    arguments = parser.parse_args()
    try:
        port = resolve_port(os.environ.get("VIET_VOICE_PORT"))
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind(("127.0.0.1", port))
            listener.listen(128)
        except OSError as error:
            print(f"Không mở được cổng {port}: {error}. Hãy đổi VIET_VOICE_PORT.", file=sys.stderr)
            return 2
        server = uvicorn.Server(uvicorn.Config("backend.app:app", host="127.0.0.1", port=port))
        stopped = threading.Event()

        def open_ready_studio():
            deadline = time.monotonic() + 30
            while not stopped.wait(0.1) and time.monotonic() < deadline:
                if server.started:
                    try:
                        webbrowser.open(f"http://127.0.0.1:{port}/")
                    except Exception as error:
                        print(f"Hãy mở http://127.0.0.1:{port}/: {error}", file=sys.stderr)
                    return

        browser_thread = None
        if arguments.open_browser:
            browser_thread = threading.Thread(target=open_ready_studio, daemon=True)
            browser_thread.start()
        try:
            server.run(sockets=[listener])
        finally:
            stopped.set()
            if browser_thread is not None:
                browser_thread.join(timeout=1)
        return 0 if server.started else 1


if __name__ == "__main__":
    raise SystemExit(main())
