#!/usr/bin/env python3
"""Command-line interface for SHAde."""

import os
import subprocess
import sys
from pathlib import Path
from typing import Optional, List

import click

from .git_parser import GitParser
from .color_engine import ColorEngine, ColorTheme
from .renderers import BarsRenderer, SpiralRenderer, PosterRenderer
from .svg_renderer import SVGRenderer
from .animation import AnimationEngine, SVGAnimationRenderer


# Available rendering modes
RENDERING_MODES = {
    'bars': BarsRenderer,
    'spiral': SpiralRenderer,
}

# Available themes
THEMES = {
    'vibrant': ColorTheme.VIBRANT,
    'pastel': ColorTheme.PASTEL,
    'earth': ColorTheme.EARTH,
    'ocean': ColorTheme.OCEAN,
    'sunset': ColorTheme.SUNSET,
    'monochrome': ColorTheme.MONOCHROME,
}


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """🎨 SHAde - Transform Git commits into algorithmic art.
    
    Generate beautiful visualizations from your repository's commit history.
    Each commit becomes a unique piece of art based on its metadata, changes,
    and content using advanced algorithms and color theory.
    
    \b
    Quick Examples:
      shade render                    # Art from latest commit
      shade render abc123 --mode spiral --theme ocean
      shade poster --layout grid     # Curated poster
      shade gallery --limit 10       # Gallery of 10 commits
      shade animate --commit-a abc123 --commit-b def456
    
    \b
    Rendering Modes:
      • bars    - Rhythmic patterns with texture and depth
      • spiral  - Flowing curves and organic shapes
      • poster  - Curated grid layouts for wall art
    
    \b
    Color Themes:
      • vibrant    - Bold, saturated colors
      • pastel     - Soft, muted tones
      • earth      - Natural, warm colors
      • ocean      - Cool blues and greens
      • sunset     - Warm oranges and purples
      • monochrome - Grayscale elegance
    
    \b
    Features:
      • Deterministic generation from commit data
      • High-quality SVG and PNG output
      • Intelligent commit curation
      • Smooth animation transitions
    
    Visit https://github.com/LalwaniPalash/shade for more examples and documentation.
    """
    pass


@cli.command()
@click.argument('commit_hash', required=False)
@click.option('--repo', '-r', default='.', 
              help='Path to Git repository (default: current directory)')
@click.option('--mode', '-m', 
              type=click.Choice(list(RENDERING_MODES.keys())), 
              default='bars',
              help='Rendering style: bars (rhythmic patterns) or spiral (flowing curves)')
@click.option('--theme', '-t', 
              type=click.Choice(list(THEMES.keys())), 
              default='vibrant',
              help='Color palette: vibrant, pastel, earth, ocean, sunset, or monochrome')
@click.option('--output', '-o', 
              help='Output file path (auto-generated based on commit if not specified)')
@click.option('--width', '-w', default=800, 
              help='Canvas width in pixels (default: 800)')
@click.option('--height', '-h', default=600, 
              help='Canvas height in pixels (default: 600)')
@click.option('--png/--no-png', default=False, 
              help='Also export PNG version alongside SVG (requires cairosvg)')
@click.option('--dpi', default=300, 
              help='Resolution for PNG export in dots per inch (default: 300)')
@click.option('--palette-size', default=5, 
              help='Number of colors to generate from commit data (default: 5)')
@click.option('--bars-noise', default=0.03, 
              help='Texture intensity for bars mode, 0=smooth to 1=very noisy (default: 0.03)')
@click.option('--spiral-density', default=1.0, 
              help='Pattern density for spiral mode, higher=more detail (default: 1.0)')
@click.option('--background', '-bg', 
              type=click.Choice(['light', 'dark']), 
              default='light',
              help='Background style: light (white) or dark (black)')
@click.option('--verbose', '-v', is_flag=True, 
              help='Show detailed progress and debugging information')
