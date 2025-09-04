#!/usr/bin/env python3
"""Bars renderer - Museum-minimal vertical stripes."""

from typing import List
from .base import BaseRenderer
from ..color_engine import Color
from ..git_parser import Commit
from ..deterministic_random import hash_to_bytes


class BarsRenderer(BaseRenderer):
    """Renders commits as vertical bars with optional texture overlay."""
    
    def __init__(self, width: int = 800, height: int = 600, 
                 bars_noise: float = 0.03, **kwargs):
        """Initialize bars renderer.
        
        Args:
            width: Canvas width
            height: Canvas height
            bars_noise: Noise intensity for texture (0-1)
            **kwargs: Additional options
        """
        super().__init__(width, height, **kwargs)
        self.bars_noise = bars_noise
    
    def render(self, commit: Commit, colors: List[Color], 
              output_path: str, **kwargs) -> str:
        """Render commit as vertical bars.
        
        Args:
            commit: Commit information
            colors: Color palette
            output_path: Output file path
            **kwargs: Additional options (including background)
            
        Returns:
            Path to generated SVG file
        """
        # Create SVG
        title = f"SHAde Bars - {commit.sha[:7]}"
        background = kwargs.get('background', 'light')
        dwg = self.svg_renderer.create_svg(title, background)
        
        # Generate bar widths from hash bytes
        widths = self._generate_bar_widths(commit, len(colors))
        
        # Calculate texture intensity from diff stats
        texture_intensity = self.calculate_diff_intensity(commit) * self.bars_noise
        
        # Render bars
        self.svg_renderer.render_bars(dwg, colors, widths, texture_intensity)
        
        # Add standard elements with background info
        self.add_standard_elements(dwg, commit, background)
        
        # Save and return path
        return self.save_and_export(dwg, output_path, 
                                  kwargs.get('export_png', False),
                                  kwargs.get('dpi', 300))
    
    def _generate_bar_widths(self, commit: Commit, n_bars: int) -> List[float]:
        """Generate bar widths from commit hash.
        
        Args:
            commit: Commit information
            n_bars: Number of bars to generate
            
        Returns:
            List of relative widths (will be normalized)
        """
        hash_bytes = hash_to_bytes(commit.sha)
        rng = self.create_rng(commit)
        
        widths = []
        
        # Use hash bytes for initial widths
        for i in range(n_bars):
            if i < len(hash_bytes):
                # Use byte value, but avoid zero width
                width = max(hash_bytes[i], 10) / 255.0
            else:
                # Generate additional widths with RNG
                width = rng.uniform(0.1, 1.0)
            
            # Add some variation based on position
            position_factor = 1.0 + 0.3 * rng.uniform(-1, 1)
            width *= position_factor
            
            widths.append(width)
        
        # Ensure we have reasonable variation
        if max(widths) - min(widths) < 0.2:
            # Add more variation if too uniform
            for i in range(len(widths)):
                widths[i] *= (1.0 + 0.5 * rng.uniform(-1, 1))
        
        return widths