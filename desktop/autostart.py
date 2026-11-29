from __future__ import annotations

from pathlib import Path

AUTOSTART_FILENAME = "habit-analytics.desktop"


def get_autostart_path(config_dir: Path | None = None) -> Path:
    base = config_dir or (Path.home() / ".config")
    return base / "autostart" / AUTOSTART_FILENAME


def is_autostart_enabled(config_dir: Path | None = None) -> bool:
    return get_autostart_path(config_dir).exists()


def set_autostart(enabled: bool, run_script: Path, config_dir: Path | None = None) -> Path:
    """Create or remove the XDG autostart .desktop entry."""
    desktop_file = get_autostart_path(config_dir)
    if enabled:
        desktop_file.parent.mkdir(parents=True, exist_ok=True)
        content = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Habit Analytics\n"
            "Comment=Non-gamified analytical habit & screen time tracker\n"
            f"Exec={run_script} --minimized\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n"
        )
        desktop_file.write_text(content, encoding="utf-8")
    elif desktop_file.exists():
        desktop_file.unlink()
    return desktop_file
