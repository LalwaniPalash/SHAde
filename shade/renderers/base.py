#!/usr/bin/env python3
"""Base renderer class for all rendering modes."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
import svgwrite

from ..color_engine import Color
from ..git_parser import Commit
from ..deterministic_random import DeterministicRandom, create_composition_seed
from ..svg_renderer import SVGRenderer


class BaseRenderer(ABC):
    """Abstract base class for all rendering modes."""
    
    def __init__(self, width: int = 800, height: int = 600, **kwargs):
        """Initialize base renderer.
        
        Args:
            width: Canvas width
            height: Canvas height
            **kwargs: Additional renderer-specific options
        """
        self.width = width
        self.height = height
        self.options = kwargs
        self.svg_renderer = SVGRenderer(width, height)
    
    @abstractmethod
    def render(self, commit: Commit, colors: List[Color], 
              output_path: str, **kwargs) -> str:
        """Render artwork for a commit.
        
        Args:
            commit: Commit information
            colors: Color palette
            output_path: Output file path
            **kwargs: Additional rendering options
            
        Returns:
            Path to generated SVG file
        """
        pass
    
    def create_rng(self, commit: Commit) -> DeterministicRandom:
        """Create deterministic RNG for this commit.
        
        Args:
            commit: Commit information
            
        Returns:
            Seeded random number generator
        """
        seed = create_composition_seed(
            commit.sha, 
            commit.author, 
            commit.date.isoformat()
        )
        return DeterministicRandom(seed)
    
    def get_drawable_area(self) -> Dict[str, int]:
        """Get drawable area dimensions.
        
        Returns:
            Dictionary with x, y, width, height of drawable area
        """
        return {
            'x': self.svg_renderer.draw_x,
            'y': self.svg_renderer.draw_y,
            'width': self.svg_renderer.draw_width,
            'height': self.svg_renderer.draw_height
        }
    
    def calculate_diff_intensity(self, commit: Commit) -> float:
        """Calculate texture intensity based on commit diff stats.
        
        Args:
            commit: Commit with diff statistics
            
        Returns:
            Intensity value between 0 and 1
        """
        total_changes = commit.additions + commit.deletions
        if total_changes == 0:
            return 0.0
        
        # Normalize to reasonable range (0-100 changes = 0-1 intensity)
        intensity = min(total_changes / 100.0, 1.0)
        return intensity
    
    def add_standard_elements(self, dwg: svgwrite.Drawing, commit: Commit, background: str = "light") -> None:
        """Add standard elements like caption and accessibility info.
        
        Args:
            dwg: SVG drawing
            commit: Commit information
            background: Background type ('light' or 'dark') for proper text color
        """
        # Add accessibility description
        self.svg_renderer.add_accessibility_desc(dwg, commit, self.__class__.__name__)
        
        # Add commit caption with appropriate background
        self.svg_renderer.add_commit_caption(dwg, commit, background=background)
    
    def save_and_export(self, dwg: svgwrite.Drawing, output_path: str, 
                       export_png: bool = False, dpi: int = 300) -> str:
        """Save SVG and optionally export PNG.
        
        Args:
            dwg: SVG drawing
            output_path: Output file path (with or without extension)
            export_png: Whether to export PNG
            dpi: PNG DPI
            
        Returns:
            Path to SVG file
        """
        # Check if output_path already has .svg extension
        if output_path.endswith('.svg'):
            svg_path = output_path
            base_path = output_path[:-4]  # Remove .svg extension
        else:
            svg_path = f"{output_path}.svg"
            base_path = output_path
            
        self.svg_renderer.save_svg(dwg, svg_path)
        
        if export_png:
            png_path = f"{base_path}.png"
            self.svg_renderer.export_png(svg_path, png_path, dpi)
        
        return svg_path