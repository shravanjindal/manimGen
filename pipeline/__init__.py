"""
Animation Pipeline System

A comprehensive backend system for managing the entire animation generation workflow
from query to final video output, with real-time progress tracking and robust error handling.
"""

from .core import AnimationPipeline
from .models import PipelineState, SceneProgress, PipelineConfig
from .api import PipelineAPI
from .storage import PipelineStorage
from .progress import ProgressTracker

__version__ = "1.0.0"
__all__ = [
    "AnimationPipeline",
    "PipelineState", 
    "SceneProgress",
    "PipelineConfig",
    "PipelineAPI",
    "PipelineStorage",
    "ProgressTracker"
] 