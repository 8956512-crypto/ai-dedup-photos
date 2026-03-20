#!/usr/bin/env python3
"""Setup configuration for AI Photo Deduper"""

from setuptools import setup, find_packages

setup(
    name="ai-photo-deduper",
    version="1.0.0",
    description="AI-powered photo deduplication tool using perceptual hashing",
    author="8956512-crypto",
    author_email="",
    url="https://github.com/8956512-crypto/ai-dedup-photos",
    license="MIT",
    py_modules=["dedup"],
    install_requires=[
        "imagehash>=4.3.2",
        "Pillow>=10.0.0",
        "scipy>=1.11.0",
        "tqdm>=4.66.0",
    ],
    entry_points={
        "console_scripts": [
            "ai-dedup=dedup:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Graphics",
    ],
    python_requires=">=3.8",
)
