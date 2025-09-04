#!/usr/bin/env python3
"""Spiral renderer - Hypnotic golden-angle spiral pattern."""

import math
from typing import List
from .base import BaseRenderer
from ..color_engine import Color
from ..git_parser import Commit
from ..deterministic_random import hash_to_bytes


class SpiralRenderer(BaseRenderer):
    """Renders commits as golden-angle spiral with flat wedges."""
    
    def __init__(self, width: int = 800, height: int = 600, 
                 spiral_density: float = 1.0, **kwargs):
        """Initialize spiral renderer.
        
        Args:
            width: Canvas width
            height: Canvas height
            spiral_density: Density multiplier for spiral elements
            **kwargs: Additional options
        """
        super().__init__(width, height, **kwargs)
        self.spiral_density = spiral_density
    
    def render(self, commit: Commit, colors: List[Color], 
              output_path: str, **kwargs) -> str:
        """Render commit as golden-angle spiral.
        
        Args:
            commit: Commit information
            colors: Color palette
            output_path: Output file path
            **kwargs: Additional options (including background)
            
        Returns:
            Path to generated SVG file
        """
        # Create SVG
        title = f"SHAde Spiral - {commit.sha[:7]}"
        background = kwargs.get('background', 'light')
        dwg = self.svg_renderer.create_svg(title, background)
        
        # Generate spiral elements
        elements = self._generate_spiral_elements(commit, colors)
        
        # Render spiral
        self._render_spiral_elements(dwg, elements)
        
        # Add standard elements with background info
        self.add_standard_elements(dwg, commit, background)
        
        # Save and return path
        return self.save_and_export(dwg, output_path, 
                                  kwargs.get('export_png', False),
                                  kwargs.get('dpi', 300))
    
    def _generate_spiral_elements(self, commit: Commit, colors: List[Color]) -> List[dict]:
        """Generate true spiral paths from commit data.
        
        Args:
            commit: Commit information
            colors: Color palette
            
        Returns:
            List of spiral path dictionaries
        """
        hash_bytes = hash_to_bytes(commit.sha)
        rng = self.create_rng(commit)
        
        # Canvas center and available space (leave room for text)
        center_x = self.width / 2
        center_y = self.height / 2 - 40  # Move up significantly to leave room for text
        max_radius = min(self.svg_renderer.draw_width, self.svg_renderer.draw_height - 120) / 2
        
        # Create multiple spiral arms based on colors
        num_spirals = len(colors)
        spirals = []
        
        for spiral_idx in range(num_spirals):
            color = colors[spiral_idx]
            
            # Add diff-based intensity variation
            if commit.additions + commit.deletions > 0:
                intensity = self.calculate_diff_intensity(commit)
                color = self._adjust_color_intensity(color, intensity, rng)
            
            # Calculate spiral parameters based on hash
            hash_offset = (hash_bytes[spiral_idx % len(hash_bytes)] if hash_bytes else 128) / 255.0
            
            # Starting angle offset for this spiral
            start_angle = spiral_idx * (360 / num_spirals) + hash_offset * 60
            
            # Spiral tightness and growth rate
            spiral_tightness = 0.3 + hash_offset * 0.4  # 0.3 to 0.7
            growth_rate = 2 + hash_offset * 3  # 2 to 5
            
            # Number of turns for this spiral
            turns = 3 + hash_offset * 4 * self.spiral_density  # 3 to 7 turns
            
            # Generate points along the spiral
            points = []
            total_angle = turns * 360  # Total degrees to cover
            steps = int(total_angle / 5)  # Point every 5 degrees
            
            for step in range(steps):
                # Current angle in degrees
                angle_deg = start_angle + (step / steps) * total_angle
                angle_rad = math.radians(angle_deg)
                
                # Spiral radius using Archimedean spiral formula: r = a + b*θ
                # where θ is in radians
                theta = angle_rad
                radius = spiral_tightness * max_radius * (theta / (turns * 2 * math.pi))
                
                # Add some organic variation
                radius *= (1 + 0.1 * math.sin(theta * growth_rate) * rng.uniform(0.5, 1.5))
                
                # Ensure we don't exceed max radius
                radius = min(radius, max_radius * 0.9)
                
                # Calculate position
                x = center_x + radius * math.cos(angle_rad)
                y = center_y + radius * math.sin(angle_rad)
                
                # Line width varies along the spiral
                width_factor = 1.0 - (step / steps) * 0.7  # Thicker at center, thinner at edge
                line_width = max_radius / 15 * width_factor
                
                points.append({
                    'x': x,
                    'y': y,
                    'angle': angle_deg,
                    'radius': radius,
                    'width': line_width,
                    'step': step
                })
            
            spirals.append({
                'color': color,
                'points': points,
                'spiral_idx': spiral_idx
            })
        
        return spirals
    
    def _render_spiral_elements(self, dwg, spirals: List[dict]) -> None:
        """Render spiral arms as smooth flowing lines with gradients.
        
        Args:
            dwg: SVG drawing object
            spirals: List of spiral arm dictionaries
        """
        if not spirals:
            return
        
        # Create gradient definitions for smooth color transitions
        defs = dwg.defs
        
        # Render each spiral arm
        for spiral in spirals:
            points = spiral['points']
            color = spiral['color']
            spiral_idx = spiral['spiral_idx']
            
            if len(points) < 2:
                continue
            
            # Create gradient for this spiral arm
            gradient_id = f"spiral_gradient_{spiral_idx}"
            gradient = defs.add(dwg.radialGradient(
                id=gradient_id,
                cx="50%", cy="50%", r="50%"
            ))
            
            gradient.add_stop_color(0, color.to_hex(), opacity=0.9)
            gradient.add_stop_color(0.7, color.to_hex(), opacity=0.7)
            gradient.add_stop_color(1, color.to_hex(), opacity=0.3)
            
            # Create smooth path through all points
            path_data = self._create_smooth_spiral_path(points)
            
            # Calculate average stroke width
            avg_width = sum(point['width'] for point in points) / len(points)
            
            # Render the main spiral arm
            path = dwg.path(
                d=path_data,
                stroke=f"url(#{gradient_id})",
                stroke_width=avg_width,
                fill="none",
                stroke_linecap="round",
                stroke_linejoin="round",
                opacity=0.8
            )
            dwg.add(path)
            
            # Add subtle glow effect for depth
            glow_path = dwg.path(
                d=path_data,
                stroke=color.to_hex(),
                stroke_width=avg_width * 1.5,
                fill="none",
                stroke_linecap="round",
                stroke_linejoin="round",
                opacity=0.15
            )
            dwg.add(glow_path)
    
    def _create_smooth_spiral_path(self, points: List[dict]) -> str:
        """Create smooth curved path through spiral points.
        
        Args:
            points: List of spiral points to connect
            
        Returns:
            SVG path data string for smooth curves
        """
        if len(points) < 2:
            return ""
            
        path_parts = []
        
        # Start at first point
        first = points[0]
        path_parts.append(f"M {first['x']:.2f} {first['y']:.2f}")
        
        # Create smooth curves between points
        for i in range(1, len(points)):
            current = points[i]
            prev = points[i-1]
            
            # Calculate control points for smooth Bézier curves
            if i == 1:
                # First curve - use simple quadratic
                cx = (prev['x'] + current['x']) / 2
                cy = (prev['y'] + current['y']) / 2
                path_parts.append(f"Q {cx:.2f} {cy:.2f} {current['x']:.2f} {current['y']:.2f}")
            else:
                # Use cubic Bézier for smoother transitions
                prev_prev = points[i-2]
                
                # Control point 1: extend from previous direction
                dx1 = prev['x'] - prev_prev['x']
                dy1 = prev['y'] - prev_prev['y']
                cp1_x = prev['x'] + dx1 * 0.3
                cp1_y = prev['y'] + dy1 * 0.3
                
                # Control point 2: approach current point smoothly
                if i < len(points) - 1:
                    next_point = points[i+1]
                    dx2 = next_point['x'] - current['x']
                    dy2 = next_point['y'] - current['y']
                    cp2_x = current['x'] - dx2 * 0.3
                    cp2_y = current['y'] - dy2 * 0.3
                else:
                    # Last point - use simple approach
                    cp2_x = current['x'] - (current['x'] - prev['x']) * 0.3
                    cp2_y = current['y'] - (current['y'] - prev['y']) * 0.3
                
                path_parts.append(f"C {cp1_x:.2f} {cp1_y:.2f} {cp2_x:.2f} {cp2_y:.2f} {current['x']:.2f} {current['y']:.2f}")
        
        return " ".join(path_parts)
    
    def _create_wedge_path(self, cx: float, cy: float, radius: float, 
                          start_angle: float, end_angle: float) -> str:
        """Create SVG path for a wedge (legacy method).
        
        Args:
            cx, cy: Center coordinates
            radius: Wedge radius
            start_angle, end_angle: Angles in degrees
            
        Returns:
            SVG path data string
        """
        start_rad = math.radians(start_angle)
        end_rad = math.radians(end_angle)
        
        x1 = cx + radius * math.cos(start_rad)
        y1 = cy + radius * math.sin(start_rad)
        x2 = cx + radius * math.cos(end_rad)
        y2 = cy + radius * math.sin(end_rad)
        
        large_arc = 1 if (end_angle - start_angle) > 180 else 0
        
        return f"M {cx} {cy} L {x1} {y1} A {radius} {radius} 0 {large_arc} 1 {x2} {y2} Z"
    
    def _adjust_color_intensity(self, color: Color, intensity: float, rng) -> Color:
        """Adjust color based on diff intensity.
        
        Args:
            color: Original color
            intensity: Intensity factor (0-1)
            rng: Random number generator
            
        Returns:
            Adjusted color
        """
        # Increase saturation/brightness for high activity commits
        factor = 1.0 + intensity * 0.3 * rng.uniform(0.5, 1.0)
        
        r = min(1.0, color.r * factor)
        g = min(1.0, color.g * factor)
        b = min(1.0, color.b * factor)
        
        return Color(r, g, b)