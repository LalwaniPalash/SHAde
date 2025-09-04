#!/usr/bin/env python3
"""SVG rendering engine with optional PNG export."""

import svgwrite
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any
from .color_engine import Color
from .git_parser import Commit


class SVGRenderer:
    """Handles SVG generation and optional PNG export."""
    
    def __init__(self, width: int = 800, height: int = 600, 
                 margin_percent: float = 0.05):
        """Initialize SVG renderer.
        
        Args:
            width: Canvas width in pixels
            height: Canvas height in pixels
            margin_percent: Margin as percentage of canvas size
        """
        self.width = width
        self.height = height
        self.margin = int(min(width, height) * margin_percent)
        
        # Drawable area (excluding margins)
        self.draw_width = width - 2 * self.margin
        self.draw_height = height - 2 * self.margin
        self.draw_x = self.margin
        self.draw_y = self.margin
    
    def create_svg(self, title: str = "SHAde Artwork", background: str = "light") -> svgwrite.Drawing:
        """Create a new SVG drawing.
        
        Args:
            title: SVG title for accessibility
            background: Background type ('light' for white, 'dark' for black)
            
        Returns:
            SVG drawing object
        """
        dwg = svgwrite.Drawing(
            size=(f"{self.width}px", f"{self.height}px"),
            viewBox=f"0 0 {self.width} {self.height}"
        )
        
        # TODO: Add title for accessibility when we implement proper SVG metadata
        
        # Add background
        bg_color = "white" if background == "light" else "black"
        dwg.add(dwg.rect(
            insert=(0, 0),
            size=(self.width, self.height),
            fill=bg_color
        ))
        
        return dwg
    
    def add_commit_caption(self, dwg: svgwrite.Drawing, commit: Commit, 
                          position: str = "bottom-right", background: str = "light") -> None:
        """Add commit information caption to the SVG.
        
        Args:
            dwg: SVG drawing object
            commit: Commit information
            position: Caption position ('bottom-right', 'bottom-left', etc.)
            background: Background type ('light' or 'dark') for text color selection
        """
        # Format caption text with adaptive truncation based on canvas size
        short_sha = commit.sha[:7]
        date_str = commit.date.strftime("%Y-%m-%d")
        
        # Calculate font size and padding
        font_size = max(8, min(self.width, self.height) // 60)
        padding = max(font_size, 10)  # Minimum padding of 10px
        
        # Estimate character width (monospace font approximation)
        char_width = font_size * 0.6
        available_width = self.width - (2 * padding)
        max_chars = int(available_width / char_width)
        
        # Adaptive subject truncation based on available space
        base_length = len(f"{short_sha} ·  · {date_str} · @{commit.author}")
        subject_max_length = max(10, max_chars - base_length - 3)  # Reserve 3 chars for "..."
        
        if len(commit.subject) > subject_max_length:
            truncated_subject = commit.subject[:subject_max_length] + "..."
        else:
            truncated_subject = commit.subject
        
        caption = f"{short_sha} · {truncated_subject} · {date_str} · @{commit.author}"
        
        # Final safety check - if still too long, truncate more aggressively
        if len(caption) > max_chars:
            # Keep essential info: SHA, truncated subject, author
            essential_length = len(f"{short_sha} ·  · @{commit.author}")
            remaining_chars = max_chars - essential_length - 3
            if remaining_chars > 5:
                truncated_subject = commit.subject[:remaining_chars] + "..."
            else:
                truncated_subject = "..."
            caption = f"{short_sha} · {truncated_subject} · @{commit.author}"
        
        # Calculate position with proper padding
        # Account for text baseline - text extends below the y coordinate
        # Use full font size as margin to ensure text is fully visible
        text_bottom_margin = font_size  # Full font size to ensure visibility
        
        if position == "bottom-right":
            x = self.width - padding
            y = self.height - padding - text_bottom_margin
            anchor = "end"
        elif position == "bottom-left":
            x = padding
            y = self.height - padding - text_bottom_margin
            anchor = "start"
        else:
            x = self.width // 2
            y = self.height - padding - text_bottom_margin
            anchor = "middle"
        
        # Choose text color based on background
        text_color = "#666666" if background == "light" else "#CCCCCC"
        
        # Add text with appropriate color for background
        text_element = dwg.text(
            caption,
            insert=(x, y),
            font_family="monospace",
            font_size=f"{font_size}px",
            fill=text_color,
            text_anchor=anchor
        )
        
        dwg.add(text_element)
    
    def add_accessibility_desc(self, dwg: svgwrite.Drawing, 
                              commit: Commit, mode: str) -> None:
        """Add accessibility description to SVG.
        
        Args:
            dwg: SVG drawing object
            commit: Commit information
            mode: Rendering mode name
        """
        # TODO: Add accessibility description when we implement proper SVG metadata
        # desc = f"Artistic visualization of Git commit {commit.sha[:7]} by {commit.author}. " \
        #        f"Commit: '{commit.subject}' on {commit.date.strftime('%Y-%m-%d')}. " \
        #        f"Rendered in {mode} style."
        pass
    
    def render_bars(self, dwg: svgwrite.Drawing, colors: List[Color], 
                   widths: List[float], texture_intensity: float = 0.0, 
                   orientation: str = "vertical") -> None:
        """Render bars pattern.
        
        Args:
            dwg: SVG drawing object
            colors: List of colors for bars
            widths: Relative widths for each bar (will be normalized)
            texture_intensity: Intensity of texture overlay (0-1)
            orientation: 'vertical' or 'horizontal'
        """
        if not colors or not widths:
            return
        
        # Normalize widths
        total_width = sum(widths)
        if total_width == 0:
            return
        
        if orientation == "vertical":
            normalized_widths = [w / total_width * self.draw_width for w in widths]
            
            x = self.draw_x
            for i, (color, width) in enumerate(zip(colors, normalized_widths)):
                if width <= 0:
                    continue
                
                # Draw main bar
                rect = dwg.rect(
                    insert=(x, self.draw_y),
                    size=(width, self.draw_height),
                    fill=color.to_hex(),
                    stroke="none"
                )
                dwg.add(rect)
                
                # Add texture if requested
                if texture_intensity > 0:
                    self._add_bar_texture(dwg, x, self.draw_y, width, 
                                        self.draw_height, texture_intensity)
                
                x += width
        else:  # horizontal
            normalized_heights = [w / total_width * self.draw_height for w in widths]
            
            y = self.draw_y
            for i, (color, height) in enumerate(zip(colors, normalized_heights)):
                if height <= 0:
                    continue
                
                # Draw main bar
                rect = dwg.rect(
                    insert=(self.draw_x, y),
                    size=(self.draw_width, height),
                    fill=color.to_hex(),
                    stroke="none"
                )
                dwg.add(rect)
                
                # Add texture if requested
                if texture_intensity > 0:
                    self._add_bar_texture(dwg, self.draw_x, y, self.draw_width, 
                                        height, texture_intensity)
                
                y += height
    
    def render_spiral(self, dwg: svgwrite.Drawing, colors: List[Color], 
                     wedge_angles: List[float], center: Optional[Tuple[float, float]] = None) -> None:
        """Render golden-angle spiral pattern.
        
        Args:
            dwg: SVG drawing object
            colors: List of colors for wedges
            wedge_angles: Angles for each wedge in degrees
            center: Center point (defaults to canvas center)
        """
        if not colors or not wedge_angles:
            return
        
        if center is None:
            center = (self.width / 2, self.height / 2)
        
        cx, cy = center
        max_radius = min(self.draw_width, self.draw_height) / 2
        
        # Golden angle in degrees
        golden_angle = 137.508
        current_angle = 0
        
        for i, (color, wedge_angle) in enumerate(zip(colors, wedge_angles)):
            # Calculate radius based on spiral growth
            radius = max_radius * (i + 1) / len(colors)
            
            # Create wedge path
            start_angle = current_angle
            end_angle = current_angle + wedge_angle
            
            path_data = self._create_wedge_path(cx, cy, radius, start_angle, end_angle)
            
            path = dwg.path(
                d=path_data,
                fill=color.to_hex(),
                stroke="none"
            )
            dwg.add(path)
            
            current_angle += golden_angle
    
    def render_simple_shapes(self, dwg: svgwrite.Drawing, shapes: List[Dict[str, Any]]) -> None:
        """Render a list of simple shapes (rectangles, circles, polygons).
        
        Args:
            dwg: SVG drawing object
            shapes: List of shape dictionaries with type, position, size, color
        """
        for shape in shapes:
            shape_type = shape.get('type', 'rect')
            color = shape.get('color', Color(0.5, 0.5, 0.5))
            
            if shape_type == 'rect':
                x = shape.get('x', 0) + self.draw_x
                y = shape.get('y', 0) + self.draw_y
                width = shape.get('width', 10)
                height = shape.get('height', 10)
                
                rect = dwg.rect(
                    insert=(x, y),
                    size=(width, height),
                    fill=color.to_hex(),
                    stroke=shape.get('stroke', 'none')
                )
                dwg.add(rect)
            
            elif shape_type == 'circle':
                cx = shape.get('cx', 0) + self.draw_x
                cy = shape.get('cy', 0) + self.draw_y
                r = shape.get('r', 5)
                
                circle = dwg.circle(
                    center=(cx, cy),
                    r=r,
                    fill=color.to_hex(),
                    stroke=shape.get('stroke', 'none')
                )
                dwg.add(circle)
            
            elif shape_type == 'polygon':
                points = shape.get('points', [])
                if points:
                    # Offset points by draw area
                    offset_points = [(x + self.draw_x, y + self.draw_y) for x, y in points]
                    
                    polygon = dwg.polygon(
                        points=offset_points,
                        fill=color.to_hex(),
                        stroke=shape.get('stroke', 'none')
                    )
                    dwg.add(polygon)
    
    def _create_wedge_path(self, cx: float, cy: float, radius: float, 
                          start_angle: float, end_angle: float) -> str:
        """Create SVG path data for a wedge/pie slice."""
        import math
        
        start_rad = math.radians(start_angle)
        end_rad = math.radians(end_angle)
        
        x1 = cx + radius * math.cos(start_rad)
        y1 = cy + radius * math.sin(start_rad)
        x2 = cx + radius * math.cos(end_rad)
        y2 = cy + radius * math.sin(end_rad)
        
        large_arc = 1 if (end_angle - start_angle) > 180 else 0
        
        return f"M {cx} {cy} L {x1} {y1} A {radius} {radius} 0 {large_arc} 1 {x2} {y2} Z"
    
    def _add_bar_texture(self, dwg: svgwrite.Drawing, x: float, y: float, 
                        width: float, height: float, intensity: float) -> None:
        """Add subtle texture overlay to a bar.
        
        Args:
            dwg: SVG drawing object
            x, y: Bar position
            width, height: Bar dimensions
            intensity: Texture intensity (0-1)
        """
        # Create a simple noise pattern using small rectangles
        import random
        random.seed(hash(f"{x}{y}{width}{height}"))  # Deterministic
        
        # Number of texture elements based on bar size
        n_elements = max(5, int(width * height / 1000))
        
        for _ in range(n_elements):
            # Random position within bar
            tx = x + random.uniform(0, width)
            ty = y + random.uniform(0, height)
            
            # Small texture element
            size = random.uniform(2, 8)
            
            # Create slightly varied opacity
            opacity = intensity * random.uniform(0.3, 0.7)
            
            # Add texture element with semi-transparent overlay
            texture_rect = dwg.rect(
                insert=(tx, ty),
                size=(size, size),
                fill="black",
                opacity=opacity
            )
            dwg.add(texture_rect)
    
    def render_grid(self, dwg: svgwrite.Drawing, colors: List[Color], 
                   grid_size: Tuple[int, int]) -> None:
        """Render a grid pattern.
        
        Args:
            dwg: SVG drawing object
            colors: List of colors for grid cells
            grid_size: (rows, cols) tuple for grid dimensions
        """
        if not colors or not grid_size:
            return
        
        rows, cols = grid_size
        if rows <= 0 or cols <= 0:
            return
        
        cell_width = self.draw_width / cols
        cell_height = self.draw_height / rows
        
        color_idx = 0
        for row in range(rows):
            for col in range(cols):
                if color_idx >= len(colors):
                    color_idx = 0
                
                x = self.draw_x + col * cell_width
                y = self.draw_y + row * cell_height
                
                rect = dwg.rect(
                    insert=(x, y),
                    size=(cell_width, cell_height),
                    fill=colors[color_idx].to_hex(),
                    stroke="none"
                )
                dwg.add(rect)
                
                color_idx += 1
    
    def render_circles(self, dwg: svgwrite.Drawing, colors: List[Color], 
                      positions: List[Tuple[float, float]], 
                      radii: List[float]) -> None:
        """Render circles pattern.
        
        Args:
            dwg: SVG drawing object
            colors: List of colors for circles
            positions: List of (x, y) positions (normalized 0-1)
            radii: List of radii (normalized 0-1)
        """
        if not colors or not positions or not radii:
            return
        
        for i, (color, pos, radius) in enumerate(zip(colors, positions, radii)):
            x, y = pos
            # Convert normalized coordinates to actual coordinates
            cx = self.draw_x + x * self.draw_width
            cy = self.draw_y + y * self.draw_height
            r = radius * min(self.draw_width, self.draw_height) / 4
            
            circle = dwg.circle(
                center=(cx, cy),
                r=r,
                fill=color.to_hex(),
                stroke="none"
            )
            dwg.add(circle)
    
    def render_triangles(self, dwg: svgwrite.Drawing, colors: List[Color], 
                        triangles: List[List[Tuple[float, float]]]) -> None:
        """Render triangles pattern.
        
        Args:
            dwg: SVG drawing object
            colors: List of colors for triangles
            triangles: List of triangle point lists [(x1,y1), (x2,y2), (x3,y3)]
        """
        if not colors or not triangles:
            return
        
        for i, (color, triangle) in enumerate(zip(colors, triangles)):
            if len(triangle) != 3:
                continue
            
            # Convert normalized coordinates to actual coordinates
            points = []
            for x, y in triangle:
                actual_x = self.draw_x + x * self.draw_width
                actual_y = self.draw_y + y * self.draw_height
                points.append((actual_x, actual_y))
            
            polygon = dwg.polygon(
                points=points,
                fill=color.to_hex(),
                stroke="none"
            )
            dwg.add(polygon)
    
    def save_svg(self, dwg: svgwrite.Drawing, output_path: str) -> None:
        """Save SVG to file.
        
        Args:
            dwg: SVG drawing object
            output_path: Output file path
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Use direct file writing instead of svgwrite's saveas method
        # to avoid truncation issues with large SVG content
        svg_content = dwg.tostring()
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(svg_content)
    
    def export_png(self, svg_path: str, png_path: str, dpi: int = 300) -> bool:
        """Export SVG to PNG.
        
        Args:
            svg_path: Input SVG file path
            png_path: Output PNG file path
            dpi: DPI for rasterization
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import cairosvg
            
            # Calculate output size based on DPI
            scale = dpi / 96  # 96 DPI is SVG default
            output_width = int(self.width * scale)
            output_height = int(self.height * scale)
            
            cairosvg.svg2png(
                url=svg_path,
                write_to=png_path,
                output_width=output_width,
                output_height=output_height
            )
            return True
            
        except ImportError:
            print("Warning: cairosvg not available for PNG export")
            return False
        except Exception as e:
            print(f"Error exporting PNG: {e}")
            return False