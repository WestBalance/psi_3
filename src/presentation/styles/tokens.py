"""Three-layer design token system for CurrencyFlow (PySide6 / QSS).

Follows the three-layer architecture:
1. PrimitiveTokens: raw color, spacing, typography, radius, and motion values.
2. SemanticTokens: purpose-based aliases referencing primitives.
3. ComponentTokens: component-specific values referencing semantic tokens.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from string import Template


@dataclass(frozen=True, slots=True)
class PrimitiveTokens:
    """Raw visual constants (never referenced directly by widgets)."""

    # Slate / Navy surface scale (dark mode)
    slate_950: str = "#101620"
    slate_900: str = "#151D2B"
    slate_850: str = "#1C2533"
    slate_800: str = "#232E40"
    slate_750: str = "#2A374C"
    slate_700: str = "#334155"
    slate_500: str = "#64748B"
    slate_400: str = "#94A3B8"
    slate_100: str = "#F1F5F9"

    # Teal accent scale
    teal_300: str = "#5EEAD4"
    teal_400: str = "#2DD4BF"
    teal_500: str = "#14B8A6"
    teal_950: str = "#112D32"
    ink_dark: str = "#091318"

    # Semantic status hues
    emerald_400: str = "#34D399"
    emerald_bg: str = "rgba(52, 211, 153, 0.14)"
    emerald_border: str = "rgba(52, 211, 153, 0.35)"

    amber_400: str = "#FBBF24"
    amber_bg: str = "rgba(251, 191, 36, 0.13)"
    amber_border: str = "rgba(251, 191, 36, 0.38)"

    rose_400: str = "#F87171"
    rose_bg: str = "rgba(248, 113, 113, 0.13)"
    rose_border: str = "rgba(248, 113, 113, 0.40)"

    sky_400: str = "#38BDF8"
    sky_bg: str = "rgba(56, 189, 248, 0.13)"
    sky_border: str = "rgba(56, 189, 248, 0.35)"

    # Spacing (4px base grid)
    space_1: int = 4
    space_2: int = 8
    space_3: int = 12
    space_4: int = 16
    space_5: int = 20
    space_6: int = 24
    space_8: int = 32

    # Radii
    radius_sm: int = 8
    radius_md: int = 12
    radius_lg: int = 16
    radius_pill: int = 999

    # Typography
    font_family_ui: str = '"Segoe UI Variable Text", "Segoe UI", "Inter", sans-serif'
    font_family_numeric: str = '"Segoe UI Variable Display", "Segoe UI", "Inter", sans-serif'
    font_size_xs: int = 11
    font_size_sm: int = 12
    font_size_base: int = 14
    font_size_md: int = 15
    font_size_lg: int = 18
    font_size_xl: int = 22
    font_size_amount: int = 28
    font_size_result: int = 30

    # Motion durations (ms)
    duration_fast: int = 120
    duration_normal: int = 200
    duration_slow: int = 300


PRIMITIVES = PrimitiveTokens()


@dataclass(frozen=True, slots=True)
class SemanticTokens:
    """Purpose-driven aliases over PrimitiveTokens."""

    bg_canvas: str = PRIMITIVES.slate_950
    bg_surface: str = PRIMITIVES.slate_850
    bg_surface_recessed: str = PRIMITIVES.slate_900
    bg_surface_elevated: str = PRIMITIVES.slate_800
    bg_surface_hover: str = PRIMITIVES.slate_750

    border_subtle: str = "#263347"
    border_strong: str = PRIMITIVES.slate_700
    border_focus: str = PRIMITIVES.teal_300
    border_error: str = PRIMITIVES.rose_400

    text_primary: str = PRIMITIVES.slate_100
    text_secondary: str = PRIMITIVES.slate_400
    text_muted: str = PRIMITIVES.slate_500
    text_accent: str = PRIMITIVES.teal_300

    accent_default: str = PRIMITIVES.teal_300
    accent_hover: str = PRIMITIVES.teal_400
    accent_pressed: str = PRIMITIVES.teal_500
    accent_tint: str = PRIMITIVES.teal_950
    accent_fg: str = PRIMITIVES.ink_dark

    status_success_fg: str = PRIMITIVES.emerald_400
    status_success_bg: str = PRIMITIVES.emerald_bg
    status_success_border: str = PRIMITIVES.emerald_border

    status_warning_fg: str = PRIMITIVES.amber_400
    status_warning_bg: str = PRIMITIVES.amber_bg
    status_warning_border: str = PRIMITIVES.amber_border

    status_error_fg: str = PRIMITIVES.rose_400
    status_error_bg: str = PRIMITIVES.rose_bg
    status_error_border: str = PRIMITIVES.rose_border

    status_info_fg: str = PRIMITIVES.sky_400
    status_info_bg: str = PRIMITIVES.sky_bg
    status_info_border: str = PRIMITIVES.sky_border


SEMANTICS = SemanticTokens()


@dataclass(frozen=True, slots=True)
class ComponentTokens:
    """Component-level measurements and surface tokens."""

    window_min_width: int = 480
    window_min_height: int = 600
    window_default_width: int = 640
    window_default_height: int = 640
    content_max_width: int = 720

    card_bg: str = SEMANTICS.bg_surface
    card_border: str = SEMANTICS.border_subtle
    card_radius: int = PRIMITIVES.radius_lg
    card_padding: int = PRIMITIVES.space_5

    input_bg: str = SEMANTICS.bg_surface_recessed
    input_border: str = SEMANTICS.border_subtle
    input_border_hover: str = SEMANTICS.border_strong
    input_border_focus: str = SEMANTICS.border_focus
    input_border_error: str = SEMANTICS.border_error
    input_radius: int = PRIMITIVES.radius_md
    input_height: int = 56

    button_primary_bg: str = SEMANTICS.accent_default
    button_primary_hover: str = SEMANTICS.accent_hover
    button_primary_pressed: str = SEMANTICS.accent_pressed
    button_primary_fg: str = SEMANTICS.accent_fg
    button_disabled_bg: str = SEMANTICS.bg_surface_elevated
    button_disabled_fg: str = SEMANTICS.text_muted
    button_radius: int = PRIMITIVES.radius_md
    button_height: int = 44

    swap_button_size: int = 44
    swap_button_radius: int = 22


COMPONENTS = ComponentTokens()


def build_qss_variables() -> dict[str, str]:
    """Return flat token dictionary for QSS template substitution."""
    return {
        "bg_canvas": SEMANTICS.bg_canvas,
        "bg_surface": SEMANTICS.bg_surface,
        "bg_surface_recessed": SEMANTICS.bg_surface_recessed,
        "bg_surface_elevated": SEMANTICS.bg_surface_elevated,
        "bg_surface_hover": SEMANTICS.bg_surface_hover,
        "border_subtle": SEMANTICS.border_subtle,
        "border_strong": SEMANTICS.border_strong,
        "border_focus": SEMANTICS.border_focus,
        "border_error": SEMANTICS.border_error,
        "text_primary": SEMANTICS.text_primary,
        "text_secondary": SEMANTICS.text_secondary,
        "text_muted": SEMANTICS.text_muted,
        "text_accent": SEMANTICS.text_accent,
        "accent_default": SEMANTICS.accent_default,
        "accent_hover": SEMANTICS.accent_hover,
        "accent_pressed": SEMANTICS.accent_pressed,
        "accent_tint": SEMANTICS.accent_tint,
        "accent_fg": SEMANTICS.accent_fg,
        "status_success_fg": SEMANTICS.status_success_fg,
        "status_success_bg": SEMANTICS.status_success_bg,
        "status_success_border": SEMANTICS.status_success_border,
        "status_warning_fg": SEMANTICS.status_warning_fg,
        "status_warning_bg": SEMANTICS.status_warning_bg,
        "status_warning_border": SEMANTICS.status_warning_border,
        "status_error_fg": SEMANTICS.status_error_fg,
        "status_error_bg": SEMANTICS.status_error_bg,
        "status_error_border": SEMANTICS.status_error_border,
        "status_info_fg": SEMANTICS.status_info_fg,
        "status_info_bg": SEMANTICS.status_info_bg,
        "status_info_border": SEMANTICS.status_info_border,
        "font_ui": PRIMITIVES.font_family_ui,
        "font_numeric": PRIMITIVES.font_family_numeric,
        "font_xs": f"{PRIMITIVES.font_size_xs}px",
        "font_sm": f"{PRIMITIVES.font_size_sm}px",
        "font_base": f"{PRIMITIVES.font_size_base}px",
        "font_md": f"{PRIMITIVES.font_size_md}px",
        "font_lg": f"{PRIMITIVES.font_size_lg}px",
        "font_xl": f"{PRIMITIVES.font_size_xl}px",
        "font_amount": f"{PRIMITIVES.font_size_amount}px",
        "font_result": f"{PRIMITIVES.font_size_result}px",
        "radius_sm": f"{PRIMITIVES.radius_sm}px",
        "radius_md": f"{PRIMITIVES.radius_md}px",
        "radius_lg": f"{PRIMITIVES.radius_lg}px",
        "card_bg": COMPONENTS.card_bg,
        "card_border": COMPONENTS.card_border,
        "card_radius": f"{COMPONENTS.card_radius}px",
        "input_bg": COMPONENTS.input_bg,
        "input_border": COMPONENTS.input_border,
        "input_border_hover": COMPONENTS.input_border_hover,
        "input_border_focus": COMPONENTS.input_border_focus,
        "input_border_error": COMPONENTS.input_border_error,
        "input_radius": f"{COMPONENTS.input_radius}px",
        "button_primary_bg": COMPONENTS.button_primary_bg,
        "button_primary_hover": COMPONENTS.button_primary_hover,
        "button_primary_pressed": COMPONENTS.button_primary_pressed,
        "button_primary_fg": COMPONENTS.button_primary_fg,
        "button_disabled_bg": COMPONENTS.button_disabled_bg,
        "button_disabled_fg": COMPONENTS.button_disabled_fg,
        "button_radius": f"{COMPONENTS.button_radius}px",
        "swap_radius": f"{COMPONENTS.swap_button_radius}px",
    }


def load_stylesheet() -> str:
    """Load `app.qss` and substitute all design tokens."""
    qss_path = Path(__file__).with_name("app.qss")
    template_text = qss_path.read_text(encoding="utf-8")
    return Template(template_text).safe_substitute(build_qss_variables())
