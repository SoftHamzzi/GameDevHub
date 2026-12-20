#!/usr/bin/env python3
"""stdio <-> TCP bridge for the Godot editor's GDScript language server.

The AI tool's LSP client starts language servers as stdio processes; Godot's LSP is a TCP server inside the
running editor (default 127.0.0.1:6005). This bridge connects to that port and copies
bytes both ways. With --root it also rewrites the `rootUri`, `rootPath` and
`workspaceFolders` of the client's first message (`initialize`) to the Godot project
folder, because the AI tool's working directory is the repo root while the editor serves only
its own project (Godot warns that other roots "might not work correctly").

If the editor is not running the bridge exits 1 at once with a message on stderr; the
LSP client then treats the server as unavailable. Only the Lead starts the editor.

Usage (as the command of the harness LSP settings entry):
  python godot_lsp_bridge.py [--host 127.0.0.1] [--port 6005] [--root <godot project dir>]
Python 3.11+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import threading
from pathlib import Path


def read_message(stream) -> bytes | None:
    """Read one LSP message (headers + body) from a binary stream; None at EOF."""
    headers = b""
    while not headers.endswith(b"\r\n\r\n"):
        ch = stream.read(1)
        if not ch:
            return None
        headers += ch
    length = 0
    for line in headers.decode("ascii", "replace").split("\r\n"):
        if line.lower().startswith("content-length:"):
            length = int(line.split(":", 1)[1].strip())
    body = stream.read(length)
    return headers + body


def rewrite_initialize(message: bytes, root: Path) -> bytes:
    head, _, body = message.partition(b"\r\n\r\n")
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return message
    if data.get("method") != "initialize":
        return message
    params = data.setdefault("params", {})
    uri = root.resolve().as_uri()
    params["rootUri"] = uri
    params["rootPath"] = str(root.resolve())
    params["workspaceFolders"] = [{"uri": uri, "name": root.name}]
    new_body = json.dumps(data, separators=(",", ":")).encode("utf-8")
    lines = [l for l in head.decode("ascii").split("\r\n") if not l.lower().startswith("content-length:")]
    lines.insert(0, f"Content-Length: {len(new_body)}")
    return "\r\n".join(lines).encode("ascii") + b"\r\n\r\n" + new_body


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=6005)
    p.add_argument("--root", type=Path, help="Godot project folder (holds project.godot)")
    a = p.parse_args()
    try:
        sock = socket.create_connection((a.host, a.port), timeout=5)
    except OSError as e:
        print(f"godot_lsp_bridge: cannot connect to {a.host}:{a.port} ({e}). "
              "Is the Godot editor open on this project? Only the Lead starts it.", file=sys.stderr)
        return 1
    sock.settimeout(None)
    stdin, stdout = sys.stdin.buffer, sys.stdout.buffer

    def server_to_client() -> None:
        try:
            while chunk := sock.recv(65536):
                stdout.write(chunk)
                stdout.flush()
        except OSError:
            pass
        finally:
            # Editor closed: end the process so the LSP client sees the server exit.
            os._exit(0)

    reader = threading.Thread(target=server_to_client, daemon=True)
    reader.start()
    first = read_message(stdin)
    if first is not None:
        sock.sendall(rewrite_initialize(first, a.root) if a.root else first)
        try:
            while chunk := stdin.read1(65536):
                sock.sendall(chunk)
        except OSError:
            return 1
    try:
        sock.shutdown(socket.SHUT_WR)
    except OSError:
        pass
    # Client closed stdin: let the server's remaining replies through, then the reader exits the process.
    reader.join(timeout=10)
    return 0


if __name__ == "__main__":
    sys.exit(main())
