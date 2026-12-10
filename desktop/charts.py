from __future__ import annotations

from datetime import date
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QSizePolicy, QToolTip, QWidget

from app.models import DailySeriesPoint, HabitOut, HeatmapCell, WeekdayStat


BG_CARD = QColor("#161b22")
GRID_LINE = QColor("#232a34")
TEXT_MUTED = QColor("#8b949e")
BAR_BLUE = QColor(88, 166, 255, 110)
BAR_EMPTY = QColor(255, 255, 255, 12)
LINE_7D = QColor("#3fb9a7")
LINE_30D = QColor("#8b949e")
TARGET_AMBER = QColor("#d29922")
ACCENT_BLUE = QColor("#58a6ff")


def set_chart_theme(theme: str) -> None:
    """Update shared chart palette colors for 'dark' or 'light' theme."""
    global BG_CARD, GRID_LINE, TEXT_MUTED, BAR_BLUE, BAR_EMPTY, LINE_7D, LINE_30D, TARGET_AMBER, ACCENT_BLUE
    if theme == "light":
        BG_CARD = QColor("#ffffff")
        GRID_LINE = QColor("#d8dee4")
        TEXT_MUTED = QColor("#656d76")
        BAR_BLUE = QColor(9, 105, 218, 120)
        BAR_EMPTY = QColor(0, 0, 0, 14)
        LINE_7D = QColor("#1a7f37")
        LINE_30D = QColor("#656d76")
        TARGET_AMBER = QColor("#9a6700")
        ACCENT_BLUE = QColor("#0969da")
    else:
        BG_CARD = QColor("#161b22")
        GRID_LINE = QColor("#232a34")
        TEXT_MUTED = QColor("#8b949e")
        BAR_BLUE = QColor(88, 166, 255, 110)
        BAR_EMPTY = QColor(255, 255, 255, 12)
        LINE_7D = QColor("#3fb9a7")
        LINE_30D = QColor("#8b949e")
        TARGET_AMBER = QColor("#d29922")
        ACCENT_BLUE = QColor("#58a6ff")


