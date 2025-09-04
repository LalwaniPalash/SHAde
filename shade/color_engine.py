#!/usr/bin/env python3
"""Color palette generation from commit hashes using OKLCH color space."""

import math
from typing import List, Tuple, Dict, NamedTuple
from .deterministic_random import DeterministicRandom, hash_to_bytes


class Color(NamedTuple):
    """Represents a color in sRGB space."""
    r: float  # [0, 1]
    g: float  # [0, 1] 
    b: float  # [0, 1]
    
    def to_hex(self) -> str:
        """Convert to hex string."""
        r = max(0, min(255, int(self.r * 255)))
        g = max(0, min(255, int(self.g * 255)))
        b = max(0, min(255, int(self.b * 255)))
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def to_rgb_int(self) -> Tuple[int, int, int]:
        """Convert to integer RGB tuple."""
        r = max(0, min(255, int(self.r * 255)))
        g = max(0, min(255, int(self.g * 255)))
        b = max(0, min(255, int(self.b * 255)))
        return (r, g, b)
    
    def to_oklch(self) -> 'OKLCHColor':
        """Convert sRGB to OKLCH color space.
        
        This is a simplified conversion. For production use,
        consider using a proper color science library.
        """
        # Convert sRGB to linear RGB
        r_linear = self._srgb_to_linear(self.r)
        g_linear = self._srgb_to_linear(self.g)
        b_linear = self._srgb_to_linear(self.b)
        
        # Linear RGB to OKLab (simplified approximation)
        l = 0.4122214708 * r_linear + 0.5363325363 * g_linear + 0.0514459929 * b_linear
        m = 0.2119034982 * r_linear + 0.6806995451 * g_linear + 0.1073969566 * b_linear
        s = 0.0883024619 * r_linear + 0.2817188376 * g_linear + 0.6299787005 * b_linear
        
        l_prime = l ** (1/3) if l > 0 else 0
        m_prime = m ** (1/3) if m > 0 else 0
        s_prime = s ** (1/3) if s > 0 else 0
        
        # OKLab to OKLCH
        L = 0.2104542553 * l_prime + 0.7936177850 * m_prime - 0.0040720468 * s_prime
        a = 1.9779984951 * l_prime - 2.4285922050 * m_prime + 0.4505937099 * s_prime
        b = 0.0259040371 * l_prime + 0.7827717662 * m_prime - 0.8086757660 * s_prime
        
        # Convert to polar coordinates
        C = math.sqrt(a * a + b * b)
        h = math.degrees(math.atan2(b, a)) % 360
        
        return OKLCHColor(L, C, h)
    
    @classmethod
    def from_oklch(cls, oklch: 'OKLCHColor') -> 'Color':
        """Create Color from OKLCH color space.
        
        This is a simplified conversion. For production use,
        consider using a proper color science library.
        """
        l, c, h = oklch.l, oklch.c, oklch.h
        
        # Convert to OKLab first
        h_rad = math.radians(h)
        a = c * math.cos(h_rad)
        b = c * math.sin(h_rad)
        
        # OKLab to Linear sRGB (simplified approximation)
        l_prime = l + 0.3963377774 * a + 0.2158037573 * b
        m_prime = l - 0.1055613458 * a - 0.0638541728 * b
        s_prime = l - 0.0894841775 * a - 1.2914855480 * b
        
        l_linear = l_prime ** 3
        m_linear = m_prime ** 3
        s_linear = s_prime ** 3
        
        # Linear RGB to sRGB
        r_linear = +4.0767416621 * l_linear - 3.3077115913 * m_linear + 0.2309699292 * s_linear
        g_linear = -1.2684380046 * l_linear + 2.6097574011 * m_linear - 0.3413193965 * s_linear
        b_linear = -0.0041960863 * l_linear - 0.7034186147 * m_linear + 1.7076147010 * s_linear
        
        # Apply gamma correction and clamp
        r = cls._linear_to_srgb_static(r_linear)
        g = cls._linear_to_srgb_static(g_linear)
        b = cls._linear_to_srgb_static(b_linear)
        
        return cls(r, g, b)
    
    def _srgb_to_linear(self, srgb: float) -> float:
        """Convert sRGB to linear RGB."""
        if srgb <= 0.04045:
            return srgb / 12.92
        else:
            return math.pow((srgb + 0.055) / 1.055, 2.4)
    
    @staticmethod
    def _linear_to_srgb_static(linear: float) -> float:
        """Convert linear RGB to sRGB with gamma correction (static version)."""
        # Clamp to valid range
        linear = max(0.0, min(1.0, linear))
        
        if linear <= 0.0031308:
            return 12.92 * linear
        else:
            return 1.055 * math.pow(linear, 1.0/2.4) - 0.055


