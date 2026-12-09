"""Give terminal agent notifications their own app name and icon."""

from pathlib import Path

from kitty.fast_data_types import get_boss
from kitty.notifications import NotificationCommand


ICONS = Path(__file__).parent / "icons"


def main(nc: NotificationCommand) -> bool:
    app = nc.application_name.lower()
    if app not in {"claude", "codex"}:
        window = get_boss().window_id_map.get(nc.channel_id)
        if window is not None:
            for process in window.child.foreground_processes:
                command = process.get("cmdline") or []
                if command:
                    name = Path(command[0]).name.lower()
                    if name in {"claude", "codex"}:
                        app = name
                        break

    if app in {"claude", "codex"}:
        nc.application_name = app.capitalize()
        nc.icon_names = ()
        nc.icon_path = str(ICONS / f"{app}.png")

    return False