class TimeSeriesWidget(QWidget):
    """Native QPainter time-series bar + 7d/30d moving-average chart."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._series: list[DailySeriesPoint] = []
        self._habit: HabitOut | None = None
        self._bar_rects: list[tuple[QRectF, DailySeriesPoint]] = []
        self.setMinimumHeight(250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)

    def set_data(self, series: list[DailySeriesPoint], habit: HabitOut) -> None:
        self._series = series
        self._habit = habit
        self.update()

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        for rect, pt in self._bar_rects:
            if rect.left() <= pos.x() <= rect.right():
                if self._habit and self._habit.tracking_type == "binary":
                    val_str = "Completed" if pt.value > 0 else "Not done"
                    avg_str = f"{pt.rolling_7d * 100:.0f}%"
                else:
                    unit = f" {self._habit.unit}" if self._habit and self._habit.unit else ""
                    val_str = f"{pt.value:.2f}{unit}"
                    avg_str = f"{pt.rolling_7d:.2f}{unit}"
                QToolTip.showText(
                    event.globalPosition().toPoint(),
                    f"{pt.date}\nValue: {val_str}\n7d avg: {avg_str}",
                    self,
                )
                return
        QToolTip.hideText()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), BG_CARD)

        if not self._series or not self._habit:
            painter.setPen(TEXT_MUTED)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No data in window")
            return

        w, h = self.width(), self.height()
        pad_l, pad_r, pad_t, pad_b = 48, 16, 16, 28
        plot_w = max(10, w - pad_l - pad_r)
        plot_h = max(10, h - pad_t - pad_b)

        is_bin = self._habit.tracking_type == "binary"
        max_data = max(
            [1.0]
            + [max(p.value, p.rolling_7d, p.rolling_30d) for p in self._series]
            + ([self._habit.reference_target] if self._habit.reference_target else [])
            + ([self._habit.daily_goal] if self._habit.daily_goal else [])
        )
        y_max = 1.05 if is_bin else max_data * 1.12

        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)

        # Horizontal grid & labels
        ticks = [0.0, 0.5, 1.0] if is_bin else [0.0, y_max * 0.25, y_max * 0.5, y_max * 0.75, y_max]
        for t in ticks:
            y = pad_t + plot_h - (t / y_max) * plot_h
            painter.setPen(QPen(GRID_LINE, 1))
            painter.drawLine(QPointF(pad_l, y), QPointF(w - pad_r, y))
            painter.setPen(TEXT_MUTED)
            lbl = f"{round(t * 100)}%" if is_bin else f"{t:.1f}".rstrip("0").rstrip(".")
            painter.drawText(QRectF(0, y - 8, pad_l - 6, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, lbl)

        # Reference target line (amber dashed)
        if self._habit.reference_target and self._habit.reference_target > 0:
            ty = pad_t + plot_h - (self._habit.reference_target / y_max) * plot_h
            pen = QPen(TARGET_AMBER, 1.3, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(QPointF(pad_l, ty), QPointF(w - pad_r, ty))

        # Daily goal line (solid green)
        if self._habit.daily_goal and self._habit.daily_goal > 0:
            gy = pad_t + plot_h - (self._habit.daily_goal / y_max) * plot_h
            painter.setPen(QPen(QColor("#3fb950"), 1.6, Qt.PenStyle.SolidLine))
            painter.drawLine(QPointF(pad_l, gy), QPointF(w - pad_r, gy))

        # Bars
        n = len(self._series)
        step = plot_w / n
        bar_w = max(2.0, min(18.0, step * 0.65))
        self._bar_rects = []

        for i, pt in enumerate(self._series):
            x = pad_l + i * step + (step - bar_w) / 2.0
            bh = (pt.value / y_max) * plot_h
            y = pad_t + plot_h - bh
            rect = QRectF(x, y, bar_w, max(0.0, bh))
            painter.fillRect(rect, BAR_BLUE if pt.value > 0 else BAR_EMPTY)
            self._bar_rects.append((QRectF(pad_l + i * step, pad_t, step, plot_h), pt))

        # 30d & 7d moving average lines
        def draw_curve(key: str, pen: QPen) -> None:
            path = QPainterPath()
            for i, pt in enumerate(self._series):
                cx = pad_l + i * step + step / 2.0
                val = getattr(pt, key)
                cy = pad_t + plot_h - (val / y_max) * plot_h
                if i == 0:
                    path.moveTo(cx, cy)
                else:
                    path.lineTo(cx, cy)
            painter.setPen(pen)
            painter.drawPath(path)

        draw_curve("rolling_30d", QPen(LINE_30D, 1.6, Qt.PenStyle.DashLine))
        draw_curve("rolling_7d", QPen(LINE_7D, 2.2))

        # X-axis date labels
        painter.setPen(TEXT_MUTED)
        for idx in sorted({0, n // 2, n - 1}):
            cx = pad_l + idx * step + step / 2.0
            painter.drawText(QRectF(cx - 40, h - 22, 80, 18), Qt.AlignmentFlag.AlignCenter, self._series[idx].date)


class WeekdayChartWidget(QWidget):
    """Native QPainter Mon-Sun adherence / mean bar chart."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._breakdown: list[WeekdayStat] = []
        self._habit: HabitOut | None = None
        self._rects: list[tuple[QRectF, WeekdayStat, float]] = []
        self.setMinimumHeight(250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)

    def set_data(self, breakdown: list[WeekdayStat], habit: HabitOut) -> None:
        self._breakdown = breakdown
        self._habit = habit
        self.update()

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        for rect, b, val in self._rects:
            if rect.contains(pos):
                if self._habit and self._habit.tracking_type == "binary":
                    txt = f"{b.label}: {val:.0f}% adherence"
                else:
                    unit = f" {self._habit.unit}" if self._habit and self._habit.unit else ""
                    txt = f"{b.label}: {val:.1f}{unit} avg"
                QToolTip.showText(event.globalPosition().toPoint(), txt, self)
                return
        QToolTip.hideText()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), BG_CARD)

        if not self._breakdown or not self._habit:
            return

        w, h = self.width(), self.height()
        pad_l, pad_r, pad_t, pad_b = 20, 16, 16, 28
        plot_w = max(10, w - pad_l - pad_r)
        plot_h = max(10, h - pad_t - pad_b)

        is_bin = self._habit.tracking_type == "binary"
        vals = [b.adherence_rate * 100.0 if is_bin else b.mean_value for b in self._breakdown]
        y_max = 100.0 if is_bin else max([1.0] + vals) * 1.15

        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)

        step = plot_w / 7.0
        bar_w = step * 0.56
        self._rects = []

        for i, (b, val) in enumerate(zip(self._breakdown, vals)):
            x = pad_l + i * step + (step - bar_w) / 2.0
            bh = max(2.0, (val / y_max) * plot_h)
            y = pad_t + plot_h - bh
            col = QColor(ACCENT_BLUE)
            col.setAlpha(205 if val > 0 else 38)
            painter.fillRect(QRectF(x, y, bar_w, bh), col)
            self._rects.append((QRectF(pad_l + i * step, pad_t, step, plot_h), b, val))

            painter.setPen(TEXT_MUTED)
            painter.drawText(QRectF(x - 6, h - 22, bar_w + 12, 18), Qt.AlignmentFlag.AlignCenter, b.label)


