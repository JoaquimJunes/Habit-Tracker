from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import sys
import time

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from PyQt6.QtCore import QDate, QTimer, Qt
from PyQt6.QtGui import QColor, QIcon, QKeySequence, QPainter, QPdfWriter, QShortcut
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QSystemTrayIcon,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.models import DailySeriesPoint, HabitCreate, HabitOut, HabitUpdate, NotificationSettings, TimerSessionCreate
from app.notifications import send_desktop_notification
from desktop.autostart import is_autostart_enabled, set_autostart
from desktop.charts import HeatmapWidget, SparklineWidget, TimeSeriesWidget, WeekdayChartWidget, set_chart_theme
from desktop.screentime import ScreenTimeTracker
from desktop.store import HabitStore


DARK_QSS = """
QMainWindow, QWidget {
    background-color: #0e1116;
    color: #e6edf3;
    font-family: "Inter", "Segoe UI", system-ui, sans-serif;
    font-size: 13px;
}
#Sidebar {
    background-color: #161b22;
    border-right: 1px solid #2a323d;
}
QPushButton {
    background-color: #1d232d;
    border: 1px solid #2a323d;
    border-radius: 6px;
    padding: 6px 12px;
    color: #e6edf3;
}
QPushButton:hover {
    border-color: #8b949e;
}
QPushButton[primary="true"] {
    background-color: #58a6ff;
    color: #0b0e14;
    border-color: #58a6ff;
    font-weight: 600;
}
QPushButton[primary="true"]:hover {
    background-color: #79b8ff;
}
QPushButton[danger="true"] {
    color: #f85149;
    border-color: #5a2626;
    background-color: transparent;
}
QPushButton[nav="true"] {
    text-align: left;
    background-color: transparent;
    border: 1px solid transparent;
    color: #8b949e;
    padding: 8px 10px;
}
QPushButton[nav="true"]:hover {
    background-color: #1d232d;
    color: #e6edf3;
}
QPushButton[nav="true"]:checked {
    background-color: rgba(88, 166, 255, 0.16);
    color: #58a6ff;
    border-color: rgba(88, 166, 255, 0.3);
}
QPushButton[toggleDone="true"] {
    background-color: rgba(63, 185, 167, 0.18);
    border-color: #3fb9a7;
    color: #3fb9a7;
    font-weight: 600;
}
QFrame[card="true"] {
    background-color: #161b22;
    border: 1px solid #2a323d;
    border-radius: 8px;
}
QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {
    background-color: #0e1116;
    border: 1px solid #2a323d;
    border-radius: 6px;
    padding: 5px 8px;
    color: #e6edf3;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {
    border-color: #58a6ff;
}
QListWidget {
    background-color: transparent;
    border: none;
    outline: none;
}
QListWidget::item {
    padding: 6px 8px;
    border-radius: 6px;
}
QListWidget::item:selected {
    background-color: #1d232d;
    color: #58a6ff;
}
QTableWidget {
    background-color: #161b22;
    border: 1px solid #2a323d;
    border-radius: 8px;
    gridline-color: #232a34;
}
QHeaderView::section {
    background-color: #161b22;
    color: #8b949e;
    border: none;
    border-bottom: 1px solid #2a323d;
    padding: 8px 10px;
    font-weight: 600;
}
QScrollArea {
    border: none;
}
"""

LIGHT_QSS = """
QMainWindow, QWidget {
    background-color: #f6f8fa;
    color: #1f2328;
    font-family: "Inter", "Segoe UI", system-ui, sans-serif;
    font-size: 13px;
}
#Sidebar {
    background-color: #ffffff;
    border-right: 1px solid #d0d7de;
}
QPushButton {
    background-color: #f3f4f6;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    padding: 6px 12px;
    color: #1f2328;
}
QPushButton:hover {
    border-color: #656d76;
}
QPushButton[primary="true"] {
    background-color: #0969da;
    color: #ffffff;
    border-color: #0969da;
    font-weight: 600;
}
QPushButton[primary="true"]:hover {
    background-color: #0550ae;
}
QPushButton[danger="true"] {
    color: #cf222e;
    border-color: #ffcecb;
    background-color: transparent;
}
QPushButton[nav="true"] {
    text-align: left;
    background-color: transparent;
    border: 1px solid transparent;
    color: #656d76;
    padding: 8px 10px;
}
QPushButton[nav="true"]:hover {
    background-color: #eaeef2;
    color: #1f2328;
}
QPushButton[nav="true"]:checked {
    background-color: rgba(9, 105, 218, 0.12);
    color: #0969da;
    border-color: rgba(9, 105, 218, 0.3);
}
QPushButton[toggleDone="true"] {
    background-color: rgba(26, 127, 55, 0.14);
    border-color: #1a7f37;
    color: #1a7f37;
    font-weight: 600;
}
QFrame[card="true"] {
    background-color: #ffffff;
    border: 1px solid #d0d7de;
    border-radius: 8px;
}
QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {
    background-color: #ffffff;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    padding: 5px 8px;
    color: #1f2328;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {
    border-color: #0969da;
}
QListWidget {
    background-color: transparent;
    border: none;
    outline: none;
}
QListWidget::item {
    padding: 6px 8px;
    border-radius: 6px;
}
QListWidget::item:selected {
    background-color: #eaeef2;
    color: #0969da;
}
QTableWidget {
    background-color: #ffffff;
    border: 1px solid #d0d7de;
    border-radius: 8px;
    gridline-color: #d8dee4;
}
QHeaderView::section {
    background-color: #f6f8fa;
    color: #656d76;
    border: none;
    border-bottom: 1px solid #d0d7de;
    padding: 8px 10px;
    font-weight: 600;
}
QScrollArea {
    border: none;
}
"""


def _interpret_r(r: float | None) -> str:
    if r is None:
        return "Insufficient variance"
    a = abs(r)
    d = "positive" if r >= 0 else "negative"
    if a >= 0.5:
        return f"Strong {d}"
    if a >= 0.25:
        return f"Moderate {d}"
    if a >= 0.1:
        return f"Weak {d}"
    return "Negligible"


class HabitDialog(QDialog):
    """Modal dialog for creating or editing a habit."""

    def __init__(self, parent=None, habit: HabitOut | None = None) -> None:
        super().__init__(parent)
        self._habit = habit
        self.setWindowTitle("Edit Habit" if habit else "Create Habit")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit(habit.name if habit else "")
        self.type_combo = QComboBox()
        self.type_combo.addItems(["binary", "quantitative"])
        if habit:
            self.type_combo.setCurrentText(habit.tracking_type)
            self.type_combo.setEnabled(False)

        self.tags_edit = QLineEdit(habit.tags or "" if habit else "")
        self.tags_edit.setPlaceholderText("fitness, morning, health")
        self.unit_edit = QLineEdit(habit.unit or "" if habit else "")
        self.unit_edit.setPlaceholderText("min, pages, km...")

        self.target_spin = QDoubleSpinBox()
        self.target_spin.setRange(0, 100000)
        self.target_spin.setDecimals(2)
        self.target_spin.setSpecialValueText("None")
        self.target_spin.setValue(habit.reference_target if habit and habit.reference_target else 0)

        self.daily_goal_spin = QDoubleSpinBox()
        self.daily_goal_spin.setRange(0, 100000)
        self.daily_goal_spin.setDecimals(2)
        self.daily_goal_spin.setSpecialValueText("None")
        self.daily_goal_spin.setValue(habit.daily_goal if habit and habit.daily_goal else 0)

        self.weekly_goal_spin = QSpinBox()
        self.weekly_goal_spin.setRange(0, 7)
        self.weekly_goal_spin.setSpecialValueText("None")
        self.weekly_goal_spin.setValue(habit.weekly_goal_days if habit and habit.weekly_goal_days else 0)

        self.days_spin = QSpinBox()
        self.days_spin.setRange(1, 7)
        self.days_spin.setValue(habit.target_days_per_week if habit else 7)

        self.desc_edit = QTextEdit(habit.description or "" if habit else "")
        self.desc_edit.setMaximumHeight(70)

        self.notify_check = QCheckBox("Enable notifications for this habit")
        self.notify_check.setChecked(habit.notifications_enabled if habit else True)

        form.addRow("Name:", self.name_edit)
        form.addRow("Tracking Type:", self.type_combo)
        form.addRow("Tags:", self.tags_edit)
        form.addRow("Unit (quant):", self.unit_edit)
        form.addRow("Reference Target:", self.target_spin)
        form.addRow("Daily Goal:", self.daily_goal_spin)
        form.addRow("Weekly Goal (days):", self.weekly_goal_spin)
        form.addRow("Target Days / Week:", self.days_spin)
        form.addRow("Description:", self.desc_edit)
        form.addRow("", self.notify_check)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.type_combo.currentTextChanged.connect(self._sync_quant_fields)
        self._sync_quant_fields(self.type_combo.currentText())

    def _sync_quant_fields(self, t: str) -> None:
        is_q = t == "quantitative"
        self.unit_edit.setEnabled(is_q)
        self.target_spin.setEnabled(is_q)

    def _on_accept(self) -> None:
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Validation", "Habit name cannot be empty.")
            return
        self.accept()

    def get_create_payload(self) -> HabitCreate:
        t = self.type_combo.currentText()
        ref = self.target_spin.value() if (t == "quantitative" and self.target_spin.value() > 0) else None
        d_goal = self.daily_goal_spin.value() if self.daily_goal_spin.value() > 0 else None
        w_goal = self.weekly_goal_spin.value() if self.weekly_goal_spin.value() > 0 else None
        return HabitCreate(
            name=self.name_edit.text().strip(),
            tracking_type=t,  # type: ignore[arg-type]
            tags=self.tags_edit.text().strip() or None,
            unit=self.unit_edit.text().strip() or None if t == "quantitative" else None,
            reference_target=ref,
            daily_goal=d_goal,
            weekly_goal_days=w_goal,
            target_days_per_week=self.days_spin.value(),
            notifications_enabled=self.notify_check.isChecked(),
            description=self.desc_edit.toPlainText().strip() or None,
        )

    def get_update_payload(self) -> HabitUpdate:
        t = self.type_combo.currentText()
        ref = self.target_spin.value() if (t == "quantitative" and self.target_spin.value() > 0) else None
        d_goal = self.daily_goal_spin.value() if self.daily_goal_spin.value() > 0 else None
        w_goal = self.weekly_goal_spin.value() if self.weekly_goal_spin.value() > 0 else None
        return HabitUpdate(
            name=self.name_edit.text().strip(),
            tags=self.tags_edit.text().strip() or None,
            unit=self.unit_edit.text().strip() or None if t == "quantitative" else None,
            reference_target=ref,
            daily_goal=d_goal,
            weekly_goal_days=w_goal,
            target_days_per_week=self.days_spin.value(),
            notifications_enabled=self.notify_check.isChecked(),
            description=self.desc_edit.toPlainText().strip() or None,
        )


