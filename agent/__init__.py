"""
Manim Animation Generator - Agent Package

A robust agentic pipeline for generating Manim animations from user queries.
Includes research, planning, and coding agents with structured output.
"""

from .models import (
    ResearchState,
    PlanningState, 
    CodingState,
    OverallState,
    SceneInfo,
    VideoStructure
)

from .agents import (
    ResearchAgent,
    PlanningAgent,
    CodingAgent
)

from .workflow import ManimAnimationWorkflow
from .tools import WebSearchTool

__version__ = "1.0.0"
__author__ = "Manim Animation Generator"

__all__ = [
    "ResearchState",
    "PlanningState", 
    "CodingState",
    "OverallState",
    "SceneInfo",
    "VideoStructure",
    "ResearchAgent",
    "PlanningAgent", 
    "CodingAgent",
    "ManimAnimationWorkflow",
    "WebSearchTool"
] 