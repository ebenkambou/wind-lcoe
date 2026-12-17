"""Colours shared by the static PNG charts and the web app.

Validated palette: a diverging blue/red pair for "lowers / raises the LCOE",
categorical slots in fixed order for the spider lines, and a single-hue blue
ramp for the heatmap magnitude.
"""

INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SURFACE = "#ffffff"
LOWER = "#257de0"  # diverging pole: input change lowers the LCOE
HIGHER = "#ec4647"  # diverging pole: input change raises the LCOE
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # categorical slots 1-4, fixed order
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


def luminance(rgb: tuple[float, float, float]) -> float:
    """WCAG relative luminance of an RGB colour with channels in 0..1."""
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def hex_to_rgb(color: str) -> tuple[float, float, float]:
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))