class OKLCHColor(NamedTuple):
    """Represents a color in OKLCH space."""
    l: float  # Lightness [0, 1]
    c: float  # Chroma [0, ~0.4]
    h: float  # Hue [0, 360)


from enum import Enum

class ColorTheme(Enum):
    """Predefined color themes for different aesthetics."""
    VIBRANT = "vibrant"
    PASTEL = "pastel"
    EARTH = "earth"
    OCEAN = "ocean"
    SUNSET = "sunset"
    MONOCHROME = "monochrome"

class ColorThemeConfig(NamedTuple):
    """Defines color generation parameters for a theme."""
    lightness_range: Tuple[float, float]
    chroma_range: Tuple[float, float]
    name: str


# Predefined themes
THEMES = {
    ColorTheme.VIBRANT: ColorThemeConfig(
        lightness_range=(0.65, 0.9),
        chroma_range=(0.15, 0.25),
        name="vibrant"
    ),
    ColorTheme.PASTEL: ColorThemeConfig(
        lightness_range=(0.75, 0.95),
        chroma_range=(0.05, 0.12),
        name="pastel"
    ),
    ColorTheme.EARTH: ColorThemeConfig(
        lightness_range=(0.35, 0.65),
        chroma_range=(0.08, 0.18),
        name="earth"
    ),
    ColorTheme.OCEAN: ColorThemeConfig(
        lightness_range=(0.45, 0.75),
        chroma_range=(0.10, 0.20),
        name="ocean"
    ),
    ColorTheme.SUNSET: ColorThemeConfig(
        lightness_range=(0.55, 0.85),
        chroma_range=(0.12, 0.22),
        name="sunset"
    ),
    ColorTheme.MONOCHROME: ColorThemeConfig(
        lightness_range=(0.20, 0.80),
        chroma_range=(0.02, 0.08),
        name="monochrome"
    )
}


