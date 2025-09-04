# SHAde

<div align="center">
  <img src="repo-poster.svg" alt="SHAde Repository Poster" width="800">
</div>

<div align="center">
  <a href="https://twitter.com/PalashBuilds" target="_blank">
    <img src="https://img.shields.io/twitter/follow/PalashBuilds?style=social" alt="Follow on X">
  </a>
</div>

**Transform your Git commits into beautiful, deterministic artwork.**

SHAde (SHA + Art) converts Git commit hashes into unique, reproducible visualizations. Each commit generates the same artwork every time, creating a visual fingerprint of your code's evolution.

## Features

- **Deterministic Art**: Same commit = same artwork, always
- **Multiple Rendering Modes**: Bars, spirals, and poster layouts
- **Rich Color Themes**: Vibrant, pastel, earth, ocean, sunset, and monochrome
- **Gallery Generation**: Create beautiful HTML galleries of your commit history
- **Animation Support**: Animate transitions between commits
- **High-Quality Output**: SVG and PNG export with customizable dimensions
- **Color Science**: Perceptually uniform color generation from commit data
- **Theme Support**: Light and dark backgrounds
- **♿ Accessibility**: Built-in descriptions and semantic markup

## Quick Start

### Installation

```bash
# Install from PyPI (not yet available)
pip install shade-git

# Or install from source
git clone https://github.com/LalwaniPalash/SHAde.git
cd SHAde
pip install -e .
```

### Basic Usage

```bash
# Render the latest commit
shade render

# Render a specific commit
shade render abc1234

# Create a gallery of recent commits
shade gallery

# Generate an animated transition
shade animate -a abc1234 -b def5678
```

## Architecture

SHAde is built with a modular architecture:

- **Git Parser**: Extracts commit data and statistics
- **Color Engine**: Generates palettes from commit metadata
- **Renderers**: Multiple visualization algorithms (bars, spiral, poster)
- **SVG Renderer**: High-quality vector graphics output
- **Curator**: Intelligent commit selection for galleries and posters

## Commands

### `render` - Single Commit Artwork

Generate artwork for a single commit.

```bash
# Basic usage
shade render [COMMIT_HASH]

# With options
shade render abc1234 \
  --mode spiral \
  --theme sunset \
  --width 1200 \
  --height 800 \
  --background dark \
  --png
```

**Options:**
- `--mode, -m`: Rendering mode (`bars`, `spiral`) - default: `bars`
- `--theme, -t`: Color theme (`vibrant`, `pastel`, `earth`, `ocean`, `sunset`, `monochrome`) - default: `vibrant`
- `--output, -o`: Output file path (auto-generated if not specified)
- `--width, -w`: Canvas width in pixels - default: `800`
- `--height, -h`: Canvas height in pixels - default: `600`
- `--png/--no-png`: Export PNG in addition to SVG - default: `False`
- `--background, -bg`: Background color (`light`, `dark`) - default: `light`
- `--repo, -r`: Path to Git repository - default: `.`

### `gallery` - Commit History Gallery

Generate an HTML gallery of recent commits.

```bash
# Create a gallery
shade gallery

# Custom gallery
shade gallery \
  --limit 50 \
  --output-dir my-gallery \
  --mode spiral \
  --theme ocean
```

**Options:**
- `--limit, -l`: Maximum number of commits to process - default: `20`
- `--output-dir, -o`: Output directory for gallery - default: `shade_gallery`
- `--width, -w`: Canvas width in pixels - default: `400`
- `--height, -h`: Canvas height in pixels - default: `300`
- `--png/--no-png`: Export PNG thumbnails - default: `True`

### `animate` - Commit Transitions

Create animated transitions between two commits.

```bash
# Basic animation
shade animate -a abc1234 -b def5678

# Custom animation
shade animate \
  -a abc1234 \
  -b def5678 \
  --frames 60 \
  --duration 3.0 \
  --mode spiral \
  --theme sunset
```

**Options:**
- `--commit-a, -a`: First commit SHA (starting point) - **required**
- `--commit-b, -b`: Second commit SHA (ending point) - **required**
- `--frames, -f`: Number of animation frames - default: `30`
- `--duration, -d`: Animation duration in seconds - default: `2.0`
- `--output-dir, -o`: Output directory for frames - default: `shade_animation`

### `poster` - Curated Artwork

Generate a curated poster of visually striking commits.

```bash
# Generate poster
shade poster

# Custom poster
shade poster \
  --layout spiral \
  --width 1920 \
  --height 1080 \
  --png
```

**Options:**
- `--layout, -l`: Poster layout style (`grid` (best), `spiral`, `organic`) - default: `grid`
- `--output, -o`: Output file path (without extension) - default: `poster`
- `--png`: Export as PNG (requires cairosvg)

### `fingerprint` - Repository Signature

Generate a unique repository fingerprint based on the root tree hash.

```bash
# Generate fingerprint
shade fingerprint

# Custom fingerprint
shade fingerprint \
  --mode bars \
  --theme monochrome \
  --background dark
```

## Rendering Modes

### Bars Mode
Creates rhythmic bar patterns with controlled noise and organic variation.
- Perfect for showing commit frequency and intensity
- Supports `--bars-noise` parameter (0-1) for texture control

### Spiral Mode  
Generates flowing spiral patterns that evolve from the commit data.
- Great for visualizing code evolution and growth
- Supports `--spiral-density` parameter for pattern density

## Color Themes

- **Vibrant**: Bold, saturated colors for maximum impact
- **Pastel**: Soft, muted tones for gentle aesthetics
- **Earth**: Natural, organic color palette
- **Ocean**: Cool blues and teals
- **Sunset**: Warm oranges, reds, and purples
- **Monochrome**: Grayscale for classic elegance

## Advanced Usage

### Custom Dimensions
```bash
# Ultra-wide artwork
shade render --width 2560 --height 1080

# Square format
shade render --width 1000 --height 1000

# Mobile-friendly
shade render --width 400 --height 600
```

### High-DPI Export
```bash
# High-resolution PNG
shade render --png --dpi 600

# Gallery with high-DPI thumbnails
shade gallery --png
```

### Repository Analysis
```bash
# Analyze a different repository
shade gallery --repo /path/to/other/repo

# Process more commits
shade gallery --limit 100
```

## 🛠️ How SHAde Works

1. **Hash Analysis**: Extracts entropy from Git commit SHA-256 hashes
2. **Color Generation**: Uses perceptually uniform color spaces (LAB/LCH) for pleasing palettes
3. **Deterministic Rendering**: Pseudorandom number generators seeded with commit data
4. **Geometric Patterns**: Mathematical functions create organic, flowing shapes
5. **Accessibility**: Semantic SVG markup with descriptions and proper contrast

## Requirements

- Python 3.8+
- Git repository
- Optional: `cairosvg` for PNG export

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

### Development Setup

```bash
git clone https://github.com/LalwaniPalash/SHAde.git
cd SHAde
pip install -r requirements.txt
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Roadmap

- [ ] Additional rendering modes (mandala, network, flow)
- [ ] Interactive web gallery
- [ ] Git hooks integration
- [ ] Custom color palette support
- [ ] Batch processing improvements
- [ ] Video export for animations

---

**Made with ❤️ for developers who appreciate the beauty in code.**