def render(commit_hash: Optional[str], repo: str, mode: str, theme: str,
          output: Optional[str], width: int, height: int, png: bool, dpi: int,
          palette_size: int, bars_noise: float, spiral_density: float, 
          background: str, verbose: bool):
    """🎨 Generate beautiful artwork from a Git commit.
    
    Creates deterministic, reproducible artwork from commit hash data.
    The same commit will always generate identical artwork.
    
    COMMIT_HASH: Git commit SHA to render (uses HEAD if not specified)
    
    \b
    Examples:
      shade render                           # Latest commit, bars mode
      shade render abc1234                   # Specific commit
      shade render --mode spiral --theme sunset  # Spiral with sunset colors
      shade render --width 1920 --height 1080 --png  # HD with PNG export
    """
    try:
        # Initialize Git parser
        if verbose:
            click.echo(f"Parsing repository: {repo}")
        
        git_parser = GitParser(repo)
        
        # Get commit
        if commit_hash:
            commit = git_parser.get_commit(commit_hash)
            if not commit:
                click.echo(f"Error: Commit {commit_hash} not found", err=True)
                sys.exit(1)
        else:
            commit = git_parser.get_latest_commit()
            if not commit:
                click.echo("Error: No commits found in repository", err=True)
                sys.exit(1)
        
        if verbose:
            click.echo(f"Rendering commit: {commit.sha[:7]} - {commit.subject}")
        
        # Generate colors
        color_engine = ColorEngine(THEMES[theme])
        colors = color_engine.generate_palette(commit.sha, palette_size)
        
        if verbose:
            click.echo(f"Generated {len(colors)} colors from theme '{theme}'")
        
        # Create renderer
        renderer_class = RENDERING_MODES[mode]
        renderer_kwargs = {
            'width': width,
            'height': height,
        }
        
        if mode == 'bars':
            renderer_kwargs['bars_noise'] = 0.1  # Default value
        elif mode == 'spiral':
            renderer_kwargs['spiral_density'] = 1.0  # Default value
        
        renderer = renderer_class(**renderer_kwargs)
        
        # Generate output path if not provided
        if not output:
            output = f"shade_{commit.sha[:7]}_{mode}_{theme}.svg"
        
        # Ensure output directory exists
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Render
        if verbose:
            click.echo(f"Rendering with mode '{mode}'...")
        
        result_path = renderer.render(
            commit, colors, str(output_path),
            export_png=png, dpi=dpi, background=background
        )
        
        click.echo(f"✓ Artwork saved: {result_path}")
        
        if png:
            png_path = str(output_path).replace('.svg', '.png')
            if os.path.exists(png_path):
                click.echo(f"✓ PNG exported: {png_path}")
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command()
@click.option('--repo', '-r', default='.', 
              help='Path to Git repository')
@click.option('--output-dir', '-o', default='shade_gallery', 
              help='Output directory for gallery')
@click.option('--limit', '-l', default=20, 
              help='Maximum number of commits to process')
@click.option('--mode', '-m', 
              type=click.Choice(list(RENDERING_MODES.keys())), 
              default='bars',
              help='Rendering mode')
@click.option('--theme', '-t', 
              type=click.Choice(list(THEMES.keys())), 
              default='vibrant',
              help='Color theme')
@click.option('--width', '-w', default=400, 
              help='Canvas width in pixels')
@click.option('--height', '-h', default=300, 
              help='Canvas height in pixels')
@click.option('--png/--no-png', default=True, 
              help='Export PNG thumbnails')
@click.option('--background', '-bg', 
              type=click.Choice(['light', 'dark']), 
              default='light',
              help='Background color (light=white, dark=black)')
@click.option('--verbose', '-v', is_flag=True, 
              help='Verbose output')
