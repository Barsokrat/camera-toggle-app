#!/usr/bin/env python3
"""
Camera Toggle - menu bar приложение для быстрого управления камерой
"""

import rumps
import sqlite3
import subprocess
import time
from pathlib import Path

# Список приложений для управления
APPS = [
    "us.zoom.xos",              # Zoom
    "com.microsoft.teams2",     # Microsoft Teams
    "com.google.Chrome",        # Chrome
    "com.tinyspeck.slackmacgap", # Slack
    "com.brave.Browser",        # Brave
    "org.mozilla.firefox",      # Firefox
    "com.skype.skype",          # Skype
    "com.webex.meetingmanager", # WebEx
    "com.apple.PhotoBooth",     # Photo Booth
]

TCC_DB = Path.home() / "Library/Application Support/com.apple.TCC/TCC.db"
LOCK_FILE = Path.home() / ".camera_toggle_lock"


class CameraToggleApp(rumps.App):
    def __init__(self):
        super(CameraToggleApp, self).__init__("Camera Toggle", "❓")
        self.menu = ["Toggle Camera", None, "Quit"]
        self.update_icon()

    def update_icon(self):
        """Обновляет иконку в menu bar"""
        status = self.get_camera_status()
        if status == "loading":
            self.title = "⏳"
        elif status == 2:
            self.title = "📹"
        elif status == 0:
            self.title = "🚫"
        else:
            self.title = "❓"

    def get_camera_status(self):
        """Проверяет статус доступа к камере"""
        if LOCK_FILE.exists():
            return "loading"

        try:
            conn = sqlite3.connect(str(TCC_DB))
            cursor = conn.cursor()
            cursor.execute(
                "SELECT auth_value FROM access WHERE service = 'kTCCServiceCamera' AND client = ? LIMIT 1",
                (APPS[0],)
            )
            result = cursor.fetchone()
            conn.close()
            return result[0] if result else None
        except:
            return None

    def kill_camera_process(self):
        """Убивает процесс камеры для мгновенного отключения"""
        sudo_processes = ["appleh13camerad", "cameracaptured"]
        regular_processes = ["VDCAssistant", "AppleCameraAssistant"]

        for process in sudo_processes:
            try:
                subprocess.run(["sudo", "killall", process],
                              stderr=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL)
            except:
                pass

        for process in regular_processes:
            try:
                subprocess.run(["killall", process],
                              stderr=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL)
            except:
                pass

    def restart_apps(self):
        """Перезапускает приложения для обновления разрешений"""
        app_mapping = {
            "us.zoom.xos": "zoom.us",
            "com.microsoft.teams2": "Microsoft Teams",
            "com.google.Chrome": "Google Chrome",
            "com.tinyspeck.slackmacgap": "Slack",
            "com.brave.Browser": "Brave Browser",
            "org.mozilla.firefox": "Firefox",
            "com.skype.skype": "Skype",
            "com.webex.meetingmanager": "Cisco Webex Meetings",
            "com.apple.PhotoBooth": "Photo Booth",
        }

        for bundle_id, app_name in app_mapping.items():
            try:
                result = subprocess.run(
                    ["pgrep", "-x", app_name],
                    capture_output=True,
                    text=True
                )

                if result.returncode == 0:
                    pids = result.stdout.strip().split('\n')

                    subprocess.run([
                        "osascript", "-e",
                        f'tell application "{app_name}" to quit'
                    ], stderr=subprocess.DEVNULL, timeout=5)

                    time.sleep(1)

                    check = subprocess.run(
                        ["pgrep", "-x", app_name],
                        capture_output=True
                    )

                    if check.returncode == 0:
                        for pid in pids:
                            subprocess.run(["kill", "-9", pid], stderr=subprocess.DEVNULL)
                        time.sleep(1)

                    subprocess.run(
                        ["open", "-a", app_name],
                        stderr=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL
                    )
            except:
                pass

    def toggle_camera_action(self, _=None):
        """Выполняет переключение камеры"""
        current_status = self.get_camera_status()
        LOCK_FILE.touch()
        self.update_icon()

        new_value = 0 if current_status == 2 else 2

        try:
            conn = sqlite3.connect(str(TCC_DB))
            cursor = conn.cursor()

            for app in APPS:
                cursor.execute(
                    "SELECT * FROM access WHERE service = 'kTCCServiceCamera' AND client = ?",
                    (app,)
                )

                if cursor.fetchone():
                    cursor.execute(
                        "UPDATE access SET auth_value = ? WHERE service = 'kTCCServiceCamera' AND client = ?",
                        (new_value, app)
                    )

            conn.commit()
            conn.close()

            if new_value == 0:
                self.kill_camera_process()
            else:
                self.restart_apps()

        except Exception as e:
            rumps.notification(
                "Camera Toggle Error",
                "Failed to toggle camera",
                str(e)
            )

        if LOCK_FILE.exists():
            LOCK_FILE.unlink()

        self.update_icon()

        status_text = "enabled" if new_value == 2 else "disabled"
        icon = "📹" if new_value == 2 else "🚫"
        rumps.notification(
            f"{icon} Camera Toggle",
            f"Camera {status_text}",
            "Camera access updated for video apps"
        )

    @rumps.clicked("Toggle Camera")
    def toggle_camera(self, _):
        """Menu item для переключения камеры"""
        # Вызываем напрямую (rumps уже не блокирует UI)
        self.toggle_camera_action()

    @rumps.timer(5)
    def update_status(self, _):
        """Обновляет иконку каждые 5 секунд"""
        self.update_icon()


if __name__ == "__main__":
    app = CameraToggleApp()
    app.run()
