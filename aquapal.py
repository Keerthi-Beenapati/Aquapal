"""AquaPal - desktop hydration companion."""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QPoint, pyqtProperty
from PyQt6.QtGui import QPixmap, QFont, QPainter, QTransform
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QFrame
)

APP_NAME = "AquaPal"
WALK_STEPS = 10                  # Exactly ten short forward steps per reminder
STEP_PIXELS = 22                 # Length of each visual step on the desktop
STEP_INTERVAL_MS = 220
RESPONSE_SECONDS = 10
REACTION_MILLISECONDS = 2600
SNOOZE_MILLISECONDS = 10 * 60 * 1000


def resource_path(filename: str) -> str:
    """Resolve assets both in source runs and PyInstaller bundles."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return str(base / filename)


class BowingAvatar(QLabel):
    """Draw the character with a small animated forward bow."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = QPixmap()
        self._angle = 0.0
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(300, 315)

    def set_avatar(self, pixmap: QPixmap):
        self._pixmap = pixmap.scaled(
            300, 315, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.update()

    def get_angle(self):
        return self._angle

    def set_angle(self, angle):
        self._angle = float(angle)
        self.update()

    bowAngle = pyqtProperty(float, fget=get_angle, fset=set_angle)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self._pixmap.isNull():
            painter.translate(self.width() / 2, self.height() / 2)
            painter.rotate(self._angle)
            painter.drawPixmap(
                int(-self._pixmap.width() / 2),
                int(-self._pixmap.height() / 2), self._pixmap
            )
        else:
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "AquaPal")