def gallery(repo: str, output_dir: str, limit: int, mode: str, theme: str,
           width: int, height: int, png: bool, background: str, verbose: bool):
    """📊 Create a beautiful HTML gallery of commit artwork.
    
    Generates artwork for recent commits and creates an interactive HTML gallery
    with thumbnails, commit information, and navigation. Perfect for showcasing
    your project's visual evolution.
    
    \b
    Examples:
      shade gallery                          # 20 recent commits, default settings
      shade gallery --limit 50               # 50 recent commits
      shade gallery --mode spiral --theme ocean  # Spiral mode with ocean theme
      shade gallery --output-dir my-gallery  # Custom output directory
    """
    try:
        # Initialize components
        git_parser = GitParser(repo)
        color_engine = ColorEngine(THEMES[theme])
        
        # Get recent commits
        if verbose:
            click.echo(f"Fetching up to {limit} recent commits...")
        
        commits = git_parser.get_recent_commits(limit)
        if not commits:
            click.echo("Error: No commits found in repository", err=True)
            sys.exit(1)
        
        if verbose:
            click.echo(f"Found {len(commits)} commits")
        
        # Create output directory
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Create renderer
        renderer_class = RENDERING_MODES[mode]
        renderer_kwargs = {
            'width': width,
            'height': height,
        }
        
        if mode == 'bars':
            renderer_kwargs['bars_noise'] = 0.1  # Default value
        elif mode == 'spiral':
            renderer_kwargs['spiral_density'] = 1.0  # Default value
        
        renderer = renderer_class(**renderer_kwargs)
        
        # Generate artwork for each commit
        gallery_items = []
        
        with click.progressbar(commits, label='Generating artwork') as commit_bar:
            for commit in commit_bar:
                try:
                    # Generate colors
                    colors = color_engine.generate_palette(commit.sha, 5)
                    
                    # Create output filename
                    filename = f"{commit.sha[:7]}_{mode}_{theme}.svg"
                    filepath = output_path / filename
                    
                    # Render
                    renderer.render(
                        commit, colors, str(filepath),
                        export_png=png, dpi=150, background=background  # Lower DPI for gallery
                    )
                    
                    # Add to gallery items
                    png_filename = filename.replace('.svg', '.png')
                    png_filepath = output_path / png_filename
                    
                    gallery_items.append({
                        'commit': commit,
                        'svg_path': filename,
                        'png_path': png_filename if png and png_filepath.exists() else None,
                        'colors': colors
                    })
                    
                except Exception as e:
                    if verbose:
                        click.echo(f"\nError processing {commit.sha[:7]}: {e}")
                    continue
        
        # Generate HTML gallery
        if verbose:
            click.echo("Generating HTML gallery...")
        
        _generate_html_gallery(gallery_items, output_path, mode, theme)
        
        click.echo(f"\n✓ Gallery generated: {output_path / 'index.html'}")
        click.echo(f"✓ {len(gallery_items)} artworks created")
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


def _generate_html_gallery(items: List[dict], output_dir: Path, 
                          mode: str, theme: str) -> None:
    """Generate HTML gallery page.
    
    Args:
        items: List of gallery item dictionaries
        output_dir: Output directory path
        mode: Rendering mode
        theme: Color theme
    """
    html_content = f'''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SHAde Gallery - {mode.title()} / {theme.title()}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f5f5;
            color: #333;
        }}
        .header {{
            text-align: center;
            margin-bottom: 40px;
        }}
        .header h1 {{
            margin: 0;
            color: #2c3e50;
        }}
        .header p {{
            margin: 10px 0 0 0;
            color: #7f8c8d;
        }}
        .gallery {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 20px;
            max-width: 1200px;
            margin: 0 auto;
        }}
        .item {{
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
            transition: transform 0.2s;
        }}
        .item:hover {{
            transform: translateY(-2px);
        }}
        .artwork {{
            width: 100%;
            height: 200px;
            object-fit: cover;
        }}
        .info {{
            padding: 15px;
        }}
        .commit-hash {{
            font-family: 'Monaco', 'Menlo', monospace;
            font-size: 14px;
            color: #e74c3c;
            margin-bottom: 5px;
        }}
        .commit-subject {{
            font-size: 16px;
            margin-bottom: 8px;
            line-height: 1.3;
        }}
        .commit-meta {{
            font-size: 12px;
            color: #7f8c8d;
            margin-bottom: 10px;
        }}
        .palette {{
            display: flex;
            gap: 3px;
            margin-top: 10px;
        }}
        .color {{
            width: 20px;
            height: 20px;
            border-radius: 3px;
            border: 1px solid #ddd;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>SHAde Gallery</h1>
        <p>Mode: {mode.title()} | Theme: {theme.title()} | {len(items)} commits</p>
    </div>
    
    <div class="gallery">
'''
    
    for item in items:
        commit = item['commit']
        # Use PNG if it exists, otherwise use SVG
        image_src = item['png_path'] if item['png_path'] else item['svg_path']
        
        # Format date
        date_str = commit.date.strftime('%Y-%m-%d %H:%M')
        
        # Create color palette HTML
        palette_html = ''.join([
            f'<div class="color" style="background-color: {color.to_hex()}"></div>'
            for color in item['colors']
        ])
        
        html_content += f'''
        <div class="item">
            <img src="{image_src}" alt="Commit {commit.sha[:7]}" class="artwork">
            <div class="info">
                <div class="commit-hash">{commit.sha[:7]}</div>
                <div class="commit-subject">{commit.subject}</div>
                <div class="commit-meta">
                    {commit.author} • {date_str}<br>
                    +{commit.additions} -{commit.deletions}
                </div>
                <div class="palette">{palette_html}</div>
            </div>
        </div>
'''
    
    html_content += '''
    </div>
</body>
</html>
'''
    
    # Write HTML file
    with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(html_content)


