"""Animation module for creating animated diffs between commits.

This module provides functionality to create smooth transitions between
two commit visualizations using tweening and interpolation.
"""

import math
from typing import List, Tuple, Dict, Any
from .color_engine import Color, OKLCHColor
from .git_parser import Commit
from .deterministic_random import hash_to_bytes, DeterministicRandom


class AnimationEngine:
    """Engine for creating animated transitions between commits."""
    
    def __init__(self, frames: int = 30, duration: float = 2.0):
        """
        Initialize animation engine.
        
        Args:
            frames: Number of frames in the animation
            duration: Duration in seconds
        """
        self.frames = frames
        self.duration = duration
        self.frame_rate = frames / duration
    
    def create_tween_sequence(self, commit_a: Commit, commit_b: Commit, 
                            colors_a: List[Color], colors_b: List[Color]) -> List[Dict[str, Any]]:
        """
        Create a sequence of interpolated frames between two commits.
        
        Args:
            commit_a: Starting commit
            commit_b: Ending commit (used as seed for tweening)
            colors_a: Colors for commit A
            colors_b: Colors for commit B
            
        Returns:
            List of frame data dictionaries
        """
        frames = []
        
        # Use commit B's hash as seed for tween randomness
        tween_rng = DeterministicRandom(commit_b.sha)
        
        for frame_idx in range(self.frames):
            # Calculate interpolation factor (0.0 to 1.0)
            t = frame_idx / (self.frames - 1)
            
            # Apply easing function for smoother animation
            eased_t = self._ease_in_out_cubic(t)
            
            # Interpolate colors
            interpolated_colors = self._interpolate_colors(colors_a, colors_b, eased_t)
            
            # Create frame data
            frame_data = {
                'frame': frame_idx,
                'time': frame_idx / self.frame_rate,
                'progress': t,
                'eased_progress': eased_t,
                'colors': interpolated_colors,
                'commit_a': commit_a,
                'commit_b': commit_b,
                'tween_seed': tween_rng.random()
            }
            
            frames.append(frame_data)
        
        return frames
    
    def _ease_in_out_cubic(self, t: float) -> float:
        """
        Cubic easing function for smooth animation.
        
        Args:
            t: Input value (0.0 to 1.0)
            
        Returns:
            Eased value
        """
        if t < 0.5:
            return 4 * t * t * t
        else:
            return 1 - pow(-2 * t + 2, 3) / 2
    
    def _interpolate_colors(self, colors_a: List[Color], colors_b: List[Color], t: float) -> List[Color]:
        """
        Interpolate between two color palettes.
        
        Args:
            colors_a: Starting colors
            colors_b: Ending colors
            t: Interpolation factor (0.0 to 1.0)
            
        Returns:
            Interpolated colors
        """
        # Ensure both palettes have the same length
        max_len = max(len(colors_a), len(colors_b))
        
        # Extend shorter palette by repeating colors
        extended_a = self._extend_palette(colors_a, max_len)
        extended_b = self._extend_palette(colors_b, max_len)
        
        interpolated = []
        for color_a, color_b in zip(extended_a, extended_b):
            # Interpolate in OKLCH space for better color transitions
            interpolated_color = self._interpolate_single_color(color_a, color_b, t)
            interpolated.append(interpolated_color)
        
        return interpolated
    
    def _extend_palette(self, colors: List[Color], target_length: int) -> List[Color]:
        """
        Extend a color palette to target length by repeating colors.
        
        Args:
            colors: Original color palette
            target_length: Desired length
            
        Returns:
            Extended palette
        """
        if len(colors) >= target_length:
            return colors[:target_length]
        
        extended = colors.copy()
        while len(extended) < target_length:
            extended.extend(colors)
        
        return extended[:target_length]
    
    def _interpolate_single_color(self, color_a: Color, color_b: Color, t: float) -> Color:
        """
        Interpolate between two colors in OKLCH space.
        
        Args:
            color_a: Starting color
            color_b: Ending color
            t: Interpolation factor (0.0 to 1.0)
            
        Returns:
            Interpolated color
        """
        # Convert to OKLCH for interpolation
        oklch_a = color_a.to_oklch()
        oklch_b = color_b.to_oklch()
        
        # Interpolate each component
        l_interp = oklch_a.l + (oklch_b.l - oklch_a.l) * t
        c_interp = oklch_a.c + (oklch_b.c - oklch_a.c) * t
        
        # Handle hue interpolation (circular)
        h_a, h_b = oklch_a.h, oklch_b.h
        h_diff = h_b - h_a
        
        # Choose shorter path around the color wheel
        if h_diff > 180:
            h_diff -= 360
        elif h_diff < -180:
            h_diff += 360
        
        h_interp = (h_a + h_diff * t) % 360
        
        # Create interpolated color using the from_oklch method
        interpolated_oklch = OKLCHColor(l_interp, c_interp, h_interp)
        return Color.from_oklch(interpolated_oklch)


class SVGAnimationRenderer:
    """Renderer for creating animated SVG sequences."""
    
    def __init__(self, base_renderer):
        """
        Initialize with a base renderer.
        
        Args:
            base_renderer: The base renderer to use for individual frames
        """
        self.base_renderer = base_renderer
    
    def render_animation_frames(self, frames: List[Dict[str, Any]], 
                              output_dir: str, base_filename: str) -> List[str]:
        """
        Render all animation frames as individual SVG files.
        
        Args:
            frames: Frame data from AnimationEngine
            output_dir: Output directory
            base_filename: Base filename for frames
            
        Returns:
            List of generated file paths
        """
        from pathlib import Path
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        generated_files = []
        
        for frame_data in frames:
            frame_num = frame_data['frame']
            filename = f"{base_filename}_frame_{frame_num:03d}.svg"
            filepath = output_path / filename
            
            # Create a hybrid commit for this frame
            hybrid_commit = self._create_hybrid_commit(
                frame_data['commit_a'], 
                frame_data['commit_b'], 
                frame_data['eased_progress']
            )
            
            # Render frame
            self.base_renderer.render(
                hybrid_commit,
                frame_data['colors'],
                str(filepath),
                export_png=False,
                background='dark'  # Default to dark for animations
            )
            
            generated_files.append(str(filepath))
        
        return generated_files
    
    def _create_hybrid_commit(self, commit_a: Commit, commit_b: Commit, t: float) -> Commit:
        """
        Create a hybrid commit that interpolates between two commits.
        
        Args:
            commit_a: Starting commit
            commit_b: Ending commit
            t: Interpolation factor
            
        Returns:
            Hybrid commit object
        """
        # Interpolate numeric values
        additions = int(commit_a.additions + (commit_b.additions - commit_a.additions) * t)
        deletions = int(commit_a.deletions + (commit_b.deletions - commit_a.deletions) * t)
        
        # Use commit B's metadata but interpolated stats
        return Commit(
            sha=f"{commit_a.sha[:7]}→{commit_b.sha[:7]}",
            author=commit_b.author,
            date=commit_b.date,
            subject=f"Transition: {commit_a.subject[:30]}... → {commit_b.subject[:30]}...",
            additions=additions,
            deletions=deletions
        )