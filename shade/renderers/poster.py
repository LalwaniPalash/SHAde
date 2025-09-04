"""Poster renderer for creating curated commit layouts."""

import math
from typing import List, Tuple
from ..svg_renderer import SVGRenderer
from ..color_engine import Color
from ..git_parser import Commit
from .base import BaseRenderer
from ..curator import CommitCurator


class PosterRenderer(BaseRenderer):
    """Renderer for poster layouts with curated commits."""
    
    def __init__(self, width: int = 1200, height: int = 800, margin: int = 40):
        super().__init__()
        self.svg_renderer = SVGRenderer(width, height, margin)
        self.width = width
        self.height = height
        self.margin = margin
    
    def render(self, commit: Commit, colors: List[Color], output_path: str) -> str:
        """Render a poster layout. The commit parameter is ignored as we'll get commits from git."""
        # This method signature matches the base class, but for poster we need all commits
        # We'll get them from the git parser in the CLI
        raise NotImplementedError("Use render_poster method instead")
    
    def render_poster(self, commits: List[Commit], output_path: str, layout: str = 'grid') -> str:
        """Render a poster with curated commits.
        
        Args:
            commits: All commits to choose from
            output_path: Output file path
            layout: Layout style ('grid', 'spiral', 'organic')
            
        Returns:
            Path to the generated SVG file
        """
        # Curate the most striking commits
        curator = CommitCurator()
        selected_commits = curator.select_striking_commits(commits, 12)
        
        # Create SVG
        dwg = self.svg_renderer.create_svg("SHAde Poster", "#ffffff")
        
        # Render based on layout
        if layout == 'grid':
            self._render_grid_layout(dwg, selected_commits)
        elif layout == 'spiral':
            self._render_spiral_layout(dwg, selected_commits)
        elif layout == 'organic':
            self._render_organic_layout(dwg, selected_commits)
        else:
            raise ValueError(f"Unknown layout: {layout}")
        
        # Add title
        self._add_poster_title(dwg, len(commits))
        
        return self.save_and_export(dwg, output_path)
    
    def _render_grid_layout(self, dwg, commits: List[Commit]):
        """Render commits in a 4x3 grid layout."""
        cols = 4
        rows = 3
        
        # Calculate cell dimensions
        available_width = self.width - 2 * self.margin
        available_height = self.height - 2 * self.margin - 80  # Reserve space for title
        
        cell_width = available_width // cols
        cell_height = available_height // rows
        
        for i, commit in enumerate(commits[:12]):
            row = i // cols
            col = i % cols
            
            x = self.margin + col * cell_width
            y = self.margin + 60 + row * cell_height  # 60px for title
            
            self._render_commit_cell(dwg, commit, x, y, cell_width, cell_height)
    
    def _render_spiral_layout(self, dwg, commits: List[Commit]):
        """Render commits in a spiral layout."""
        center_x = self.width // 2
        center_y = self.height // 2
        
        # Spiral parameters
        max_radius = min(self.width, self.height) // 3
        turns = 2.5
        
        for i, commit in enumerate(commits[:12]):
            # Calculate spiral position
            t = (i / len(commits)) * turns * 2 * math.pi
            radius = (i / len(commits)) * max_radius
            
            x = center_x + radius * math.cos(t)
            y = center_y + radius * math.sin(t)
            
            # Cell size decreases towards center
            cell_size = 120 - (i * 5)
            
            self._render_commit_cell(dwg, commit, x - cell_size//2, y - cell_size//2, cell_size, cell_size)
    
    def _render_organic_layout(self, dwg, commits: List[Commit]):
        """Render commits in an organic, flowing layout."""
        # Use deterministic random for consistent placement
        from ..deterministic_random import DeterministicRandom
        rng = DeterministicRandom("organic_layout")
        
        # Generate non-overlapping positions
        positions = self._generate_organic_positions(commits, rng)
        
        for i, (commit, (x, y, size)) in enumerate(zip(commits[:12], positions)):
            self._render_commit_cell(dwg, commit, x, y, size, size)
    
    def _generate_organic_positions(self, commits: List[Commit], rng) -> List[Tuple[float, float, float]]:
        """Generate organic, non-overlapping positions for commits."""
        positions = []
        attempts = 0
        max_attempts = 1000
        
        available_width = self.width - 2 * self.margin
        available_height = self.height - 2 * self.margin - 80
        
        for i in range(min(12, len(commits))):
            placed = False
            
            # Size varies based on commit activity
            commit = commits[i]
            activity = commit.additions + commit.deletions
            base_size = 80
            size_variation = min(activity / 100, 40)  # Max 40px variation
            size = base_size + size_variation
            
            while not placed and attempts < max_attempts:
                x = self.margin + rng.random() * (available_width - size)
                y = self.margin + 60 + rng.random() * (available_height - size)
                
                # Check for overlaps
                overlaps = False
                for px, py, ps in positions:
                    distance = math.sqrt((x - px)**2 + (y - py)**2)
                    min_distance = (size + ps) / 2 + 10  # 10px padding
                    
                    if distance < min_distance:
                        overlaps = True
                        break
                
                if not overlaps:
                    positions.append((x, y, size))
                    placed = True
                
                attempts += 1
            
            # If we couldn't place it, use a fallback grid position
            if not placed:
                fallback_x = self.margin + (i % 4) * (available_width // 4)
                fallback_y = self.margin + 60 + (i // 4) * (available_height // 3)
                positions.append((fallback_x, fallback_y, size))
        
        return positions
    
    def _render_commit_cell(self, dwg, commit: Commit, x: float, y: float, width: float, height: float):
        """Render a single commit as a cell."""
        from ..color_engine import ColorEngine, ColorTheme
        
        # Generate colors for this commit
        color_engine = ColorEngine(ColorTheme('vibrant'))
        colors = color_engine.generate_palette(commit.sha, n_colors=6)
        
        # Create a mini visualization for this commit
        self._render_mini_spiral(dwg, commit, colors, x, y, width, height)
        
        # Add commit info
        self._add_commit_info(dwg, commit, x, y, width, height)
    
    def _render_mini_spiral(self, dwg, commit: Commit, colors: List[Color], x: float, y: float, width: float, height: float):
        """Render a mini spiral for a commit cell."""
        center_x = x + width / 2
        center_y = y + height / 2
        max_radius = min(width, height) / 3
        
        # Create background
        dwg.add(dwg.rect(
            insert=(x, y),
            size=(width, height),
            fill='#f8f9fa',
            stroke='#dee2e6',
            stroke_width=1,
            rx=8
        ))
        
        # Draw mini spiral
        points = 20
        for i in range(points):
            t = (i / points) * 2 * math.pi
            radius = (i / points) * max_radius
            
            px = center_x + radius * math.cos(t)
            py = center_y + radius * math.sin(t)
            
            color = colors[i % len(colors)]
            circle_radius = 2 + (i / points) * 3
            
            dwg.add(dwg.circle(
                center=(px, py),
                r=circle_radius,
                fill=color.to_hex(),
                opacity=0.8
            ))
    
    def _add_commit_info(self, dwg, commit: Commit, x: float, y: float, width: float, height: float):
        """Add commit information text to a cell."""
        # Short SHA
        dwg.add(dwg.text(
            commit.sha[:7],
            insert=(x + 15, y + height - 25),
            font_family='Monaco, monospace',
            font_size='10px',
            fill='#495057',
            font_weight='bold'
        ))
        
        # Activity indicator
        activity = commit.additions + commit.deletions
        activity_text = f"+{commit.additions}/-{commit.deletions}"
        
        dwg.add(dwg.text(
            activity_text,
            insert=(x + 15, y + height - 10),
            font_family='Monaco, monospace',
            font_size='8px',
            fill='#6c757d'
        ))
        
        # Date
        date_str = commit.date.strftime('%m/%d')
        dwg.add(dwg.text(
            date_str,
            insert=(x + width - 40, y + height - 10),
            font_family='Monaco, monospace',
            font_size='8px',
            fill='#6c757d',
            text_anchor='end'
        ))
    
    def _add_poster_title(self, dwg, total_commits: int):
        """Add title to the poster."""
        title = f"SHAde Poster - {total_commits} Commits Curated"
        
        dwg.add(dwg.text(
            title,
            insert=(self.width // 2, 35),
            font_family='Arial, sans-serif',
            font_size='24px',
            font_weight='bold',
            fill='#212529',
            text_anchor='middle'
        ))
        
        subtitle = "Algorithmically selected for maximum visual impact"
        dwg.add(dwg.text(
            subtitle,
            insert=(self.width // 2, 55),
            font_family='Arial, sans-serif',
            font_size='14px',
            fill='#6c757d',
            text_anchor='middle'
        ))