class AquaPalSettings(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AquaPal | Hydration companion")
        self.setMinimumSize(430, 330)
        self.setStyleSheet(STYLE)
        self.reminder_timer = QTimer(self)
        self.reminder_timer.setSingleShot(True)
        self.reminder_timer.timeout.connect(self.show_reminder)
        self.popup = None
        self.drink_count = 0
        self.init_ui()

    def init_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(15)

        eyebrow = QLabel("YOUR DAILY HYDRATION COMPANION")
        eyebrow.setObjectName("eyebrow")
        layout.addWidget(eyebrow)

        title = QLabel("Meet AquaPal 💧")
        title.setObjectName("title")
        layout.addWidget(title)

        description = QLabel(
            "A friendly reminder to pause, take a sip, and look after yourself. "
            "Your AquaPal takes ten little steps toward you before checking in."
        )
        description.setObjectName("description")
        description.setWordWrap(True)
        layout.addWidget(description)

        card = QFrame()
        card.setObjectName("settingsCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(10)
        interval_label = QLabel("REMINDER FREQUENCY")
        interval_label.setObjectName("eyebrow")
        card_layout.addWidget(interval_label)

        self.interval_dropdown = QComboBox()
        self.interval_dropdown.addItem("Every 10 seconds · Test mode", 10_000)
        self.interval_dropdown.addItem("Every 30 minutes", 30 * 60 * 1000)
        self.interval_dropdown.addItem("Every 1 hour", 60 * 60 * 1000)
        self.interval_dropdown.setCurrentIndex(1)
        card_layout.addWidget(self.interval_dropdown)
        layout.addWidget(card)

        self.status_label = QLabel("Ready when you are.")
        self.status_label.setObjectName("status")
        layout.addWidget(self.status_label)

        buttons = QHBoxLayout()
        self.start_btn = QPushButton("Start AquaPal")
        self.start_btn.setObjectName("primaryButton")
        self.start_btn.clicked.connect(self.start_timer)
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("secondaryButton")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_reminders)
        buttons.addWidget(self.start_btn)
        buttons.addWidget(self.stop_btn)
        layout.addLayout(buttons)

        self.stats_label = QLabel("Water check-ins completed: 0")
        self.stats_label.setObjectName("footnote")
        layout.addWidget(self.stats_label)

    def start_timer(self):
        interval = int(self.interval_dropdown.currentData())
        self.reminder_timer.start(interval)
        self.status_label.setText("AquaPal is in the background. Stay hydrated! ✨")
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.hide()

    def stop_reminders(self):
        self.reminder_timer.stop()
        if self.popup:
            self.popup._finishing = True
            self.popup.close()
            self.popup = None
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.status_label.setText("Reminders paused.")
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def show_reminder(self):
        if self.popup:
            self.popup.close()
        self.popup = AquaPalToast(self)
        self.popup.show()
        self.popup.begin_walk()

    def schedule_next(self, milliseconds=None):
        interval = milliseconds if milliseconds is not None else int(self.interval_dropdown.currentData())
        self.reminder_timer.start(interval)

    def drank_water(self):
        self.drink_count += 1
        self.stats_label.setText(f"Water check-ins completed: {self.drink_count}")
        self.status_label.setText("Lovely! One more step towards staying hydrated. 💗")
        self.schedule_next()

    def closeEvent(self, event):
        self.reminder_timer.stop()
        event.accept()


class AquaPalToast(QWidget):
    def __init__(self, settings_window: AquaPalSettings):
        super().__init__(None)
        self.settings_window = settings_window
        self.steps_taken = 0
        self.response_remaining = RESPONSE_SECONDS
        self._finishing = False
        self._reaction_active = False
        self.walk_timer = QTimer(self)
        self.walk_timer.setInterval(STEP_INTERVAL_MS)
        self.walk_timer.timeout.connect(self.walk_step)
        self.response_timer = QTimer(self)
        self.response_timer.setInterval(1000)
        self.response_timer.timeout.connect(self.response_tick)
        self.reaction_timer = QTimer(self)
        self.reaction_timer.setSingleShot(True)
        self.reaction_timer.timeout.connect(self.finish_reaction)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(390, 500)
        self.build_ui()

    def build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)
        panel = QFrame()
        panel.setObjectName("toastPanel")
        outer.addWidget(panel)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(9)

        self.avatar = BowingAvatar()
        self.avatar.set_avatar(QPixmap(resource_path("aquapal_woman.png")))
        layout.addWidget(self.avatar, alignment=Qt.AlignmentFlag.AlignCenter)

        self.expression = QLabel("")
        self.expression.setObjectName("expression")
        self.expression.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.expression.setFixedHeight(34)
        layout.addWidget(self.expression)

        self.message = QLabel("TIME TO HYDRATE! 💧")
        self.message.setObjectName("toastMessage")
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)

        actions = QHBoxLayout()
        self.drank_btn = QPushButton("💧  Drink It")
        self.drank_btn.setObjectName("drinkButton")
        self.snooze_btn = QPushButton("Snooze · 10 Min")
        self.snooze_btn.setObjectName("snoozeButton")
        self.drank_btn.setEnabled(False)
        self.snooze_btn.setEnabled(False)
        self.drank_btn.clicked.connect(self.action_drank)
        self.snooze_btn.clicked.connect(self.action_snooze)
        actions.addWidget(self.drank_btn)
        actions.addWidget(self.snooze_btn)
        layout.addLayout(actions)

    def begin_walk(self):
        screen = QApplication.primaryScreen().availableGeometry()
        self.screen_left = screen.left()
        self.screen_y = max(screen.top(), screen.bottom() - self.height() - 18)
        self.current_x = self.screen_left
        self.move(self.current_x, self.screen_y)
        self.show()
        self.steps_taken = 0
        self.walk_timer.start()

    def walk_step(self):
        if self.steps_taken >= WALK_STEPS:
            self.walk_timer.stop()
            self.arrived()
            return
        self.steps_taken += 1
        max_x = QApplication.primaryScreen().availableGeometry().right() - self.width()
        self.current_x = min(self.current_x + STEP_PIXELS, max_x)
        self.move(self.current_x, self.screen_y)
        if self.steps_taken == WALK_STEPS:
            self.walk_timer.stop()
            self.arrived()

    def arrived(self):
        self.message.setText("TIME TO HYDRATE! 💧")
        self.drank_btn.setEnabled(True)
        self.snooze_btn.setEnabled(True)
        self.response_timer.start()

    def response_tick(self):
        self.response_remaining -= 1
        if self.response_remaining <= 0:
            self.response_timer.stop()
            self.action_snooze(auto=True)

    def action_drank(self):
        if self._reaction_active:
            return
        self._reaction_active = True
        self.response_timer.stop()
        self.drank_btn.setEnabled(False)
        self.snooze_btn.setEnabled(False)
        self.expression.setText("😊  💗")
        self.message.setText("Well done, my girl! Keep it up!")
        self.message.setObjectName("successMessage")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.bow_animation = QPropertyAnimation(self.avatar, b"bowAngle", self)
        self.bow_animation.setDuration(650)
        self.bow_animation.setStartValue(0.0)
        self.bow_animation.setKeyValueAt(0.55, 13.0)
        self.bow_animation.setEndValue(0.0)
        self.bow_animation.start()
        self.settings_window.drank_water()
        self.reaction_timer.start(REACTION_MILLISECONDS)

    def action_snooze(self, auto=False):
        if self._reaction_active:
            return
        self._reaction_active = True
        self.response_timer.stop()
        self.drank_btn.setEnabled(False)
        self.snooze_btn.setEnabled(False)
        self.expression.setText("😔  💧")
        self.message.setText(
            "Okay, I'll remind you after 10 minutes. Don't forget to drink your water!"
        )
        self.message.setObjectName("snoozeMessage")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.settings_window.status_label.setText(
            "AquaPal will remind you again in 10 minutes."
        )
        self.settings_window.schedule_next(SNOOZE_MILLISECONDS)
        self.reaction_timer.start(REACTION_MILLISECONDS)

    def finish_reaction(self):
        self._finishing = True
        self.close()
        self.settings_window.popup = None

    def closeEvent(self, event):
        self.walk_timer.stop()
        self.response_timer.stop()
        self.reaction_timer.stop()
        if not self._finishing and not self._reaction_active:
            self.settings_window.popup = None
            self.settings_window.status_label.setText("Reminder dismissed. I'll check back in 10 minutes.")
            self.settings_window.schedule_next(SNOOZE_MILLISECONDS)
        event.accept()