@cli.command()
@click.option('--repo', '-r', default='.', 
              help='Path to Git repository')
@click.option('--commit-a', '-a', required=True,
              help='First commit SHA (starting point)')
@click.option('--commit-b', '-b', required=True,
              help='Second commit SHA (ending point, used as tween seed)')
@click.option('--output-dir', '-o', default='shade_animation', 
              help='Output directory for animation frames')
@click.option('--mode', '-m', 
              type=click.Choice(list(RENDERING_MODES.keys())), 
              default='spiral',
              help='Rendering mode')
@click.option('--theme', '-t', 
              type=click.Choice(list(THEMES.keys())), 
              default='sunset',
              help='Color theme')
@click.option('--width', '-w', default=800, 
              help='Canvas width in pixels')
@click.option('--height', '-h', default=600, 
              help='Canvas height in pixels')
@click.option('--frames', '-f', default=30,
              help='Number of animation frames')
@click.option('--duration', '-d', default=2.0,
              help='Animation duration in seconds')
@click.option('--background', '-bg', 
              type=click.Choice(['light', 'dark']), 
              default='dark',
              help='Background color (light=white, dark=black)')
@click.option('--verbose', '-v', is_flag=True, 
              help='Verbose output')
def animate(repo: str, commit_a: str, commit_b: str, output_dir: str, 
           mode: str, theme: str, width: int, height: int, frames: int,
           duration: float, background: str, verbose: bool):
    """🎬 Create animated transitions between two commits.
    
    Generates smooth animated transitions showing the visual evolution
    between two commits. Creates individual frames that can be combined
    into videos or GIFs.
    
    \b
    Examples:
      shade animate -a abc1234 -b def5678    # Basic animation
      shade animate -a HEAD~10 -b HEAD       # Last 10 commits evolution
      shade animate -a abc123 -b def456 --frames 60 --duration 3.0  # Smooth 60fps
      shade animate -a start -b end --mode spiral --theme sunset     # Custom style
    """
    try:
        # Initialize components
        git_parser = GitParser(repo)
        color_engine = ColorEngine(THEMES[theme])
        animation_engine = AnimationEngine(frames=frames, duration=duration)
        
        # Get commits
        if verbose:
            click.echo(f"Fetching commits {commit_a[:7]} and {commit_b[:7]}...")
        
        commit_obj_a = git_parser.get_commit(commit_a)
        commit_obj_b = git_parser.get_commit(commit_b)
        
        if not commit_obj_a:
            click.echo(f"Error: Commit {commit_a} not found", err=True)
            sys.exit(1)
        if not commit_obj_b:
            click.echo(f"Error: Commit {commit_b} not found", err=True)
            sys.exit(1)
        
        # Generate color palettes
        colors_a = color_engine.generate_palette(commit_obj_a.sha, 5)
        colors_b = color_engine.generate_palette(commit_obj_b.sha, 5)
        
        if verbose:
            click.echo(f"Generated color palettes for both commits")
            click.echo(f"Creating {frames} animation frames...")
        
        # Create animation frames
        frame_sequence = animation_engine.create_tween_sequence(
            commit_obj_a, commit_obj_b, colors_a, colors_b
        )
        
        # Create renderer
        renderer_class = RENDERING_MODES[mode]
        renderer_kwargs = {
            'width': width,
            'height': height,
        }
        
        if mode == 'bars':
            renderer_kwargs['bars_noise'] = 0.1
        elif mode == 'spiral':
            renderer_kwargs['spiral_density'] = 1.0
        
        base_renderer = renderer_class(**renderer_kwargs)
        animation_renderer = SVGAnimationRenderer(base_renderer)
        
        # Render animation frames
        base_filename = f"{commit_a[:7]}_to_{commit_b[:7]}_{mode}_{theme}"
        
        with click.progressbar(frame_sequence, label='Rendering frames') as frame_bar:
            generated_files = []
            for frame_data in frame_bar:
                frame_num = frame_data['frame']
                filename = f"{base_filename}_frame_{frame_num:03d}.svg"
                filepath = Path(output_dir) / filename
                
                # Ensure output directory exists
                filepath.parent.mkdir(parents=True, exist_ok=True)
                
                # Create hybrid commit for this frame
                hybrid_commit = animation_renderer._create_hybrid_commit(
                    frame_data['commit_a'], 
                    frame_data['commit_b'], 
                    frame_data['eased_progress']
                )
                
                # Render frame
                base_renderer.render(
                    hybrid_commit,
                    frame_data['colors'],
                    str(filepath),
                    export_png=False,
                    background=background
                )
                
                generated_files.append(str(filepath))
        
        click.echo(f"\n✓ Animation frames generated: {output_dir}/")
        click.echo(f"✓ {len(generated_files)} frames created")
        click.echo(f"\nTo create a GIF or video, use tools like:")
        click.echo(f"  ffmpeg -r {frames/duration} -i {output_dir}/{base_filename}_frame_%03d.svg -vf scale=800:600 output.mp4")
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)





