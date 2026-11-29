from __future__ import annotations

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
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
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.models import HabitCreate, HabitOut, HabitUpdate
from desktop.charts import HeatmapWidget, SparklineWidget, TimeSeriesWidget, WeekdayChartWidget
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

        self.category_edit = QLineEdit(habit.category or "" if habit else "")
        self.unit_edit = QLineEdit(habit.unit or "" if habit else "")
        self.unit_edit.setPlaceholderText("min, pages, km...")

        self.target_spin = QDoubleSpinBox()
        self.target_spin.setRange(0, 100000)
        self.target_spin.setDecimals(2)
        self.target_spin.setSpecialValueText("None")
        self.target_spin.setValue(habit.reference_target if habit and habit.reference_target else 0)

        self.days_spin = QSpinBox()
        self.days_spin.setRange(1, 7)
        self.days_spin.setValue(habit.target_days_per_week if habit else 7)

        self.desc_edit = QTextEdit(habit.description or "" if habit else "")
        self.desc_edit.setMaximumHeight(70)

        form.addRow("Name:", self.name_edit)
        form.addRow("Tracking Type:", self.type_combo)
        form.addRow("Category:", self.category_edit)
        form.addRow("Unit (quant):", self.unit_edit)
        form.addRow("Reference Target:", self.target_spin)
        form.addRow("Target Days / Week:", self.days_spin)
        form.addRow("Description:", self.desc_edit)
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
        return HabitCreate(
            name=self.name_edit.text().strip(),
            tracking_type=t,  # type: ignore[arg-type]
            category=self.category_edit.text().strip() or None,
            unit=self.unit_edit.text().strip() or None if t == "quantitative" else None,
            reference_target=ref,
            target_days_per_week=self.days_spin.value(),
            description=self.desc_edit.toPlainText().strip() or None,
        )

    def get_update_payload(self) -> HabitUpdate:
        t = self.type_combo.currentText()
        ref = self.target_spin.value() if (t == "quantitative" and self.target_spin.value() > 0) else None
        return HabitUpdate(
            name=self.name_edit.text().strip(),
            category=self.category_edit.text().strip() or None,
            unit=self.unit_edit.text().strip() or None if t == "quantitative" else None,
            reference_target=ref,
            target_days_per_week=self.days_spin.value(),
            description=self.desc_edit.toPlainText().strip() or None,
        )


