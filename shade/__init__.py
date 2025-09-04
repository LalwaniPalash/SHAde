"""SHAde - Artistic Git Commit Visualization Tool

Transforms Git commit hashes into beautiful, deterministic artwork using
various rendering modes and color palettes.
"""

__version__ = "0.1.0"
__author__ = "SHAde Contributors"
__description__ = "Artistic Git commit visualization tool"

from .git_parser import GitParser
from .color_engine import ColorEngine
from .svg_renderer import SVGRenderer

__all__ = [
    "main",
    "GitParser", 
    "ColorEngine",
    "SVGRenderer",
]