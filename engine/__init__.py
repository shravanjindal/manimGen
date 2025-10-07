"""
Manim Animation Rendering Engine

A comprehensive rendering engine for Manim animations with scene detection,
safe execution, and file management capabilities.
"""

from .scene_detector import SceneDetector
from .manim_renderer import ManimRenderer, RenderConfig, RenderResult

__version__ = "1.0.0"
__author__ = "Manim Animation Generator"

__all__ = [
    "SceneDetector",
    "ManimRenderer", 
    "RenderConfig",
    "RenderResult"
] 