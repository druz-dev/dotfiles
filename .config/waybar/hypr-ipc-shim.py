#!/usr/bin/env python3
# Proxies Hyprland's request socket for waybar, rewriting legacy dispatches to the 0.57 Lua form.
import asyncio
import os
import re
import sys

real_dir, shim_dir = sys.argv[1], sys.argv[2]
REAL = os.path.join(real_dir, ".socket.sock")
SHIM = os.path.join(shim_dir, ".socket.sock")

RULES = [
    (re.compile(r"^((?:\[?[\w-]*\]?)?/)?dispatch (?:workspace|focusworkspaceoncurrentmonitor) (.+)$"),
     lambda m: f"{m[1] or ''}dispatch hl.dsp.focus({{workspace={lua_str(m[2])}}})"),
    (re.compile(r"^((?:\[?[\w-]*\]?)?/)?dispatch togglespecialworkspace ?(.*)$"),
     lambda m: f"{m[1] or ''}dispatch hl.dsp.workspace.toggle_special({lua_str(m[2].removeprefix('special:') or 'special')})"),
]


def lua_str(s):
    return '"' + s.strip().replace("\\", "\\\\").replace('"', '\\"') + '"'


def rewrite(req):
    for rx, fn in RULES:
        m = rx.match(req)
        if m:
            return fn(m)
    return req


async def handle(reader, writer):
    try:
        req = (await reader.read(65536)).decode()
        out_r, out_w = await asyncio.open_unix_connection(REAL)
        out_w.write(rewrite(req).encode())
        await out_w.drain()
        while chunk := await out_r.read(65536):
            writer.write(chunk)
        await writer.drain()
        out_w.close()
    except Exception as e:
        print(f"hypr-ipc-shim: {e}", file=sys.stderr)
    finally:
        writer.close()


async def main():
    os.makedirs(shim_dir, exist_ok=True)
    known = {".socket2.sock", ".hyprsunset.sock", ".hyprpaper.sock", "hyprland.lock", "hyprland.log"}
    for name in (known | set(os.listdir(real_dir))) - {".socket.sock"}:
        link = os.path.join(shim_dir, name)
        if not os.path.lexists(link):
            os.symlink(os.path.join(real_dir, name), link)
    if os.path.exists(SHIM):
        os.unlink(SHIM)
    server = await asyncio.start_unix_server(handle, SHIM)
    async with server:
        await server.serve_forever()


asyncio.run(main())