class MainWindow(QMainWindow):
    def __init__(self, store: HabitStore | None = None) -> None:
        super().__init__()
        self.store = store or HabitStore()
        self.selected_habit_id: str | None = None
        self.window_key: str = "30d"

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

        title_lbl = QLabel("Habit Analytics")
        title_lbl.setStyleSheet("font-size: 16px; font-weight: 700; background: transparent;")
        sub_lbl = QLabel("Measurement & Development")
        sub_lbl.setStyleSheet("font-size: 11px; color: #8b949e; background: transparent;")
        sb_layout.addWidget(title_lbl)
        sb_layout.addWidget(sub_lbl)

        self.nav_group = QButtonGroup(self)
        self.nav_buttons: dict[int, QPushButton] = {}
        for idx, label in enumerate(["Daily Log", "Overview", "Habit Detail", "Correlations", "Data & Archive"]):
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

        self.sidebar_habits = QListWidget()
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

        # Main stacked pages
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack, 1)

        self.page_log = self._build_log_page()
        self.page_overview = self._build_overview_page()
        self.page_detail = self._build_detail_page()
        self.page_corr = self._build_corr_page()
        self.page_settings = self._build_settings_page()

        for p in [self.page_log, self.page_overview, self.page_detail, self.page_corr, self.page_settings]:
            self.stack.addWidget(p)

        self._refresh_sidebar()
        self._refresh_current_page()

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

        self.overview_table = QTableWidget(0, 7)
        self.overview_table.setHorizontalHeaderLabels(
            ["Habit", "7d Rate", "30d Rate", "90d Rate", "30d Volume", "Trend", "Last 30 Days"]
        )
        self.overview_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 7):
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

        btn_edit = QPushButton("Edit")
        btn_edit.clicked.connect(self._on_edit_selected_habit)
        btn_arch = QPushButton("Archive")
        btn_arch.setProperty("danger", True)
        btn_arch.clicked.connect(self._on_archive_selected_habit)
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

    # ---------- Refresh & Actions ----------
    def _switch_page(self, idx: int) -> None:
        self.nav_buttons[idx].setChecked(True)
        self.stack.setCurrentIndex(idx)
        self._refresh_current_page()

    def _refresh_sidebar(self) -> None:
        habits = self.store.list_habits(include_archived=False)
        if not self.selected_habit_id and habits:
            self.selected_habit_id = habits[0].id
        self.sidebar_habits.clear()
        for h in habits:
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
            self._refresh_settings_page()

    def _shift_log_date(self, delta: int) -> None:
        self.log_date_edit.setDate(self.log_date_edit.date().addDays(delta))

    def _refresh_log_page(self) -> None:
        while self.log_list_layout.count():
            child = self.log_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        d_str = self.log_date_edit.date().toString("yyyy-MM-dd")
        habits = self.store.list_habits(include_archived=False)
        entries = self.store.get_entries_for_date(d_str)

        if not habits:
            empty = QLabel("No habits yet. Click '+ New Habit' or 'Load Demo Data (90d)' in the sidebar.")
            empty.setStyleSheet("color: #8b949e; padding: 24px;")
            self.log_list_layout.addWidget(empty)
            self.log_list_layout.addStretch(1)
            return

        for h in habits:
            row_frame = QFrame()
            row_frame.setProperty("card", True)
            row_lay = QHBoxLayout(row_frame)
            row_lay.setContentsMargins(12, 10, 12, 10)

            info = QVBoxLayout()
            name_lbl = QLabel(h.name)
            name_lbl.setStyleSheet("font-weight: 600; background: transparent;")
            meta_txt = f"{h.category or 'Uncategorized'} · " + (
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

            row_lay.addWidget(note_edit, 2)

            btn_ana = QPushButton("Analytics")
            btn_ana.clicked.connect(lambda checked=False, hid=h.id: self._open_habit_detail(hid))
            row_lay.addWidget(btn_ana)
            self.log_list_layout.addWidget(row_frame)

        self.log_list_layout.addStretch(1)

    def _toggle_binary(self, habit_id: str, d_str: str, is_done: bool, note: str) -> None:
        if is_done:
            self.store.delete_entry(habit_id, d_str)
        else:
            self.store.upsert_entry(habit_id, d_str, 1.0, note or None)
        self._refresh_log_page()

    def _save_note_if_done(self, habit_id: str, d_str: str, is_done: bool, note: str) -> None:
        if is_done:
            self.store.upsert_entry(habit_id, d_str, 1.0, note or None)

    def _save_quant(self, habit_id: str, d_str: str, val: float, note: str) -> None:
        if val <= 0:
            self.store.delete_entry(habit_id, d_str)
        else:
            self.store.upsert_entry(habit_id, d_str, val, note or None)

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
            unit = h.unit or ("days" if h.tracking_type == "binary" else "")
            self.overview_table.setItem(row_idx, 4, QTableWidgetItem(f"{r.total_volume_30d:.1f} {unit}".strip()))
            sign = "+" if r.trend_per_week > 0 else ""
            trend_item = QTableWidgetItem(f"{sign}{r.trend_per_week:.2f}/wk")
            trend_item.setForeground(QColor("#3fb9a7" if r.trend_per_week >= 0 else "#d29922"))
            self.overview_table.setItem(row_idx, 5, trend_item)
            self.overview_table.setCellWidget(row_idx, 6, SparklineWidget(r.sparkline_30d))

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
            ("TREND SLOPE", f"{'+' if s.trend_per_week > 0 else ''}{s.trend_per_week:.2f}{unit_lbl}/wk"),
            ("WINDOW TOTAL", f"{s.total_value:.1f}{unit_lbl or (' d' if h.tracking_type == 'binary' else '')}"),
        ]
        if h.tracking_type == "quantitative":
            cards.append(("MEDIAN (ACTIVE)", f"{s.median_value:.1f}{unit_lbl}" if s.median_value is not None else "—"))
            cards.append(("P90 (ACTIVE)", f"{s.p90_value:.1f}{unit_lbl}" if s.p90_value is not None else "—"))
        else:
            cards.append(("ACTIVE DAYS", f"{s.active_days} / {s.total_days}"))

        for col, (lbl, val) in enumerate(cards):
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
            self.stats_grid.addWidget(f, 0, col)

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


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
