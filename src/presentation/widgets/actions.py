"""Action buttons (Swap with smooth rotation, Refresh, and primary Convert CTA)."""

from __future__ import annotations

from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QPaintEvent
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QPushButton, QWidget

from src.presentation.resources.icons.manifest import get_action_icon_path
from src.presentation.styles.tokens import COMPONENTS, PRIMITIVES
from src.presentation.widgets.svg_helpers import load_action_icon


class SwapButton(QPushButton):
    """Tactile circular swap button with smooth 180-degree SVG rotation animation."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SwapButton")
        size = COMPONENTS.swap_button_size
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Поменять исходную и целевую валюты местами")
        self.setAccessibleName("Поменять валюты местами")

        self._rotation_angle: float = 0.0
        self._renderer = QSvgRenderer(str(get_action_icon_path("swap")))
        self._animation = QPropertyAnimation(self, b"rotationAngle", self)
        self._animation.setDuration(PRIMITIVES.duration_normal)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.clicked.connect(self._animate_swap)

    def get_rotation_angle(self) -> float:
        return self._rotation_angle

    def set_rotation_angle(self, angle: float) -> None:
        self._rotation_angle = angle
        self.update()

    rotationAngle = Property(float, get_rotation_angle, set_rotation_angle)  # noqa: N815

    def _animate_swap(self) -> None:
        self._animation.stop()
        start = self._rotation_angle % 360.0
        self._animation.setStartValue(start)
        self._animation.setEndValue(start + 180.0)
        self._animation.start()

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if not self._renderer.isValid():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        if not self.isEnabled():
            painter.setOpacity(0.45)

        center = self.rect().center()
        painter.translate(center.x() + 0.5, center.y() + 0.5)
        painter.rotate(self._rotation_angle)
        icon_size = 20.0
        target = QRectF(-icon_size / 2.0, -icon_size / 2.0, icon_size, icon_size)
        self._renderer.render(painter, target)
        painter.end()


class RefreshButton(QPushButton):
    """Secondary action button to fetch fresh exchange rates from BNM."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Обновить", parent)
        self.setObjectName("RefreshButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(36)
        self.setIcon(load_action_icon("refresh", 16))
        self.setIconSize(QSize(16, 16))
        self.setAccessibleName("Обновить курсы валют BNM")

    def set_loading(self, loading: bool) -> None:
        self.setEnabled(not loading)
        self.setText("Обновление..." if loading else "Обновить")


class ConvertButton(QPushButton):
    """Primary teal CTA button for executing conversion."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Конвертировать", parent)
        self.setObjectName("ConvertButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(COMPONENTS.button_height)
        self.setMinimumWidth(164)
        self.setAccessibleName("Выполнить конвертацию")
