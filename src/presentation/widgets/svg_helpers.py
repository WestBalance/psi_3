"""Shared SVG icon and pixmap rendering helpers for Presentation widgets."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from src.presentation.resources.icons.manifest import (
    get_action_icon_path,
    get_flag_icon_path,
)


def render_svg_pixmap(svg_path: Path, width: int, height: int) -> QPixmap:
    """Render an SVG file into a crisp high-DPI QPixmap."""
    renderer = QSvgRenderer(str(svg_path))
    pixmap = QPixmap(QSize(width, height))
    pixmap.fill(Qt.GlobalColor.transparent)
    if renderer.isValid():
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        renderer.render(painter)
        painter.end()
    return pixmap


def load_action_icon(name: str, size: int = 18) -> QIcon:
    """Load an action SVG as a QIcon."""
    path = get_action_icon_path(name)
    return QIcon(render_svg_pixmap(path, size, size))


def load_flag_pixmap(flag_key: str | None, width: int = 28, height: int = 20) -> QPixmap:
    """Load an unambiguous currency flag SVG or generic globe fallback."""
    path = get_flag_icon_path(flag_key)
    return render_svg_pixmap(path, width, height)