@cli.command()
@click.option('--repo', '-r', default='.', help='Path to Git repository')
@click.option('--output', '-o', default='poster', help='Output file path (without extension)')
@click.option('--layout', '-l', type=click.Choice(['grid', 'spiral', 'organic']), default='grid', help='Poster layout style')
@click.option('--width', '-w', default=1200, help='Canvas width')
@click.option('--height', '-h', default=800, help='Canvas height')
@click.option('--png', is_flag=True, help='Export as PNG (requires cairosvg)')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def poster(repo, output, layout, width, height, png, verbose):
    """🖼️ Generate a curated poster of visually striking commits.
    
    Analyzes your repository's commit history to identify the most visually
    interesting commits and arranges them in an artistic poster layout.
    Perfect for creating wall art or presentation materials.
    
    \b
    Examples:
      shade poster                           # Default grid layout
      shade poster --layout spiral          # Spiral arrangement
      shade poster --width 1920 --height 1080 --png  # HD poster with PNG
      shade poster --layout organic --output my-poster  # Organic layout
    """
    try:
        if verbose:
            click.echo(f"Generating poster for {repo}...", err=True)
        
        # Initialize Git parser
        git_parser = GitParser(repo)
        
        # Get all commits for curation (with stats)
        commits = git_parser.get_recent_commits(limit=1000)  # Get up to 1000 commits with stats
        
        if not commits:
            click.echo("Error: No commits found", err=True)
            return
        
        if verbose:
            click.echo(f"Found {len(commits)} commits, curating the most striking ones...", err=True)
        
        # Initialize poster renderer
        renderer = PosterRenderer(width=width, height=height)
        
        # Render poster
        result_path = renderer.render_poster(
            commits=commits,
            output_path=output,
            layout=layout
        )
        
        if verbose:
            click.echo(f"✓ Poster saved to: {result_path}", err=True)
        
        # Export PNG if requested
        if png:
            try:
                import cairosvg
                png_path = f"{output}.png"
                cairosvg.svg2png(url=result_path, write_to=png_path, dpi=300)
                if verbose:
                    click.echo(f"✓ PNG exported to: {png_path}", err=True)
            except ImportError:
                click.echo("Warning: cairosvg not installed, PNG export skipped", err=True)
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@cli.command()
@click.option('--repo', '-r', default='.', help='Path to Git repository')
@click.option('--output', '-o', default='repo_fingerprint', help='Output file path (without extension)')
@click.option('--mode', '-m', type=click.Choice(['bars', 'spiral']), default='spiral', help='Rendering mode')
@click.option('--theme', '-t', type=click.Choice(['vibrant', 'pastel', 'earth', 'ocean', 'sunset', 'monochrome']), default='vibrant', help='Color theme')
@click.option('--width', '-w', default=800, help='Canvas width')
@click.option('--height', '-h', default=600, help='Canvas height')
@click.option('--png', is_flag=True, help='Export as PNG (requires cairosvg)')
@click.option('--background', '-bg', type=click.Choice(['light', 'dark']), default='light', help='Background color')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def fingerprint(repo, output, mode, theme, width, height, png, background, verbose):
    """🔍 Generate a unique repository fingerprint.
    
    Creates a single, grand artwork that represents your entire repository
    using the root tree hash as a seed. This creates a unique visual signature
    that captures the essence of your entire codebase.
    
    \b
    Examples:
      shade fingerprint                      # Default spiral mode
      shade fingerprint --mode bars          # Bar-style fingerprint
      shade fingerprint --theme monochrome --background dark  # Minimal dark theme
      shade fingerprint --width 1200 --height 1200 --png     # Square format
    """
    try:
        if verbose:
            click.echo(f"Generating repository fingerprint for {repo}...")
        
        # Initialize Git parser
        git_parser = GitParser(repo)
        
        # Get the root tree hash (represents the entire repository state)
        try:
            result = subprocess.run([
                "git", "-C", str(repo),
                "rev-parse", "HEAD^{tree}"
            ], capture_output=True, text=True, check=True)
            root_tree_hash = result.stdout.strip()
            
            if verbose:
                click.echo(f"Root tree hash: {root_tree_hash}")
        except subprocess.CalledProcessError:
            click.echo("Error: Could not get root tree hash", err=True)
            return
        
        # Get repository stats for additional seeding
        commits = git_parser.get_commits(limit=None)  # Get all commits
        total_commits = len(commits)
        
        if verbose:
            click.echo(f"Repository has {total_commits} commits")
        
        # Create a synthetic "commit" object using root tree hash and repo stats
        from datetime import datetime
        from .git_parser import Commit
        fingerprint_commit = Commit(
            sha=root_tree_hash,
            author=f"Repository ({total_commits} commits)",
            date=datetime.now(),
            subject=f"Repository Fingerprint - {total_commits} commits",
            additions=sum(c.additions for c in commits),
            deletions=sum(c.deletions for c in commits)
        )
        
        # Generate colors using the root tree hash
        color_engine = ColorEngine(ColorTheme(theme))
        colors = color_engine.generate_palette(root_tree_hash)
        
        if verbose:
            click.echo(f"Generated {len(colors)} colors from root tree hash")
        
        # Initialize renderer with enhanced parameters for fingerprint
        if mode == 'bars':
            renderer = BarsRenderer(
                width=width, 
                height=height, 
                bars_noise=0.05  # Lower noise for cleaner fingerprint
            )
        else:  # spiral
            renderer = SpiralRenderer(
                width=width, 
                height=height, 
                spiral_density=0.8  # Higher density for more detailed fingerprint
            )
        
        # Render the fingerprint
        renderer.render(
            commit=fingerprint_commit,
            colors=colors,
            output_path=output,
            export_png=png,
            dpi=300,  # High DPI for fingerprint quality
            background=background
        )
        
        click.echo(f"✓ Repository fingerprint generated: {output}")
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


if __name__ == '__main__':
    cli()