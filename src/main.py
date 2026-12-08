"""Application entry point for CurrencyFlow desktop application."""

from __future__ import annotations

import sys

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from src.application.container import create_default_container
from src.presentation.main_window import MainWindow
from src.presentation.styles.tokens import SEMANTICS, load_stylesheet
from src.presentation.view_models.converter_view_model import ConverterViewModel
from src.presentation.workers.rate_refresh_worker import RateRefreshController


def _build_dark_palette() -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(SEMANTICS.bg_canvas))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(SEMANTICS.text_primary))
    palette.setColor(QPalette.ColorRole.Base, QColor(SEMANTICS.bg_surface_recessed))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(SEMANTICS.bg_surface))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(SEMANTICS.bg_surface_elevated))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(SEMANTICS.text_primary))
    palette.setColor(QPalette.ColorRole.Text, QColor(SEMANTICS.text_primary))
    palette.setColor(QPalette.ColorRole.Button, QColor(SEMANTICS.bg_surface_elevated))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(SEMANTICS.text_primary))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(SEMANTICS.accent_default))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(SEMANTICS.accent_fg))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(SEMANTICS.text_muted))
    return palette


def main() -> int:
    """Create Qt application, wire dependencies via DI container, and launch MainWindow."""
    app = QApplication(sys.argv)
    app.setApplicationName("CurrencyFlow")
    app.setOrganizationName("CurrencyFlow")
    app.setStyle("Fusion")
    app.setPalette(_build_dark_palette())
    app.setStyleSheet(load_stylesheet())

    container = create_default_container()
    view_model = ConverterViewModel(container)
    refresh_controller = RateRefreshController(container.refresh_rates)
    window = MainWindow(view_model=view_model, refresh_controller=refresh_controller)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