STYLE = """
QMainWindow, QWidget { background: #fff9f7; color: #282326; font-family: 'Segoe UI', Arial; }
QLabel#eyebrow { color: #b56e7e; font-size: 10px; font-weight: 800; letter-spacing: 2px; }
QLabel#title { color: #30252a; font-size: 28px; font-weight: 800; }
QLabel#description { color: #756970; font-size: 13px; }
QFrame#settingsCard { background: #ffffff; border: 1px solid #f0dce1; border-radius: 16px; }
QComboBox { background: #fff7f8; border: 1px solid #e9cbd3; border-radius: 9px; padding: 10px; color: #34282d; }
QLabel#status { color: #9b6371; font-size: 12px; }
QPushButton { border: 0; border-radius: 10px; padding: 12px 16px; font-weight: 700; }
QPushButton#primaryButton { background: #d9869b; color: white; }
QPushButton#primaryButton:hover { background: #c96e88; }
QPushButton#secondaryButton { background: #f3e8eb; color: #76515d; }
QPushButton:disabled { background: #eadfe2; color: #a99ca0; }
QLabel#footnote { color: #9c8d92; font-size: 11px; }
QFrame#toastPanel { background: #fff9f7; border: 2px solid #e9a9b8; border-radius: 24px; }
QLabel#expression { font-size: 27px; }
QLabel#toastMessage { color: #8f3f59; background: #ffe5ec; border: 1px solid #f3bdcb; border-radius: 14px; padding: 12px 10px; font-size: 18px; font-weight: 900; }
QLabel#successMessage { color: #246b49; background: #e4f7eb; border: 1px solid #b7e4c8; border-radius: 14px; padding: 12px 10px; font-size: 17px; font-weight: 900; }
QLabel#snoozeMessage { color: #76515d; background: #f4e9ed; border: 1px solid #e4cbd3; border-radius: 14px; padding: 12px 10px; font-size: 16px; font-weight: 800; }
QPushButton#drinkButton { background: #c95f7d; color: white; font-size: 14px; padding: 15px 12px; }
QPushButton#drinkButton:hover { background: #b9677d; }
QPushButton#snoozeButton { background: #f4dce3; color: #784454; font-size: 14px; padding: 15px 12px; }
QPushButton#snoozeButton:hover { background: #e8d4db; }
"""


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = AquaPalSettings()
    window.show()
    sys.exit(app.exec())