class NoteDialog(QDialog):
    """Modal dialog for editing a multi-line journal note on a habit entry."""

    def __init__(self, parent=None, habit_name: str = "", d_str: str = "", initial_note: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Journal Note — {habit_name} ({d_str})")
        self.setMinimumSize(420, 240)
        layout = QVBoxLayout(self)

        lbl = QLabel(f"Entry date: {d_str}")
        lbl.setStyleSheet("color: #8b949e;")
        layout.addWidget(lbl)

        self.text_edit = QTextEdit(initial_note)
        self.text_edit.setPlaceholderText("Write reflections, context, or observations for this day...")
        layout.addWidget(self.text_edit, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def note_text(self) -> str:
        return self.text_edit.toPlainText().strip()


class MainWindow(QMainWindow):
    def __init__(self, store: HabitStore | None = None) -> None:
        super().__init__()
        self.store = store or HabitStore()
        self.selected_habit_id: str | None = None
        self.window_key: str = "30d"
        self._dismissed_notif_keys: set[str] = set()
        self._sent_desktop_keys: set[str] = set()
        self._undo_stack: list[tuple[str, str, tuple[float, str | None] | None]] = []
        self._log_row_widgets: list[tuple[HabitOut, QWidget]] = []
        _s0 = self.store.get_notification_settings()
        self._run_in_background: bool = _s0.run_in_background

        self.setWindowTitle("Habit Analytics — Measurement & Development")
        self.resize(1240, 820)

        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(250)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(14, 18, 14, 14)
        sb_layout.setSpacing(10)

        self._theme = "dark"
        title_row = QHBoxLayout()
        title_lbl = QLabel("Habit Analytics")
        title_lbl.setStyleSheet("font-size: 16px; font-weight: 700; background: transparent;")
        self.btn_theme_menu = QPushButton("⚙")
        self.btn_theme_menu.setFixedWidth(32)
        self.btn_theme_menu.setToolTip("Appearance")
        theme_menu = QMenu(self)
        self.act_toggle_theme = theme_menu.addAction("Switch to Light Theme", self._toggle_theme)
        self.btn_theme_menu.setMenu(theme_menu)
        title_row.addWidget(title_lbl, 1)
        title_row.addWidget(self.btn_theme_menu)
        sub_lbl = QLabel("Measurement & Development")
        sub_lbl.setStyleSheet("font-size: 11px; color: #8b949e; background: transparent;")
        sb_layout.addLayout(title_row)
        sb_layout.addWidget(sub_lbl)

        self.nav_group = QButtonGroup(self)
        self.nav_buttons: dict[int, QPushButton] = {}
        for idx, label in enumerate([
            "Daily Log",
            "Overview",
            "Habit Detail",
            "Correlations",
            "Notifications",
            "Data & Archive",
            "Weekly Review",
            "Timer",
        ]):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setProperty("nav", True)
            self.nav_group.addButton(btn, idx)
            self.nav_buttons[idx] = btn
            sb_layout.addWidget(btn)
        self.nav_buttons[0].setChecked(True)
        self.nav_group.idClicked.connect(self._switch_page)

        hb_lbl = QLabel("ACTIVE HABITS")
        hb_lbl.setStyleSheet("font-size: 11px; color: #8b949e; margin-top: 8px; background: transparent;")
        sb_layout.addWidget(hb_lbl)

        self.tag_filter_combo = QComboBox()
        self.tag_filter_combo.addItem("All tags")
        self.tag_filter_combo.currentTextChanged.connect(self._on_tag_filter_changed)
        sb_layout.addWidget(self.tag_filter_combo)

        self.sidebar_habits = QListWidget()
        self.sidebar_habits.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.sidebar_habits.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.sidebar_habits.model().rowsMoved.connect(self._on_sidebar_habits_reordered)
        self.sidebar_habits.itemClicked.connect(self._on_sidebar_habit_clicked)
        sb_layout.addWidget(self.sidebar_habits, 1)

        btn_new = QPushButton("+ New Habit")
        btn_new.setProperty("primary", True)
        btn_new.clicked.connect(self._on_new_habit)
        sb_layout.addWidget(btn_new)

        btn_demo = QPushButton("Load Demo Data (90d)")
        btn_demo.clicked.connect(self._on_load_demo)
        sb_layout.addWidget(btn_demo)

        main_layout.addWidget(sidebar)

        # Right content area: Notification banner + stacked pages
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        self.notif_banner = QWidget()
        self.notif_banner_layout = QVBoxLayout(self.notif_banner)
        self.notif_banner_layout.setContentsMargins(28, 12, 28, 0)
        self.notif_banner_layout.setSpacing(6)
        self.notif_banner.setVisible(False)
        right_layout.addWidget(self.notif_banner)

        self.stack = QStackedWidget()
        right_layout.addWidget(self.stack, 1)
        main_layout.addWidget(right_panel, 1)

        self.page_log = self._build_log_page()
        self.page_overview = self._build_overview_page()
        self.page_detail = self._build_detail_page()
        self.page_corr = self._build_corr_page()
        self.page_notifications = self._build_notifications_page()
        self.page_settings = self._build_settings_page()
        self.page_weekly_review = self._build_weekly_review_page()
        self.page_timer = self._build_timer_page()

        for p in [
            self.page_log,
            self.page_overview,
            self.page_detail,
            self.page_corr,
            self.page_notifications,
            self.page_settings,
            self.page_weekly_review,
            self.page_timer,
        ]:
            self.stack.addWidget(p)

        self.notif_timer = QTimer(self)
        self.notif_timer.timeout.connect(lambda: self.check_notifications(send_os=True))
        self._restart_notif_timer()

        # Screen-time tracker
        _initial_secs = self.store.load_today_screen_seconds()
        self._screentime = ScreenTimeTracker(initial_daily_seconds=_initial_secs)
        self._screentime_timer = QTimer(self)
        self._screentime_timer.setInterval(ScreenTimeTracker.TICK_SECONDS * 1000)
        self._screentime_timer.timeout.connect(self._on_screentime_tick)
        _init_settings = self.store.get_notification_settings()
        if _init_settings.break_reminder_enabled:
            self._screentime_timer.start()
        if _init_settings.theme == "light":
            self._theme = "light"
            set_chart_theme("light")
            self.act_toggle_theme.setText("Switch to Dark Theme")
            if QApplication.instance():
                QApplication.instance().setStyleSheet(LIGHT_QSS)

        self._setup_tray()
        self._setup_shortcuts()
        self._refresh_sidebar()
        self._refresh_current_page()
        QTimer.singleShot(800, lambda: self.check_notifications(send_os=True))

    # ---------- Tray & Shortcuts ----------
    def _setup_tray(self) -> None:
        icon_path = ROOT_DIR / "desktop" / "icons" / "tray.png"
        icon = QIcon(str(icon_path)) if icon_path.exists() else self.windowIcon()
        self._tray = QSystemTrayIcon(icon, self)
        self._tray.setToolTip("Habit Analytics")
        tray_menu = QMenu(self)
        tray_menu.addAction("Show", self._show_from_tray)
        tray_menu.addAction("Quit", self._quit_app)
        self._tray.setContextMenu(tray_menu)
        self._tray.activated.connect(
            lambda r: self._show_from_tray() if r == QSystemTrayIcon.ActivationReason.Trigger else None
        )
        self._tray.show()

    def _show_from_tray(self) -> None:
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _quit_app(self) -> None:
        self.store.save_today_screen_seconds(self._screentime.daily_seconds)
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("Alt+T"), self, activated=self._jump_to_today)
        QShortcut(QKeySequence("Alt+N"), self, activated=self._on_new_habit)
        for idx in range(1, 10):
            QShortcut(
                QKeySequence(f"Alt+{idx}"),
                self,
                activated=lambda i=idx - 1: self._quick_log_index(i),
            )

    def _jump_to_today(self) -> None:
        self._switch_page(0)
        self.log_date_edit.setDate(QDate.currentDate())

    def _quick_log_index(self, idx: int) -> None:
        if self.stack.currentIndex() != 0:
            self._switch_page(0)
        if 0 <= idx < len(self._log_row_widgets):
            habit, widget = self._log_row_widgets[idx]
            if habit.tracking_type == "binary" and isinstance(widget, QPushButton):
                widget.click()
            elif isinstance(widget, QDoubleSpinBox):
                widget.setFocus()
                widget.selectAll()

    # ---------- Screen-time tick ----------
    def _on_screentime_tick(self) -> None:
        self._screentime.tick(ScreenTimeTracker.TICK_SECONDS)
        self.store.save_today_screen_seconds(self._screentime.daily_seconds)
        s = self.store.get_notification_settings()
        if self._screentime.should_notify_break(s.break_after_minutes):
            self._screentime.mark_notified()
            msg = s.break_reminder_template.replace("{time}", self._screentime.continuous_duration)
            send_desktop_notification("Time for a break 🧘", msg)
            # Also show a dialog so the user can dismiss and reset the cycle
            dlg = QMessageBox(self)
            dlg.setWindowTitle("Break Reminder")
            dlg.setText(msg)
            dlg.setInformativeText("Click OK when you're back and ready to continue.")
            dlg.setStandardButtons(QMessageBox.StandardButton.Ok)
            dlg.exec()
            self._screentime.reset_break()

    # ---------- Page Builders ----------
    def _build_log_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        hdr = QHBoxLayout()
        t_box = QVBoxLayout()
        t = QLabel("Daily Log")
        t.setStyleSheet("font-size: 20px; font-weight: 600;")
        s = QLabel("Record objective completions and measurements for any date.")
        s.setStyleSheet("color: #8b949e;")
        t_box.addWidget(t)
        t_box.addWidget(s)
        hdr.addLayout(t_box, 1)

        btn_prev = QPushButton("←")
        btn_prev.setFixedWidth(36)
        btn_prev.clicked.connect(lambda: self._shift_log_date(-1))
        self.log_date_edit = QDateEdit(QDate.currentDate())
        self.log_date_edit.setCalendarPopup(True)
        self.log_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.log_date_edit.dateChanged.connect(lambda: self._refresh_log_page())
        btn_next = QPushButton("→")
        btn_next.setFixedWidth(36)
        btn_next.clicked.connect(lambda: self._shift_log_date(1))

        self.btn_undo_log = QPushButton("Undo")
        self.btn_undo_log.setEnabled(False)
        self.btn_undo_log.setToolTip("Undo last log change")
        self.btn_undo_log.clicked.connect(self._on_undo_log)

        hdr.addWidget(self.btn_undo_log)
        hdr.addWidget(btn_prev)
        hdr.addWidget(self.log_date_edit)
        hdr.addWidget(btn_next)
        lay.addLayout(hdr)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.log_container = QWidget()
        self.log_list_layout = QVBoxLayout(self.log_container)
        self.log_list_layout.setContentsMargins(0, 0, 0, 0)
        self.log_list_layout.setSpacing(8)
        scroll.setWidget(self.log_container)
        lay.addWidget(scroll, 1)
        return w

    def _build_overview_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        t = QLabel("Overview Dashboard")
        t.setStyleSheet("font-size: 20px; font-weight: 600;")
        self.overview_sub = QLabel("Rolling consistency rates and 30-day trajectories.")
        self.overview_sub.setStyleSheet("color: #8b949e;")
        lay.addWidget(t)
        lay.addWidget(self.overview_sub)

        self.overview_table = QTableWidget(0, 9)
        self.overview_table.setHorizontalHeaderLabels(
            ["Habit", "7d Rate", "30d Rate", "90d Rate", "Streak", "Best", "30d Volume", "Trend", "Last 30 Days"]
        )
        self.overview_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 9):
            self.overview_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.overview_table.verticalHeader().setVisible(False)
        self.overview_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.overview_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.overview_table.cellClicked.connect(self._on_overview_row_clicked)
        lay.addWidget(self.overview_table, 1)
        return w

    def _build_detail_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        hdr = QHBoxLayout()
        t_box = QVBoxLayout()
        self.detail_title = QLabel("Habit Detail")
        self.detail_title.setStyleSheet("font-size: 20px; font-weight: 600;")
        self.detail_sub = QLabel("")
        self.detail_sub.setStyleSheet("color: #8b949e;")
        t_box.addWidget(self.detail_title)
        t_box.addWidget(self.detail_sub)
        hdr.addLayout(t_box, 1)

        self.win_group = QButtonGroup(self)
        self.win_buttons: dict[str, QPushButton] = {}
        for idx, wk in enumerate(["7d", "30d", "90d", "1y", "all"]):
            b = QPushButton(wk.upper())
            b.setCheckable(True)
            b.setProperty("nav", True)
            if wk == self.window_key:
                b.setChecked(True)
            self.win_group.addButton(b, idx)
            self.win_buttons[wk] = b
            b.clicked.connect(lambda checked, k=wk: self._set_window(k))
            hdr.addWidget(b)

        btn_export = QPushButton("Export Chart")
        btn_export.clicked.connect(self._on_export_chart)
        btn_edit = QPushButton("Edit")
        btn_edit.clicked.connect(self._on_edit_selected_habit)
        btn_arch = QPushButton("Archive")
        btn_arch.setProperty("danger", True)
        btn_arch.clicked.connect(self._on_archive_selected_habit)
        hdr.addWidget(btn_export)
        hdr.addWidget(btn_edit)
        hdr.addWidget(btn_arch)
        lay.addLayout(hdr)

        self.stats_grid = QGridLayout()
        self.stats_grid.setSpacing(10)
        lay.addLayout(self.stats_grid)

        charts_row = QHBoxLayout()
        charts_row.setSpacing(14)

        ts_card = QFrame()
        ts_card.setProperty("card", True)
        ts_lay = QVBoxLayout(ts_card)
        ts_hdr = QLabel("Daily Development & Moving Averages  (Teal: 7d Avg | Dashed: 30d Avg)")
        ts_hdr.setStyleSheet("font-weight: 600; background: transparent;")
        self.ts_chart = TimeSeriesWidget()
        ts_lay.addWidget(ts_hdr)
        ts_lay.addWidget(self.ts_chart)
        charts_row.addWidget(ts_card, 2)

        wd_card = QFrame()
        wd_card.setProperty("card", True)
        wd_lay = QVBoxLayout(wd_card)
        wd_hdr = QLabel("Day-of-Week Pattern")
        wd_hdr.setStyleSheet("font-weight: 600; background: transparent;")
        self.wd_chart = WeekdayChartWidget()
        wd_lay.addWidget(wd_hdr)
        wd_lay.addWidget(self.wd_chart)
        charts_row.addWidget(wd_card, 1)

        lay.addLayout(charts_row)

        hm_card = QFrame()
        hm_card.setProperty("card", True)
        hm_lay = QVBoxLayout(hm_card)
        hm_hdr = QLabel("Calendar Intensity Matrix (Last 365 Days)")
        hm_hdr.setStyleSheet("font-weight: 600; background: transparent;")
        self.hm_chart = HeatmapWidget()
        hm_lay.addWidget(hm_hdr)
        hm_lay.addWidget(self.hm_chart)
        lay.addWidget(hm_card)
        lay.addStretch(1)

        scroll.setWidget(w)
        return scroll

    def _build_corr_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        hdr = QHBoxLayout()
        t_box = QVBoxLayout()
        t = QLabel("Cross-Habit Correlations")
        t.setStyleSheet("font-size: 20px; font-weight: 600;")
        self.corr_sub = QLabel("Pairwise Pearson correlation (r) across active habits.")
        self.corr_sub.setStyleSheet("color: #8b949e;")
        t_box.addWidget(t)
        t_box.addWidget(self.corr_sub)
        hdr.addLayout(t_box, 1)

        for wk in ["7d", "30d", "90d", "1y"]:
            b = QPushButton(wk.upper())
            b.clicked.connect(lambda checked=False, k=wk: self._refresh_corr_page(k))
            hdr.addWidget(b)
        lay.addLayout(hdr)

        self.corr_table = QTableWidget(0, 5)
        self.corr_table.setHorizontalHeaderLabels(["Habit A", "Habit B", "Pearson r", "Strength", "Window"])
        self.corr_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.corr_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.corr_table.verticalHeader().setVisible(False)
        self.corr_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.corr_table, 1)
        return w

    def _build_notifications_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        t = QLabel("Notification Settings")
        t.setStyleSheet("font-size: 20px; font-weight: 600;")
        s = QLabel("Customize or disable missing-data reminders, downward-trend warnings, and desktop alerts.")
        s.setStyleSheet("color: #8b949e;")
        lay.addWidget(t)
        lay.addWidget(s)

        card = QFrame()
        card.setProperty("card", True)
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(12)

        self.notif_enabled_chk = QCheckBox("Enable all notifications")
        self.notif_desktop_chk = QCheckBox("Send native Linux desktop notifications (notify-send)")

        self.notif_missing_chk = QCheckBox("Remind when daily tracking data is missing")
        self.notif_missing_hour = QSpinBox()
        self.notif_missing_hour.setRange(0, 23)
        self.notif_missing_hour.setSuffix(":00")
        self.notif_missing_tpl = QLineEdit()

        self.notif_trend_chk = QCheckBox("Warn when habit trend declines after inactivity")
        self.notif_inactivity_days = QSpinBox()
        self.notif_inactivity_days.setRange(1, 90)
        self.notif_inactivity_days.setSuffix(" days")
        self.notif_trend_tpl = QLineEdit()

        self.notif_interval_min = QSpinBox()
        self.notif_interval_min.setRange(5, 1440)
        self.notif_interval_min.setSuffix(" min")

        form.addRow("Master Switch:", self.notif_enabled_chk)
        form.addRow("Desktop Alerts:", self.notif_desktop_chk)
        form.addRow("Missing Daily Data:", self.notif_missing_chk)
        form.addRow("Remind After Hour:", self.notif_missing_hour)
        form.addRow("Missing Template ({date}, {count}, {habits}):", self.notif_missing_tpl)
        form.addRow("Trend Warnings:", self.notif_trend_chk)
        form.addRow("Inactivity Threshold:", self.notif_inactivity_days)
        form.addRow("Warning Template ({days}, {habit}, {trend}):", self.notif_trend_tpl)
        form.addRow("Check Interval:", self.notif_interval_min)
        lay.addWidget(card)

        # ---- Background & System card ----
        sys_hdr = QLabel("Background & System")
        sys_hdr.setStyleSheet("font-size: 14px; font-weight: 600; background: transparent;")
        lay.addWidget(sys_hdr)

        sys_card = QFrame()
        sys_card.setProperty("card", True)
        sys_form = QFormLayout(sys_card)
        sys_form.setContentsMargins(18, 16, 18, 16)
        sys_form.setSpacing(12)

        self.sys_background_chk = QCheckBox("Run as background process (keeps tracking even when window is closed)")
        self.sys_boot_chk = QCheckBox("Start automatically on login (adds XDG autostart entry)")
        self.sys_break_chk = QCheckBox("Enable screen-time break reminders")
        self.sys_break_minutes = QSpinBox()
        self.sys_break_minutes.setRange(5, 480)
        self.sys_break_minutes.setSuffix(" min")
        self.sys_break_tpl = QLineEdit()
        self.sys_break_tpl.setPlaceholderText("You have been on screen for {time}. Consider taking a short break.")

        sys_form.addRow("Background Mode:", self.sys_background_chk)
        sys_form.addRow("Start on Login:", self.sys_boot_chk)
        sys_form.addRow("Break Reminders:", self.sys_break_chk)
        sys_form.addRow("Break After:", self.sys_break_minutes)
        sys_form.addRow("Break Message ({time}):", self.sys_break_tpl)
        lay.addWidget(sys_card)

        btn_row = QHBoxLayout()
        btn_save = QPushButton("Save Settings")
        btn_save.setProperty("primary", True)
        btn_save.clicked.connect(self._save_notification_settings)
        btn_check = QPushButton("Check Now")
        btn_check.clicked.connect(lambda: self.check_notifications(send_os=True, force_banner=True))
        btn_test = QPushButton("Test Desktop Notification")
        btn_test.clicked.connect(
            lambda: send_desktop_notification(
                "Habit Analytics",
                "Be careful to not lose your habit, it has been 3 days since you last Deep Work.",
            )
        )
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_check)
        btn_row.addWidget(btn_test)
        btn_row.addStretch(1)
        lay.addLayout(btn_row)
        lay.addStretch(1)

        scroll.setWidget(w)
        return scroll

    def _build_settings_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        t = QLabel("Data & Archive")
        t.setStyleSheet("font-size: 20px; font-weight: 600;")
        lay.addWidget(t)

        card = QFrame()
        card.setProperty("card", True)
        c_lay = QHBoxLayout(card)
        b_seed = QPushButton("Load 90-Day Demo Dataset")
        b_seed.setProperty("primary", True)
        b_seed.clicked.connect(self._on_load_demo)
        b_csv = QPushButton("Export CSV")
        b_csv.clicked.connect(self._on_export_csv)
        b_json = QPushButton("Export JSON")
        b_json.clicked.connect(self._on_export_json)
        b_imp = QPushButton("Import JSON")
        b_imp.clicked.connect(self._on_import_json)
        for b in [b_seed, b_csv, b_json, b_imp]:
            c_lay.addWidget(b)
        c_lay.addStretch(1)
        lay.addWidget(card)

        arch_lbl = QLabel("Archived Habits")
        arch_lbl.setStyleSheet("font-size: 14px; font-weight: 600;")
        lay.addWidget(arch_lbl)

        self.archived_table = QTableWidget(0, 4)
        self.archived_table.setHorizontalHeaderLabels(["Habit", "Type", "Restore", "Delete"])
        self.archived_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.archived_table.verticalHeader().setVisible(False)
        self.archived_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.archived_table, 1)
        return w

    def _build_weekly_review_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        t = QLabel("Weekly Review")
        t.setStyleSheet("font-size: 20px; font-weight: 600;")
        self.wr_sub = QLabel("7-day adherence compared against the previous week.")
        self.wr_sub.setStyleSheet("color: #8b949e;")
        lay.addWidget(t)
        lay.addWidget(self.wr_sub)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        self.wr_best_lbl = QLabel("—")
        self.wr_worst_lbl = QLabel("—")
        self.wr_focus_lbl = QLabel("—")
        self.wr_screen_lbl = QLabel("—")
        for title_txt, val_lbl in [
            ("BEST THIS WEEK", self.wr_best_lbl),
            ("LOWEST THIS WEEK", self.wr_worst_lbl),
            ("RECOMMENDED FOCUS", self.wr_focus_lbl),
            ("WEEKLY SCREEN TIME", self.wr_screen_lbl),
        ]:
            card = QFrame()
            card.setProperty("card", True)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(12, 10, 12, 10)
            tl = QLabel(title_txt)
            tl.setStyleSheet("font-size: 10px; color: #8b949e; background: transparent;")
            val_lbl.setStyleSheet("font-size: 15px; font-weight: 600; background: transparent;")
            val_lbl.setWordWrap(True)
            cl.addWidget(tl)
            cl.addWidget(val_lbl)
            cards_row.addWidget(card, 1)
        lay.addLayout(cards_row)

        self.wr_tabs = QTabWidget()
        self.wr_table = QTableWidget(0, 4)
        self.wr_table.setHorizontalHeaderLabels(["Habit", "This Week", "Last Week", "Change"])
        self.wr_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 4):
            self.wr_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.wr_table.verticalHeader().setVisible(False)
        self.wr_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.wr_tabs.addTab(self.wr_table, "Habits")

        st_tab = QWidget()
        st_lay = QVBoxLayout(st_tab)
        st_lay.setContentsMargins(8, 12, 8, 8)
        st_hdr = QLabel("7-Day Screen Time (minutes per day)")
        st_hdr.setStyleSheet("font-weight: 600;")
        self.wr_screentime_chart = TimeSeriesWidget()
        self.wr_screentime_chart.setMinimumHeight(240)
        st_lay.addWidget(st_hdr)
        st_lay.addWidget(self.wr_screentime_chart, 1)
        self.wr_tabs.addTab(st_tab, "Screen Time")

        lay.addWidget(self.wr_tabs, 1)
        return w

    def _build_timer_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        t = QLabel("Session Timer")
        t.setStyleSheet("font-size: 20px; font-weight: 600;")
        sub = QLabel("Track focused work/activity sessions in Stopwatch or Countdown mode.")
        sub.setStyleSheet("color: #8b949e;")
        lay.addWidget(t)
        lay.addWidget(sub)

        # Timer state
        self._timer_running = False
        self._timer_started_at: datetime | None = None
        self._timer_last_tick_mono: float | None = None
        self._timer_elapsed_secs: float = 0.0
        self._timer_notified_done = False
        self._timer_qt = QTimer(self)
        self._timer_qt.setInterval(250)
        self._timer_qt.timeout.connect(self._on_session_timer_tick)

        # Controls card
        ctrl_card = QFrame()
        ctrl_card.setProperty("card", True)
        cl = QVBoxLayout(ctrl_card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(10)
        self.timer_name_edit = QLineEdit()
        self.timer_name_edit.setPlaceholderText("Session name (e.g. Deep Work)")
        self.timer_tag_combo = QComboBox()
        self.timer_tag_combo.setEditable(True)
        self.timer_tag_combo.setMinimumWidth(140)
        if self.timer_tag_combo.lineEdit():
            self.timer_tag_combo.lineEdit().setPlaceholderText("Tag (e.g. coding)")
        meta_row.addWidget(QLabel("Session:"))
        meta_row.addWidget(self.timer_name_edit, 2)
        meta_row.addWidget(QLabel("Tag:"))
        meta_row.addWidget(self.timer_tag_combo, 1)
        cl.addLayout(meta_row)

        habit_row = QHBoxLayout()
        habit_row.setSpacing(10)
        self.timer_habit_combo = QComboBox()
        self.timer_habit_combo.addItem("None", None)
        self.timer_log_habit_chk = QCheckBox("Log minutes to linked quantitative habit")
        self.timer_log_habit_chk.setChecked(True)
        habit_row.addWidget(QLabel("Link to Habit:"))
        habit_row.addWidget(self.timer_habit_combo, 1)
        habit_row.addWidget(self.timer_log_habit_chk)
        cl.addLayout(habit_row)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)
        self.timer_mode_combo = QComboBox()
        self.timer_mode_combo.addItem("Stopwatch", "stopwatch")
        self.timer_mode_combo.addItem("Countdown / Pomodoro", "countdown")
        self.timer_mode_combo.currentIndexChanged.connect(self._on_timer_mode_changed)

        self.timer_minutes_spin = QSpinBox()
        self.timer_minutes_spin.setRange(1, 600)
        self.timer_minutes_spin.setValue(25)
        self.timer_minutes_spin.setSuffix(" min")
        self.timer_minutes_spin.valueChanged.connect(self._update_timer_display)

        self.timer_preset_btns: list[QPushButton] = []
        mode_row.addWidget(QLabel("Mode:"))
        mode_row.addWidget(self.timer_mode_combo)
        mode_row.addWidget(self.timer_minutes_spin)
        for mins in (25, 50, 5):
            pb = QPushButton(f"{mins}m")
            pb.clicked.connect(lambda _=False, m=mins: self._apply_timer_preset(m))
            mode_row.addWidget(pb)
            self.timer_preset_btns.append(pb)
        mode_row.addStretch(1)
        cl.addLayout(mode_row)

        self.timer_clock_lbl = QLabel("00:00:00")
        self.timer_clock_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timer_clock_lbl.setStyleSheet(
            "font-family: monospace; font-size: 42px; font-weight: 700; color: #3fb9a7; padding: 8px 0; background: transparent;"
        )
        cl.addWidget(self.timer_clock_lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch(1)
        self.btn_timer_start = QPushButton("Start")
        self.btn_timer_start.setProperty("primary", True)
        self.btn_timer_start.clicked.connect(self._on_timer_start_pause)
        self.btn_timer_reset = QPushButton("Reset")
        self.btn_timer_reset.clicked.connect(self._on_timer_reset)
        self.btn_timer_finish = QPushButton("Finish & Save")
        self.btn_timer_finish.clicked.connect(self._on_timer_finish)
        btn_row.addWidget(self.btn_timer_start)
        btn_row.addWidget(self.btn_timer_reset)
        btn_row.addWidget(self.btn_timer_finish)
        btn_row.addStretch(1)
        cl.addLayout(btn_row)
        lay.addWidget(ctrl_card)

        # Summary cards
        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        self.timer_today_lbl = QLabel("0m")
        self.timer_count_lbl = QLabel("0")
        self.timer_7d_lbl = QLabel("0m")
        for title_txt, val_lbl in [
            ("TODAY'S TOTAL", self.timer_today_lbl),
            ("SESSIONS TODAY", self.timer_count_lbl),
            ("7-DAY TOTAL", self.timer_7d_lbl),
        ]:
            card = QFrame()
            card.setProperty("card", True)
            c_lay = QVBoxLayout(card)
            c_lay.setContentsMargins(12, 10, 12, 10)
            tl = QLabel(title_txt)
            tl.setStyleSheet("font-size: 10px; color: #8b949e; background: transparent;")
            val_lbl.setStyleSheet("font-size: 16px; font-weight: 600; background: transparent;")
            c_lay.addWidget(tl)
            c_lay.addWidget(val_lbl)
            cards_row.addWidget(card, 1)
        lay.addLayout(cards_row)

        # History table
        self.timer_table = QTableWidget(0, 6)
        self.timer_table.setHorizontalHeaderLabels(
            ["Date", "Session", "Mode", "Duration", "Linked Habit", "Action"]
        )
        self.timer_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for col in (0, 2, 3, 4, 5):
            self.timer_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.timer_table.verticalHeader().setVisible(False)
        self.timer_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.timer_table, 1)

        self._on_timer_mode_changed()
        return w

    # ---------- Refresh & Actions ----------
    def _switch_page(self, idx: int) -> None:
        self.nav_buttons[idx].setChecked(True)
        self.stack.setCurrentIndex(idx)
        self._refresh_current_page()

    @staticmethod
    def _habit_tags(h: HabitOut) -> list[str]:
        if not h.tags:
            return []
        return [t.strip().lower() for t in h.tags.split(",") if t.strip()]

    def _filtered_habits(self, habits: list[HabitOut]) -> list[HabitOut]:
        sel = self.tag_filter_combo.currentText() if hasattr(self, "tag_filter_combo") else "All tags"
        if not sel or sel == "All tags":
            return habits
        target = sel.lower()
        return [h for h in habits if target in self._habit_tags(h)]

    def _on_tag_filter_changed(self, _text: str) -> None:
        self._refresh_sidebar(update_combo=False)
        if self.stack.currentIndex() == 0:
            self._refresh_log_page()

    def _refresh_sidebar(self, update_combo: bool = True) -> None:
        habits = self.store.list_habits(include_archived=False)
        if not self.selected_habit_id and habits:
            self.selected_habit_id = habits[0].id
        if update_combo:
            cur = self.tag_filter_combo.currentText()
            all_tags = sorted({t for h in habits for t in self._habit_tags(h)})
            self.tag_filter_combo.blockSignals(True)
            self.tag_filter_combo.clear()
            self.tag_filter_combo.addItem("All tags")
            for t in all_tags:
                self.tag_filter_combo.addItem(t)
            idx = self.tag_filter_combo.findText(cur)
            self.tag_filter_combo.setCurrentIndex(idx if idx >= 0 else 0)
            self.tag_filter_combo.blockSignals(False)

        self.sidebar_habits.clear()
        for h in self._filtered_habits(habits):
            tag = "BIN" if h.tracking_type == "binary" else (h.unit or "QTY")
            item = QListWidgetItem(f"{h.name}  [{tag}]")
            item.setData(Qt.ItemDataRole.UserRole, h.id)
            self.sidebar_habits.addItem(item)

    def _refresh_current_page(self) -> None:
        idx = self.stack.currentIndex()
        if idx == 0:
            self._refresh_log_page()
        elif idx == 1:
            self._refresh_overview_page()
        elif idx == 2:
            self._refresh_detail_page()
        elif idx == 3:
            self._refresh_corr_page(self.window_key if self.window_key != "all" else "90d")
        elif idx == 4:
            self._refresh_notifications_page()
        elif idx == 5:
            self._refresh_settings_page()
        elif idx == 6:
            self._refresh_weekly_review_page()
        elif idx == 7:
            self._refresh_timer_page()

    def _refresh_weekly_review_page(self) -> None:
        rev = self.store.get_weekly_review()
        self.wr_sub.setText(f"Week of {rev['start_date']} to {rev['as_of']} vs. previous 7 days.")
        best = rev["best"]
        worst = rev["worst"]
        rec = rev["recommended"]
        self.wr_best_lbl.setText(f"{best['habit'].name} ({best['this_week_rate'] * 100:.0f}%)" if best else "—")
        self.wr_worst_lbl.setText(f"{worst['habit'].name} ({worst['this_week_rate'] * 100:.0f}%)" if worst else "—")
        self.wr_focus_lbl.setText(f"{rec['habit'].name}" if rec else "—")

        secs = rev["weekly_screen_seconds"]
        hrs, rem = divmod(secs, 3600)
        mins = rem // 60
        self.wr_screen_lbl.setText(f"{hrs}h {mins}m")

        rows = rev["rows"]
        self.wr_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.wr_table.setRowHeight(i, 34)
            self.wr_table.setItem(i, 0, QTableWidgetItem(r["habit"].name))
            self.wr_table.setItem(i, 1, QTableWidgetItem(f"{r['this_week_rate'] * 100:.0f}%"))
            self.wr_table.setItem(i, 2, QTableWidgetItem(f"{r['prev_week_rate'] * 100:.0f}%"))
            delta_pct = r["delta"] * 100
            if delta_pct > 0.5:
                arrow, color = f"↑ +{delta_pct:.0f}%", "#3fb9a7"
            elif delta_pct < -0.5:
                arrow, color = f"↓ {delta_pct:.0f}%", "#d29922"
            else:
                arrow, color = "→ 0%", "#8b949e"
            d_item = QTableWidgetItem(arrow)
            d_item.setForeground(QColor(color))
            self.wr_table.setItem(i, 3, d_item)

        # Populate 7-day Screen Time chart
        st_history = self.store.get_screen_time_history(days=7)
        st_habit = HabitOut(
            id="__screentime__",
            name="Screen Time",
            description=None,
            category=None,
            tracking_type="quantitative",
            unit="min",
            reference_target=None,
            target_days_per_week=7,
            created_at=date.today().isoformat(),
            archived_at=None,
        )
        st_series: list[DailySeriesPoint] = []
        vals: list[float] = []
        for d_str, secs in st_history:
            mins = round(secs / 60.0, 1)
            vals.append(mins)
            avg_7 = round(sum(vals[-7:]) / len(vals[-7:]), 2)
            st_series.append(
                DailySeriesPoint(date=d_str, value=mins, logged=mins > 0, rolling_7d=avg_7, rolling_30d=avg_7)
            )
        self.wr_screentime_chart.set_data(st_series, st_habit)

    def _toggle_theme(self) -> None:
        app = QApplication.instance()
        if self._theme == "dark":
            self._theme = "light"
            set_chart_theme("light")
            if app:
                app.setStyleSheet(LIGHT_QSS)
            self.act_toggle_theme.setText("Switch to Dark Theme")
        else:
            self._theme = "dark"
            set_chart_theme("dark")
            if app:
                app.setStyleSheet(DARK_QSS)
            self.act_toggle_theme.setText("Switch to Light Theme")
        for chart in (self.ts_chart, self.wd_chart, self.hm_chart, self.wr_screentime_chart):
            chart.update()
        s = self.store.get_notification_settings()
        s.theme = self._theme  # type: ignore[assignment]
        self.store.save_notification_settings(s)

    def _on_sidebar_habits_reordered(self, *_args) -> None:
        if self.tag_filter_combo.currentText() != "All tags":
            return
        ordered_ids: list[str] = []
        for i in range(self.sidebar_habits.count()):
            hid = self.sidebar_habits.item(i).data(Qt.ItemDataRole.UserRole)
            if hid:
                ordered_ids.append(hid)
        if ordered_ids:
            self.store.reorder_habits(ordered_ids)
            if self.stack.currentIndex() == 0:
                self._refresh_log_page()

    def _on_export_chart(self) -> None:
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export Chart",
            "habit-chart.png",
            "PNG Image (*.png);;PDF Document (*.pdf)",
        )
        if not path:
            return
        if path.lower().endswith(".pdf") or "PDF" in selected_filter:
            if not path.lower().endswith(".pdf"):
                path += ".pdf"
            writer = QPdfWriter(path)
            painter = QPainter(writer)
            self.ts_chart.render(painter)
            painter.end()
        else:
            if not path.lower().endswith(".png"):
                path += ".png"
            self.ts_chart.grab().save(path, "PNG")

    # ---------- Session Timer ----------
    @staticmethod
    def _format_duration_hms(total_seconds: int) -> str:
        secs = max(0, int(total_seconds))
        h, rem = divmod(secs, 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def _on_timer_mode_changed(self) -> None:
        is_cd = self.timer_mode_combo.currentData() == "countdown"
        self.timer_minutes_spin.setEnabled(is_cd and not self._timer_running)
        for pb in self.timer_preset_btns:
            pb.setEnabled(is_cd and not self._timer_running)
        self._update_timer_display()

    def _apply_timer_preset(self, minutes: int) -> None:
        if self._timer_running:
            return
        self.timer_minutes_spin.setValue(minutes)
        self._update_timer_display()

    def _update_timer_display(self) -> None:
        mode = self.timer_mode_combo.currentData()
        if mode == "countdown":
            target = self.timer_minutes_spin.value() * 60
            rem = max(0, int(round(target - self._timer_elapsed_secs)))
            self.timer_clock_lbl.setText(self._format_duration_hms(rem))
        else:
            self.timer_clock_lbl.setText(self._format_duration_hms(int(self._timer_elapsed_secs)))

    def _on_timer_start_pause(self) -> None:
        if self._timer_running:
            if self._timer_last_tick_mono is not None:
                self._timer_elapsed_secs += time.monotonic() - self._timer_last_tick_mono
            self._timer_running = False
            self._timer_last_tick_mono = None
            self._timer_qt.stop()
            self.btn_timer_start.setText("Resume")
            self.timer_mode_combo.setEnabled(True)
            self._on_timer_mode_changed()
            return

        if not self.timer_name_edit.text().strip():
            QMessageBox.warning(self, "Session Name Required", "Please enter a session name before starting.")
            self.timer_name_edit.setFocus()
            return

        if self._timer_started_at is None:
            self._timer_started_at = datetime.now(timezone.utc)
        self._timer_notified_done = False
        self._timer_last_tick_mono = time.monotonic()
        self._timer_running = True
        self._timer_qt.start()
        self.btn_timer_start.setText("Pause")
        self.timer_mode_combo.setEnabled(False)
        self.timer_minutes_spin.setEnabled(False)
        for pb in self.timer_preset_btns:
            pb.setEnabled(False)

    def _on_timer_reset(self) -> None:
        self._timer_qt.stop()
        self._timer_running = False
        self._timer_started_at = None
        self._timer_last_tick_mono = None
        self._timer_elapsed_secs = 0.0
        self._timer_notified_done = False
        self.btn_timer_start.setText("Start")
        self.timer_mode_combo.setEnabled(True)
        self._on_timer_mode_changed()

    def _on_session_timer_tick(self) -> None:
        if not self._timer_running or self._timer_last_tick_mono is None:
            return
        now_mono = time.monotonic()
        self._timer_elapsed_secs += now_mono - self._timer_last_tick_mono
        self._timer_last_tick_mono = now_mono

        if self.timer_mode_combo.currentData() == "countdown":
            target = self.timer_minutes_spin.value() * 60
            if self._timer_elapsed_secs >= target:
                self._timer_elapsed_secs = float(target)
                self._timer_running = False
                self._timer_last_tick_mono = None
                self._timer_qt.stop()
                self.btn_timer_start.setText("Start")
                self.timer_mode_combo.setEnabled(True)
                self._on_timer_mode_changed()
                if not self._timer_notified_done:
                    self._timer_notified_done = True
                    name = self.timer_name_edit.text().strip() or "Session"
                    tag = self.timer_tag_combo.currentText().strip()
                    label = f"{name} [{tag}]" if tag else name
                    send_desktop_notification("Timer Complete", f"{label} finished!")
                return

        self._update_timer_display()

    def _on_timer_finish(self) -> None:
        if self._timer_running and self._timer_last_tick_mono is not None:
            self._timer_elapsed_secs += time.monotonic() - self._timer_last_tick_mono
        self._timer_qt.stop()
        self._timer_running = False
        self._timer_last_tick_mono = None

        duration = int(round(self._timer_elapsed_secs))
        if duration < 1:
            QMessageBox.information(self, "Timer", "Run the timer for at least 1 second before saving.")
            return

        name = self.timer_name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Session Name Required", "Please enter a session name.")
            self.timer_name_edit.setFocus()
            return

        tag = self.timer_tag_combo.currentText().strip() or None
        habit_id = self.timer_habit_combo.currentData()
        mode = self.timer_mode_combo.currentData()
        target_secs = self.timer_minutes_spin.value() * 60 if mode == "countdown" else None
        ended_at = datetime.now(timezone.utc)
        started_at = self._timer_started_at or (ended_at - timedelta(seconds=duration))

        payload = TimerSessionCreate(
            name=name,
            tag=tag,
            habit_id=habit_id,
            mode=mode,
            duration_seconds=duration,
            target_seconds=target_secs,
            started_at=started_at.isoformat(),
            ended_at=ended_at.isoformat(),
        )
        self.store.create_timer_session(payload, log_to_habit=self.timer_log_habit_chk.isChecked())
        self._on_timer_reset()
        self._refresh_timer_page()

    def _delete_timer_session(self, session_id: str) -> None:
        self.store.delete_timer_session(session_id)
        self._refresh_timer_page()

    def _refresh_timer_page(self) -> None:
        # Refresh linked habit combo while preserving selection
        prev_habit = self.timer_habit_combo.currentData()
        habits = self.store.list_habits(include_archived=False)
        habit_names = {h.id: h.name for h in habits}
        self.timer_habit_combo.blockSignals(True)
        self.timer_habit_combo.clear()
        self.timer_habit_combo.addItem("None", None)
        for h in habits:
            suffix = f" ({h.unit or 'qty'})" if h.tracking_type == "quantitative" else " (bin)"
            self.timer_habit_combo.addItem(f"{h.name}{suffix}", h.id)
        if prev_habit is not None:
            idx = self.timer_habit_combo.findData(prev_habit)
            self.timer_habit_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.timer_habit_combo.blockSignals(False)

        # Refresh tag autocomplete combo while preserving current text
        cur_tag = self.timer_tag_combo.currentText()
        tags = self.store.list_timer_tags()
        self.timer_tag_combo.blockSignals(True)
        self.timer_tag_combo.clear()
        for tg in tags:
            self.timer_tag_combo.addItem(tg)
        self.timer_tag_combo.setEditText(cur_tag)
        self.timer_tag_combo.blockSignals(False)

        # Summary cards & history table
        sessions = self.store.list_timer_sessions(limit=100)
        today_str = date.today().isoformat()
        week_start_str = (date.today() - timedelta(days=6)).isoformat()

        today_secs = 0
        today_count = 0
        week_secs = 0
        for s in sessions:
            s_day = s.started_at[:10]
            if s_day == today_str:
                today_secs += s.duration_seconds
                today_count += 1
            if s_day >= week_start_str:
                week_secs += s.duration_seconds

        def _fmt_hm(sec: int) -> str:
            h, rem = divmod(sec, 3600)
            m = rem // 60
            return f"{h}h {m}m" if h else f"{m}m"

        self.timer_today_lbl.setText(_fmt_hm(today_secs))
        self.timer_count_lbl.setText(str(today_count))
        self.timer_7d_lbl.setText(_fmt_hm(week_secs))

        self.timer_table.setRowCount(len(sessions))
        for i, s in enumerate(sessions):
            self.timer_table.setRowHeight(i, 34)
            self.timer_table.setItem(i, 0, QTableWidgetItem(s.started_at[:16].replace("T", " ")))
            sess_lbl = f"{s.name} [{s.tag}]" if s.tag else s.name
            self.timer_table.setItem(i, 1, QTableWidgetItem(sess_lbl))
            self.timer_table.setItem(i, 2, QTableWidgetItem(s.mode.capitalize()))
            self.timer_table.setItem(i, 3, QTableWidgetItem(self._format_duration_hms(s.duration_seconds)))
            h_name = habit_names.get(s.habit_id, "—") if s.habit_id else "—"
            self.timer_table.setItem(i, 4, QTableWidgetItem(h_name))

            del_btn = QPushButton("Delete")
            del_btn.clicked.connect(lambda _=False, sid=s.id: self._delete_timer_session(sid))
            self.timer_table.setCellWidget(i, 5, del_btn)

    def _shift_log_date(self, delta: int) -> None:
        self.log_date_edit.setDate(self.log_date_edit.date().addDays(delta))

    def _make_empty_state(
        self,
        icon_txt: str,
        title: str,
        subtitle: str,
        action_label: str,
        action_cb,
        secondary_label: str | None = None,
        secondary_cb=None,
    ) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.setSpacing(10)
        v.setContentsMargins(32, 48, 32, 48)
        ic = QLabel(icon_txt)
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ic.setStyleSheet("font-size: 36px; background: transparent;")
        tl = QLabel(title)
        tl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tl.setStyleSheet("font-size: 16px; font-weight: 600; background: transparent;")
        sb = QLabel(subtitle)
        sb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sb.setStyleSheet("color: #8b949e; background: transparent;")
        btn_row = QHBoxLayout()
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn = QPushButton(action_label)
        btn.setProperty("primary", True)
        btn.clicked.connect(action_cb)
        btn_row.addWidget(btn)
        if secondary_label and secondary_cb is not None:
            sbtn = QPushButton(secondary_label)
            sbtn.clicked.connect(secondary_cb)
            btn_row.addWidget(sbtn)
        v.addWidget(ic)
        v.addWidget(tl)
        v.addWidget(sb)
        v.addLayout(btn_row)
        return box

    def _refresh_log_page(self) -> None:
        while self.log_list_layout.count():
            child = self.log_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self._log_row_widgets = []

        d_str = self.log_date_edit.date().toString("yyyy-MM-dd")
        all_habits = self.store.list_habits(include_archived=False)
        habits = self._filtered_habits(all_habits)
        entries = self.store.get_entries_for_date(d_str)

        if not all_habits:
            empty = self._make_empty_state(
                "📋",
                "No habits yet",
                "Create your first habit or load the 90-day demo dataset to get started.",
                "+ Create Your First Habit",
                self._on_new_habit,
                "Load Demo Data (90d)",
                self._on_load_demo,
            )
            self.log_list_layout.addWidget(empty, 1)
            return

        if not habits:
            empty = self._make_empty_state(
                "🏷️",
                "No habits match this tag",
                "Clear the tag filter in the sidebar or assign this tag to a habit.",
                "Show All Tags",
                lambda: self.tag_filter_combo.setCurrentIndex(0),
            )
            self.log_list_layout.addWidget(empty, 1)
            return

        for h in habits:
            row_frame = QFrame()
            row_frame.setProperty("card", True)
            row_lay = QHBoxLayout(row_frame)
            row_lay.setContentsMargins(12, 10, 12, 10)

            info = QVBoxLayout()
            name_lbl = QLabel(h.name)
            name_lbl.setStyleSheet("font-weight: 600; background: transparent;")
            meta_txt = f"{h.tags or 'Untagged'} · " + (
                "Binary" if h.tracking_type == "binary" else f"Baseline: {h.reference_target or '—'} {h.unit or ''}"
            )
            meta_lbl = QLabel(meta_txt)
            meta_lbl.setStyleSheet("font-size: 11px; color: #8b949e; background: transparent;")
            info.addWidget(name_lbl)
            info.addWidget(meta_lbl)
            row_lay.addLayout(info, 2)

            existing = entries.get(h.id)
            note_edit = QLineEdit(existing[1] or "" if existing else "")
            note_edit.setPlaceholderText("Optional note...")

            if h.tracking_type == "binary":
                done = existing is not None and existing[0] > 0
                tbtn = QPushButton("Completed (1)" if done else "Not logged")
                tbtn.setFixedWidth(130)
                tbtn.setProperty("toggleDone", done)
                tbtn.clicked.connect(
                    lambda checked=False, hid=h.id, is_done=done, ne=note_edit: self._toggle_binary(hid, d_str, is_done, ne.text())
                )
                row_lay.addWidget(tbtn)
                self._log_row_widgets.append((h, tbtn))
                note_edit.editingFinished.connect(
                    lambda hid=h.id, is_done=done, ne=note_edit: self._save_note_if_done(hid, d_str, is_done, ne.text())
                )
            else:
                spin = QDoubleSpinBox()
                spin.setRange(0, 100000)
                spin.setDecimals(1)
                spin.setFixedWidth(110)
                spin.setValue(existing[0] if existing else 0.0)
                if h.unit:
                    spin.setSuffix(f" {h.unit}")
                spin.valueChanged.connect(
                    lambda val, hid=h.id, ne=note_edit: self._save_quant(hid, d_str, val, ne.text())
                )
                note_edit.editingFinished.connect(
                    lambda hid=h.id, sp=spin, ne=note_edit: self._save_quant(hid, d_str, sp.value(), ne.text())
                )
                row_lay.addWidget(spin)
                self._log_row_widgets.append((h, spin))

            row_lay.addWidget(note_edit, 2)

            btn_note = QPushButton("📝")
            btn_note.setFixedWidth(36)
            btn_note.setToolTip(existing[1] if (existing and existing[1]) else "Edit journal note")
            btn_note.clicked.connect(
                lambda checked=False, hab=h, ex=existing: self._open_note_dialog(hab, d_str, ex)
            )
            row_lay.addWidget(btn_note)

            btn_ana = QPushButton("Analytics")
            btn_ana.clicked.connect(lambda checked=False, hid=h.id: self._open_habit_detail(hid))
            row_lay.addWidget(btn_ana)
            self.log_list_layout.addWidget(row_frame)

        self.log_list_layout.addStretch(1)

    def _push_undo(self, habit_id: str, d_str: str) -> None:
        prev = self.store.get_entries_for_date(d_str).get(habit_id)
        self._undo_stack.append((habit_id, d_str, prev))
        self.btn_undo_log.setEnabled(True)

    def _on_undo_log(self) -> None:
        if not self._undo_stack:
            return
        habit_id, d_str, prev = self._undo_stack.pop()
        if prev is None:
            self.store.delete_entry(habit_id, d_str)
        else:
            self.store.upsert_entry(habit_id, d_str, prev[0], prev[1])
        self.btn_undo_log.setEnabled(bool(self._undo_stack))
        self._refresh_log_page()
        self.check_notifications(send_os=False)

    def _toggle_binary(self, habit_id: str, d_str: str, is_done: bool, note: str) -> None:
        self._push_undo(habit_id, d_str)
        if is_done:
            self.store.delete_entry(habit_id, d_str)
        else:
            self.store.upsert_entry(habit_id, d_str, 1.0, note or None)
        self._refresh_log_page()
        self.check_notifications(send_os=False)

    def _save_note_if_done(self, habit_id: str, d_str: str, is_done: bool, note: str) -> None:
        if is_done:
            self.store.upsert_entry(habit_id, d_str, 1.0, note or None)

    def _open_note_dialog(self, habit: HabitOut, d_str: str, existing: tuple[float, str | None] | None) -> None:
        initial = existing[1] or "" if existing else ""
        dlg = NoteDialog(self, habit.name, d_str, initial)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            new_note = dlg.note_text() or None
            val = existing[0] if existing else (1.0 if habit.tracking_type == "binary" else 0.0)
            if val > 0 or new_note is not None:
                self._push_undo(habit.id, d_str)
                self.store.upsert_entry(habit.id, d_str, val, new_note)
                self._refresh_log_page()

    def _save_quant(self, habit_id: str, d_str: str, val: float, note: str) -> None:
        self._push_undo(habit_id, d_str)
        if val <= 0:
            self.store.delete_entry(habit_id, d_str)
        else:
            self.store.upsert_entry(habit_id, d_str, val, note or None)
        self.check_notifications(send_os=False)

    def _refresh_overview_page(self) -> None:
        ov = self.store.get_overview()
        self.overview_sub.setText(f"Rolling consistency rates and 30-day trajectories as of {ov.as_of}.")
        self.overview_table.setRowCount(len(ov.habits))
        self._overview_habit_ids = [r.habit.id for r in ov.habits]

        for row_idx, r in enumerate(ov.habits):
            h = r.habit
            self.overview_table.setRowHeight(row_idx, 38)
            self.overview_table.setItem(row_idx, 0, QTableWidgetItem(h.name))
            self.overview_table.setItem(row_idx, 1, QTableWidgetItem(f"{r.rolling_7d_rate * 100:.0f}%"))
            self.overview_table.setItem(row_idx, 2, QTableWidgetItem(f"{r.rolling_30d_rate * 100:.0f}%"))
            self.overview_table.setItem(row_idx, 3, QTableWidgetItem(f"{r.rolling_90d_rate * 100:.0f}%"))
            streak_item = QTableWidgetItem(f"{r.current_streak}d")
            if r.current_streak > 0:
                streak_item.setForeground(QColor("#3fb9a7"))
            self.overview_table.setItem(row_idx, 4, streak_item)
            self.overview_table.setItem(row_idx, 5, QTableWidgetItem(f"{r.longest_streak}d"))
            unit = h.unit or ("days" if h.tracking_type == "binary" else "")
            self.overview_table.setItem(row_idx, 6, QTableWidgetItem(f"{r.total_volume_30d:.1f} {unit}".strip()))
            sign = "+" if r.trend_per_week > 0 else ""
            trend_item = QTableWidgetItem(f"{sign}{r.trend_per_week:.2f}/wk")
            trend_item.setForeground(QColor("#3fb9a7" if r.trend_per_week >= 0 else "#d29922"))
            self.overview_table.setItem(row_idx, 7, trend_item)
            self.overview_table.setCellWidget(row_idx, 8, SparklineWidget(r.sparkline_30d))

    def _on_overview_row_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._overview_habit_ids):
            self._open_habit_detail(self._overview_habit_ids[row])

    def _open_habit_detail(self, habit_id: str) -> None:
        self.selected_habit_id = habit_id
        self._switch_page(2)

    def _set_window(self, wk: str) -> None:
        self.window_key = wk
        self._refresh_detail_page()

    def _refresh_detail_page(self) -> None:
        habits = self.store.list_habits(include_archived=False)
        if not self.selected_habit_id and habits:
            self.selected_habit_id = habits[0].id
        if not self.selected_habit_id:
            self.detail_title.setText("No Habit Selected")
            self.detail_sub.setText("Create a habit or load demo data.")
            return

        data = self.store.get_habit_analytics(self.selected_habit_id, self.window_key)
        h, s = data.habit, data.stats
        self.detail_title.setText(h.name)
        self.detail_sub.setText(
            h.description or ("Binary completion tracking" if h.tracking_type == "binary" else f"Quantitative ({h.unit or 'units'})")
        )

        while self.stats_grid.count():
            ch = self.stats_grid.takeAt(0)
            if ch.widget():
                ch.widget().deleteLater()

        unit_lbl = f" {h.unit}" if (h.tracking_type == "quantitative" and h.unit) else ""
        cards = [
            ("7D ROLLING RATE", f"{s.rolling_7d_rate * 100:.0f}%"),
            ("30D ROLLING RATE", f"{s.rolling_30d_rate * 100:.0f}%"),
            ("90D ROLLING RATE", f"{s.rolling_90d_rate * 100:.0f}%"),
            ("STREAK", f"{s.current_streak}d (best {s.longest_streak}d)"),
            ("TREND SLOPE", f"{'+' if s.trend_per_week > 0 else ''}{s.trend_per_week:.2f}{unit_lbl}/wk"),
            ("WINDOW TOTAL", f"{s.total_value:.1f}{unit_lbl or (' d' if h.tracking_type == 'binary' else '')}"),
        ]
        if h.tracking_type == "quantitative":
            cards.append(("MEDIAN (ACTIVE)", f"{s.median_value:.1f}{unit_lbl}" if s.median_value is not None else "—"))
            cards.append(("P90 (ACTIVE)", f"{s.p90_value:.1f}{unit_lbl}" if s.p90_value is not None else "—"))
        else:
            cards.append(("ACTIVE DAYS", f"{s.active_days} / {s.total_days}"))
        if s.goal_hit_rate is not None:
            cards.append(("GOAL HIT RATE", f"{s.goal_hit_rate * 100:.0f}%"))

        for idx, (lbl, val) in enumerate(cards):
            f = QFrame()
            f.setProperty("card", True)
            fl = QVBoxLayout(f)
            fl.setContentsMargins(12, 10, 12, 10)
            l1 = QLabel(lbl)
            l1.setStyleSheet("font-size: 10px; color: #8b949e; background: transparent;")
            l2 = QLabel(val)
            l2.setStyleSheet("font-size: 18px; font-weight: 600; background: transparent;")
            fl.addWidget(l1)
            fl.addWidget(l2)
            row_i, col_i = divmod(idx, 4)
            self.stats_grid.addWidget(f, row_i, col_i)

        self.ts_chart.set_data(data.series, h)
        self.wd_chart.set_data(data.weekday_breakdown, h)
        self.hm_chart.set_data(data.heatmap, h)

    def _refresh_corr_page(self, window: str) -> None:
        corr = self.store.get_correlations(window)
        self.corr_sub.setText(f"Pairwise Pearson correlation (r) from {corr.start_date} to {corr.end_date}.")
        self.corr_table.setRowCount(len(corr.pairs))
        for i, p in enumerate(corr.pairs):
            self.corr_table.setItem(i, 0, QTableWidgetItem(p.habit_a_name))
            self.corr_table.setItem(i, 1, QTableWidgetItem(p.habit_b_name))
            r_item = QTableWidgetItem(f"{p.pearson_r:.3f}" if p.pearson_r is not None else "—")
            if p.pearson_r is not None:
                if p.pearson_r >= 0.1:
                    r_item.setForeground(QColor("#3fb9a7"))
                elif p.pearson_r <= -0.1:
                    r_item.setForeground(QColor("#d29922"))
            self.corr_table.setItem(i, 2, r_item)
            self.corr_table.setItem(i, 3, QTableWidgetItem(_interpret_r(p.pearson_r)))
            self.corr_table.setItem(i, 4, QTableWidgetItem(f"{p.overlap_days}d"))

    def _refresh_notifications_page(self) -> None:
        s = self.store.get_notification_settings()
        self.notif_enabled_chk.setChecked(s.enabled)
        self.notif_desktop_chk.setChecked(s.desktop_notify_enabled)
        self.notif_missing_chk.setChecked(s.missing_daily_enabled)
        self.notif_missing_hour.setValue(s.missing_daily_after_hour)
        self.notif_missing_tpl.setText(s.missing_daily_template)
        self.notif_trend_chk.setChecked(s.trend_warning_enabled)
        self.notif_inactivity_days.setValue(s.inactivity_days_threshold)
        self.notif_trend_tpl.setText(s.trend_warning_template)
        self.notif_interval_min.setValue(s.check_interval_minutes)
        # Background & system fields
        self.sys_background_chk.setChecked(s.run_in_background)
        self.sys_boot_chk.setChecked(s.start_on_boot)
        self.sys_break_chk.setChecked(s.break_reminder_enabled)
        self.sys_break_minutes.setValue(s.break_after_minutes)
        self.sys_break_tpl.setText(s.break_reminder_template)

    def _save_notification_settings(self) -> None:
        defaults = NotificationSettings()
        s = NotificationSettings(
            enabled=self.notif_enabled_chk.isChecked(),
            desktop_notify_enabled=self.notif_desktop_chk.isChecked(),
            missing_daily_enabled=self.notif_missing_chk.isChecked(),
            missing_daily_after_hour=self.notif_missing_hour.value(),
            missing_daily_template=self.notif_missing_tpl.text().strip() or defaults.missing_daily_template,
            trend_warning_enabled=self.notif_trend_chk.isChecked(),
            inactivity_days_threshold=self.notif_inactivity_days.value(),
            trend_warning_template=self.notif_trend_tpl.text().strip() or defaults.trend_warning_template,
            check_interval_minutes=self.notif_interval_min.value(),
            run_in_background=self.sys_background_chk.isChecked(),
            start_on_boot=self.sys_boot_chk.isChecked(),
            break_reminder_enabled=self.sys_break_chk.isChecked(),
            break_after_minutes=self.sys_break_minutes.value(),
            break_reminder_template=self.sys_break_tpl.text().strip() or defaults.break_reminder_template,
        )
        self.store.save_notification_settings(s)

        # Apply autostart (XDG .desktop entry)
        import sys as _sys
        run_script = Path(_sys.argv[0]).resolve()
        try:
            set_autostart(s.start_on_boot, run_script)
        except Exception as exc:
            QMessageBox.warning(self, "Autostart Error", f"Could not update autostart entry:\n{exc}")

        # Apply background mode: hide to tray / close behaviour
        # (The window's close event will honour run_in_background)
        self._run_in_background = s.run_in_background

        # Apply screen-time timer
        if s.break_reminder_enabled:
            if not self._screentime_timer.isActive():
                self._screentime_timer.start()
        else:
            self._screentime_timer.stop()

        self._dismissed_notif_keys.clear()
        self._restart_notif_timer()
        self.check_notifications(send_os=False, force_banner=True)

    def _restart_notif_timer(self) -> None:
        s = self.store.get_notification_settings()
        self.notif_timer.stop()
        if s.enabled:
            self.notif_timer.start(s.check_interval_minutes * 60 * 1000)

    def check_notifications(self, send_os: bool = False, force_banner: bool = False) -> None:
        if force_banner:
            self._dismissed_notif_keys.clear()
        while self.notif_banner_layout.count():
            ch = self.notif_banner_layout.takeAt(0)
            if ch.widget():
                ch.widget().deleteLater()

        settings = self.store.get_notification_settings()
        items = self.store.get_active_notifications()
        visible_items = []
        for item in items:
            key = f"{item.kind}:{item.habit_id or 'all'}"
            if key not in self._dismissed_notif_keys:
                visible_items.append((key, item))
            if send_os and settings.desktop_notify_enabled and key not in self._sent_desktop_keys:
                send_desktop_notification(item.title, item.message)
                self._sent_desktop_keys.add(key)

        if not visible_items:
            self.notif_banner.setVisible(False)
            return

        self.notif_banner.setVisible(True)
        for key, item in visible_items:
            bar = QFrame()
            bar.setProperty("card", True)
            accent = "#d29922" if item.kind == "trend_warning" else "#58a6ff"
            bar.setStyleSheet(f"QFrame[card='true'] {{ border-left: 3px solid {accent}; }}")
            blay = QHBoxLayout(bar)
            blay.setContentsMargins(12, 8, 12, 8)

            lbl = QLabel(f"<b>{item.title}:</b> {item.message}")
            lbl.setWordWrap(True)
            lbl.setStyleSheet("background: transparent;")
            blay.addWidget(lbl, 1)

            if item.kind == "missing_daily":
                btn_go = QPushButton("Log Today")
                btn_go.clicked.connect(lambda: self._switch_page(0))
                blay.addWidget(btn_go)
            elif item.habit_id:
                btn_view = QPushButton("Open")
                btn_view.clicked.connect(lambda checked=False, hid=item.habit_id: self._open_habit_detail(hid))
                btn_mute = QPushButton("Mute Habit")
                btn_mute.clicked.connect(lambda checked=False, hid=item.habit_id: self._mute_habit_notifications(hid))
                blay.addWidget(btn_view)
                blay.addWidget(btn_mute)

            btn_dismiss = QPushButton("Dismiss")
            btn_dismiss.clicked.connect(lambda checked=False, k=key: self._dismiss_notification(k))
            blay.addWidget(btn_dismiss)
            self.notif_banner_layout.addWidget(bar)

    def _dismiss_notification(self, key: str) -> None:
        self._dismissed_notif_keys.add(key)
        self.check_notifications(send_os=False)

    def _mute_habit_notifications(self, habit_id: str) -> None:
        self.store.update_habit(habit_id, HabitUpdate(notifications_enabled=False))
        self.check_notifications(send_os=False)

    def _refresh_settings_page(self) -> None:
        archived = [h for h in self.store.list_habits(include_archived=True) if h.archived_at is not None]
        self.archived_table.setRowCount(len(archived))
        for i, h in enumerate(archived):
            self.archived_table.setRowHeight(i, 36)
            self.archived_table.setItem(i, 0, QTableWidgetItem(h.name))
            self.archived_table.setItem(i, 1, QTableWidgetItem(h.category or h.tracking_type))
            b_res = QPushButton("Restore")
            b_res.clicked.connect(lambda checked=False, hid=h.id: self._restore_habit(hid))
            b_del = QPushButton("Delete")
            b_del.setProperty("danger", True)
            b_del.clicked.connect(lambda checked=False, hid=h.id: self._delete_habit(hid))
            self.archived_table.setCellWidget(i, 2, b_res)
            self.archived_table.setCellWidget(i, 3, b_del)

    # ---------- Modals & File Actions ----------
    def _on_sidebar_habit_clicked(self, item: QListWidgetItem) -> None:
        self._open_habit_detail(item.data(Qt.ItemDataRole.UserRole))

    def _on_new_habit(self) -> None:
        dlg = HabitDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            created = self.store.create_habit(dlg.get_create_payload())
            self.selected_habit_id = created.id
            self._refresh_sidebar()
            self._refresh_current_page()

    def _on_edit_selected_habit(self) -> None:
        if not self.selected_habit_id:
            return
        habits = [h for h in self.store.list_habits(include_archived=True) if h.id == self.selected_habit_id]
        if not habits:
            return
        dlg = HabitDialog(self, habits[0])
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.store.update_habit(self.selected_habit_id, dlg.get_update_payload())
            self._refresh_sidebar()
            self._refresh_detail_page()

    def _on_archive_selected_habit(self) -> None:
        if not self.selected_habit_id:
            return
        self.store.update_habit(self.selected_habit_id, HabitUpdate(archived=True))
        self.selected_habit_id = None
        self._refresh_sidebar()
        self._switch_page(1)

    def _restore_habit(self, habit_id: str) -> None:
        self.store.update_habit(habit_id, HabitUpdate(archived=False))
        self._refresh_sidebar()
        self._refresh_settings_page()

    def _delete_habit(self, habit_id: str) -> None:
        self.store.delete_habit(habit_id)
        self._refresh_sidebar()
        self._refresh_settings_page()

    def _on_load_demo(self) -> None:
        self.store.seed_demo()
        self._refresh_sidebar()
        self._switch_page(1)

    def _on_export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "habit-analytics-export.csv", "CSV (*.csv)")
        if path:
            self.store.export_csv(Path(path))

    def _on_export_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export JSON", "habit-analytics-export.json", "JSON (*.json)")
        if path:
            self.store.export_json(Path(path))

    def _on_import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import JSON", "", "JSON (*.json)")
        if path:
            h_cnt, e_cnt = self.store.import_json(Path(path))
            QMessageBox.information(self, "Import Complete", f"Imported {h_cnt} habits and {e_cnt} entries.")
            self._refresh_sidebar()
            self._refresh_settings_page()

    # ---------- Window lifecycle ----------
    def closeEvent(self, event) -> None:  # type: ignore[override]
        """If background mode is on, hide to background instead of quitting."""
        s = self.store.get_notification_settings()
        if getattr(self, "_run_in_background", s.run_in_background):
            event.ignore()
            self.hide()
            send_desktop_notification(
                "Habit Analytics",
                "Still running in the background. Click the tray icon to reopen.",
            )
        else:
            # Persist screen time before closing
            self.store.save_today_screen_seconds(self._screentime.daily_seconds)
            event.accept()


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Habit Analytics desktop app")
    parser.add_argument("--minimized", action="store_true", help="Start minimised (for autostart)")
    args, _ = parser.parse_known_args()

    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)
    app.setQuitOnLastWindowClosed(False)  # allow background running
    win = MainWindow()
    if args.minimized:
        win.showMinimized()
    else:
        win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
