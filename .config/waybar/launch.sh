#!/usr/bin/env bash
# Run waybar behind hypr-ipc-shim so workspace clicks work with Hyprland's Lua dispatcher.
set -u
sig=$HYPRLAND_INSTANCE_SIGNATURE
base=$XDG_RUNTIME_DIR/hypr
shim_sig=$sig-waybar

pkill -x waybar
pkill -f '^python3 .*hypr-ipc-shim'
python3 ~/.config/waybar/hypr-ipc-shim.py "$base/$sig" "$base/$shim_sig" &
shim=$!
for _ in $(seq 50); do [ -S "$base/$shim_sig/.socket.sock" ] && break; sleep 0.1; done

HYPRLAND_INSTANCE_SIGNATURE=$shim_sig waybar "$@"
kill $shim 2>/dev/null
