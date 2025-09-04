#!/usr/bin/env python3
"""Setup script for SHAde - Artistic Git Commit Visualization Tool."""

from setuptools import setup, find_packages
import os

# Read the contents of README file
this_directory = os.path.abspath(os.path.dirname(__file__))
with open(os.path.join(this_directory, 'README.md'), encoding='utf-8') as f:
    long_description = f.read()

setup(
    name="shade",
    version="0.1.0",
    author="SHAde Contributors",
    author_email="",
    description="Transform Git commits into beautiful, algorithmic art",
    long_description=long_description,
    long_description_content_type="text/markdown",
    keywords="git visualization art svg algorithm commit history",
    project_urls={
        "Bug Reports": "https://github.com/LalwaniPalash/shade/issues",
        "Source": "https://github.com/LalwaniPalash/shade",
        "Documentation": "https://github.com/LalwaniPalash/shade#readme",
    },
    url="https://github.com/LalwaniPalash/shade",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Version Control :: Git",
        "Topic :: Multimedia :: Graphics",
        "Topic :: Artistic Software",
    ],
    python_requires=">=3.8",
    install_requires=[
        "click>=8.0.0",
        "numpy>=1.21.0",
        "svgwrite>=1.4.0",
        "jinja2>=3.0.0",
        "Pillow>=8.0.0",
        "pygments>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=0.991",
        ],
        "performance": [
            "numba>=0.56.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "shade=shade.cli:cli",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)