class HeatmapWidget(QWidget):
    """Native QPainter 365-day calendar intensity matrix."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._cells: list[HeatmapCell] = []
        self._habit: HabitOut | None = None
        self._rects: list[tuple[QRectF, HeatmapCell]] = []
        self.setMinimumHeight(130)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)

    def set_data(self, cells: list[HeatmapCell], habit: HabitOut) -> None:
        self._cells = cells
        self._habit = habit
        self.update()

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        for rect, cell in self._rects:
            if rect.contains(pos):
                if self._habit and self._habit.tracking_type == "binary":
                    val_str = "Completed" if cell.value > 0 else "Not done"
                else:
                    unit = f" {self._habit.unit}" if self._habit and self._habit.unit else ""
                    val_str = f"{cell.value:.2f}{unit}"
                note_suffix = f"\n📝 {cell.note}" if cell.note else ""
                QToolTip.showText(event.globalPosition().toPoint(), f"{cell.date}\n{val_str}{note_suffix}", self)
                return
        QToolTip.hideText()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), BG_CARD)

        if not self._cells:
            return

        first_d = date.fromisoformat(self._cells[0].date)
        start_offset = first_d.weekday()  # Mon=0 .. Sun=6
        total_slots = start_offset + len(self._cells)
        weeks = (total_slots + 6) // 7

        avail_w = max(200, self.width() - 34)
        step = max(8.0, min(16.0, avail_w / max(1, weeks)))
        cell_sz = max(6.0, step - 3.0)

        font = QFont()
        font.setPointSize(7)
        painter.setFont(font)
        painter.setPen(TEXT_MUTED)
        for row, lbl in [(0, "M"), (2, "W"), (4, "F"), (6, "S")]:
            painter.drawText(QRectF(2, 6 + row * step, 18, cell_sz), Qt.AlignmentFlag.AlignCenter, lbl)

        self._rects = []
        for idx, cell in enumerate(self._cells):
            slot = idx + start_offset
            col = slot // 7
            row = slot % 7
            x = 24 + col * step
            y = 6 + row * step
            rect = QRectF(x, y, cell_sz, cell_sz)
            if cell.intensity > 0:
                alpha = int(65 + cell.intensity * 190)
                color = QColor(63, 185, 167, alpha)
            else:
                color = QColor("#1b212a")
            painter.fillRect(rect, color)
            self._rects.append((rect, cell))


class SparklineWidget(QWidget):
    """Compact 30-day inline sparkline for the Overview table."""

    def __init__(self, values: list[float], parent=None) -> None:
        super().__init__(parent)
        self._values = values
        self.setFixedSize(120, 26)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        if not self._values:
            return
        w, h = self.width(), self.height()
        max_v = max([1.0] + self._values)
        step = w / len(self._values)
        bar_w = max(1.5, step - 1.0)
        for i, v in enumerate(self._values):
            bh = max(1.5, (v / max_v) * (h - 4))
            rect = QRectF(i * step, h - 2 - bh, bar_w, bh)
            painter.fillRect(rect, LINE_7D if v > 0 else QColor("#252c37"))
