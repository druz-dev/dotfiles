#!/usr/bin/env bash
# Toggle the quick-settings panel; starts the resident daemon on first use.
pkill -USR1 -f '^python3 .*quicksettings/qs.py' && exit 0
setsid -f python3 ~/.config/waybar/quicksettings/qs.py --show >/dev/null 2>&1