class ColorEngine:
    """Generates color palettes from commit hashes using OKLCH color space."""
    
    def __init__(self, theme: ColorTheme = ColorTheme.VIBRANT):
        """Initialize color engine with theme.
        
        Args:
            theme: ColorTheme enum value
        """
        if theme not in THEMES:
            raise ValueError(f"Unknown theme: {theme}. Available: {list(THEMES.keys())}")
        
        self.theme = THEMES[theme]
    
    def generate_palette(self, commit_hash: str, n_colors: int = 8) -> List[Color]:
        """Generate a color palette from commit hash.
        
        Args:
            commit_hash: Commit SHA hash
            n_colors: Number of colors to generate (6-12 recommended)
            
        Returns:
            List of Color objects
        """
        hash_bytes = hash_to_bytes(commit_hash)
        rng = DeterministicRandom(hash_bytes)
        
        # Step 1: Derive base hue from first two bytes
        if len(hash_bytes) >= 2:
            base_hue = ((hash_bytes[0] << 8) | hash_bytes[1]) % 360
        else:
            base_hue = rng.uniform(0, 360)
        
        # Step 2: Generate hue offsets to avoid collisions
        hues = [base_hue]
        min_hue_distance = 360 / max(n_colors, 6)  # Minimum separation
        
        for i in range(1, n_colors):
            # Generate offset from subsequent bytes or PRNG
            if i + 1 < len(hash_bytes):
                offset_factor = hash_bytes[i + 1] / 255.0
            else:
                offset_factor = rng.random()
            
            # Create offset in range [10, 60] degrees
            offset = 10 + offset_factor * 50
            
            # Alternate positive/negative offsets
            if i % 2 == 0:
                offset = -offset
            
            new_hue = (base_hue + offset * i) % 360
            
            # Ensure minimum distance from existing hues
            for existing_hue in hues:
                distance = min(abs(new_hue - existing_hue), 
                             360 - abs(new_hue - existing_hue))
                if distance < min_hue_distance:
                    new_hue = (existing_hue + min_hue_distance) % 360
            
            hues.append(new_hue)
        
        # Step 3: Generate lightness and chroma values
        colors = []
        l_min, l_max = self.theme.lightness_range
        c_min, c_max = self.theme.chroma_range
        
        for i, hue in enumerate(hues):
            # Use hash bytes or PRNG for L and C
            if i + 2 < len(hash_bytes):
                l_factor = hash_bytes[i + 2] / 255.0
            else:
                l_factor = rng.random()
            
            if i + 3 < len(hash_bytes):
                c_factor = hash_bytes[i + 3] / 255.0
            else:
                c_factor = rng.random()
            
            lightness = l_min + l_factor * (l_max - l_min)
            chroma = c_min + c_factor * (c_max - c_min)
            
            # Convert OKLCH to sRGB
            oklch_color = OKLCHColor(lightness, chroma, hue)
            srgb_color = self._oklch_to_srgb(oklch_color)
            colors.append(srgb_color)
        
        # Step 4: Ensure minimum contrast between adjacent colors
        colors = self._ensure_contrast(colors, min_delta_e=15.0)
        
        return colors
    
    def _oklch_to_srgb(self, oklch: OKLCHColor) -> Color:
        """Convert OKLCH to sRGB color space.
        
        This is a simplified conversion. For production use,
        consider using a proper color science library.
        """
        l, c, h = oklch.l, oklch.c, oklch.h
        
        # Convert to OKLab first
        h_rad = math.radians(h)
        a = c * math.cos(h_rad)
        b = c * math.sin(h_rad)
        
        # OKLab to Linear sRGB (simplified approximation)
        # This is a rough approximation - use colour-science for accuracy
        l_prime = l + 0.3963377774 * a + 0.2158037573 * b
        m_prime = l - 0.1055613458 * a - 0.0638541728 * b
        s_prime = l - 0.0894841775 * a - 1.2914855480 * b
        
        l_linear = l_prime ** 3
        m_linear = m_prime ** 3
        s_linear = s_prime ** 3
        
        # Linear RGB to sRGB
        r_linear = +4.0767416621 * l_linear - 3.3077115913 * m_linear + 0.2309699292 * s_linear
        g_linear = -1.2684380046 * l_linear + 2.6097574011 * m_linear - 0.3413193965 * s_linear
        b_linear = -0.0041960863 * l_linear - 0.7034186147 * m_linear + 1.7076147010 * s_linear
        
        # Apply gamma correction and clamp
        r = self._linear_to_srgb(r_linear)
        g = self._linear_to_srgb(g_linear)
        b = self._linear_to_srgb(b_linear)
        
        return Color(r, g, b)
    
    def _linear_to_srgb(self, linear: float) -> float:
        """Convert linear RGB to sRGB with gamma correction."""
        # Clamp to valid range
        linear = max(0.0, min(1.0, linear))
        
        if linear <= 0.0031308:
            return 12.92 * linear
        else:
            return 1.055 * (linear ** (1.0 / 2.4)) - 0.055
    
    def _ensure_contrast(self, colors: List[Color], min_delta_e: float = 15.0) -> List[Color]:
        """Ensure minimum contrast between adjacent colors.
        
        Args:
            colors: List of colors to adjust
            min_delta_e: Minimum Delta E difference
            
        Returns:
            Adjusted color list
        """
        if len(colors) < 2:
            return colors
        
        result = [colors[0]]
        
        for i in range(1, len(colors)):
            current = colors[i]
            previous = result[-1]
            
            # Simple Delta E approximation (Euclidean distance in RGB)
            delta_e = self._calculate_delta_e(previous, current)
            
            if delta_e < min_delta_e:
                # Adjust lightness to increase contrast
                adjusted = self._adjust_for_contrast(current, previous)
                result.append(adjusted)
            else:
                result.append(current)
        
        return result
    
    def _calculate_delta_e(self, color1: Color, color2: Color) -> float:
        """Calculate approximate Delta E between two colors."""
        # Simple Euclidean distance in RGB space (not accurate Delta E)
        dr = color1.r - color2.r
        dg = color1.g - color2.g
        db = color1.b - color2.b
        return math.sqrt(dr*dr + dg*dg + db*db) * 100
    
    def _adjust_for_contrast(self, color: Color, reference: Color) -> Color:
        """Adjust color to improve contrast with reference."""
        # Simple adjustment: move lightness away from reference
        ref_lightness = (reference.r + reference.g + reference.b) / 3
        cur_lightness = (color.r + color.g + color.b) / 3
        
        if cur_lightness > ref_lightness:
            # Make lighter
            factor = 1.2
        else:
            # Make darker
            factor = 0.8
        
        r = max(0.0, min(1.0, color.r * factor))
        g = max(0.0, min(1.0, color.g * factor))
        b = max(0.0, min(1.0, color.b * factor))
        
        return Color(r, g, b)
    
    def get_accent_color(self, base_palette: List[Color], 
                        additions: int, deletions: int) -> Color:
        """Generate an accent color based on diff statistics.
        
        Args:
            base_palette: Base color palette
            additions: Number of line additions
            deletions: Number of line deletions
            
        Returns:
            Accent color for diff visualization
        """
        if not base_palette:
            return Color(0.5, 0.5, 0.5)
        
        # Bias towards warmer tones for additions, cooler for deletions
        total_changes = additions + deletions
        if total_changes == 0:
            return base_palette[0]
        
        add_ratio = additions / total_changes
        
        # Warm color for additions (red/orange bias)
        if add_ratio > 0.6:
            return Color(0.8, 0.4, 0.2)  # Warm orange
        # Cool color for deletions (blue bias)
        elif add_ratio < 0.4:
            return Color(0.2, 0.4, 0.8)  # Cool blue
        else:
            # Balanced - use base palette
            return base_palette[len(base_palette) // 2]