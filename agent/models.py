"""
Pydantic models for structured state management in the Manim Animation Generator.

These models ensure type safety and structured output throughout the agent pipeline.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class SearchResult(BaseModel):
    """Individual search result from web research."""
    title: str = Field(description="Title of the search result")
    url: str = Field(description="URL of the source")
    content: str = Field(description="Content/summary of the result")
    relevance_score: float = Field(description="Relevance score (0-1)", default=0.0)


class ResearchState(BaseModel):
    """Output from the Research Agent."""
    query: str = Field(description="Original user query")
    search_results: List[SearchResult] = Field(description="Web search results")
    key_concepts: List[str] = Field(description="Key concepts identified from research")
    explanation_approaches: List[str] = Field(description="Different ways others explain this topic")
    complexity_level: str = Field(description="Assessed complexity: basic, intermediate, advanced")
    recommended_duration: str = Field(description="Recommended video duration: short (30-60s), medium (1-2min), long (2-3min)")
    summary: str = Field(description="Comprehensive summary of research findings")


class SceneInfo(BaseModel):
    """Information about a single scene in the video."""
    scene_number: int = Field(description="Scene number (starting from 1)")
    scene_name: str = Field(description="Descriptive name for the scene class")
    title: str = Field(description="Human-readable title of the scene")
    description: str = Field(description="Detailed description of what should happen in this scene")
    voice_over_text: str = Field(description="Voice-over text for this scene")
    key_visual_elements: List[str] = Field(description="Key visual elements to include")
    animation_style: str = Field(description="Animation style: static, simple, dynamic")
    duration_seconds: int = Field(description="Estimated duration in seconds")
    context_from_previous: Optional[str] = Field(description="Context needed from previous scenes", default=None)
    context_for_next: Optional[str] = Field(description="Context to provide for next scenes", default=None)


class VideoStructure(BaseModel):
    """Overall structure of the video."""
    total_scenes: int = Field(description="Total number of scenes")
    estimated_duration: int = Field(description="Total estimated duration in seconds")
    theme_color: str = Field(description="Main theme color for consistency")
    visual_style: str = Field(description="Overall visual style approach")


class PlanningState(BaseModel):
    """Output from the Planning Agent."""
    video_structure: VideoStructure = Field(description="Overall video structure")
    scenes: List[SceneInfo] = Field(description="Detailed breakdown of all scenes")
    manim_guidelines: List[str] = Field(description="Specific Manim implementation guidelines")
    visual_consistency_notes: List[str] = Field(description="Notes for maintaining visual consistency")
    potential_challenges: List[str] = Field(description="Potential implementation challenges to watch for")


class ElementPosition(BaseModel):
    """Position information for a visual element."""
    element_name: str = Field(description="Name/identifier of the element")
    x_position: float = Field(description="X coordinate")
    y_position: float = Field(description="Y coordinate") 
    width: float = Field(description="Width of the element")
    height: float = Field(description="Height of the element")
    z_index: int = Field(description="Z-index for layering", default=0)


class CodingState(BaseModel):
    """Output from the Coding Agent."""
    scene_info: SceneInfo = Field(description="Original scene information")
    manim_code: str = Field(description="Complete Manim code for the scene")
    element_positions: List[ElementPosition] = Field(description="Tracked positions of all elements", default_factory=list)
    imports_used: List[str] = Field(description="List of imports required", default_factory=list)
    color_scheme: Dict[str, str] = Field(description="Colors used in this scene", default_factory=dict)
    estimated_render_time: int = Field(description="Estimated render time in seconds", default=30)
    complexity_score: int = Field(description="Complexity score 1-10", default=5)
    notes: List[str] = Field(description="Implementation notes and warnings", default_factory=list)


class CompositionResult(BaseModel):
    """Result from video composition process."""
    success: bool = Field(description="Whether composition was successful")
    output_path: Optional[str] = Field(description="Path to final composed video", default=None)
    duration: float = Field(description="Duration of final video in seconds", default=0.0)
    scenes_composed: int = Field(description="Number of scenes successfully composed", default=0)
    transitions_applied: int = Field(description="Number of transitions applied", default=0)
    resolution: tuple = Field(description="Resolution of final video", default=(1920, 1080))
    fps: int = Field(description="Frame rate of final video", default=30)
    error: Optional[str] = Field(description="Error message if composition failed", default=None)
    preview_path: Optional[str] = Field(description="Path to preview video if created", default=None)


class OverallState(BaseModel):
    """Main state that flows through the entire workflow."""
    # Input
    user_query: str = Field(description="Original user query")
    
    # Research phase
    research_completed: bool = Field(description="Whether research phase is completed", default=False)
    research_state: Optional[ResearchState] = Field(description="Research agent output", default=None)
    
    # Planning phase  
    planning_completed: bool = Field(description="Whether planning phase is completed", default=False)
    planning_state: Optional[PlanningState] = Field(description="Planning agent output", default=None)
    
    # Coding phase
    coding_results: List[CodingState] = Field(description="Coding results for each scene", default_factory=list)
    
    # Rendering phase
    render_results: List[Any] = Field(description="Render results for each scene", default_factory=list)
    rendering_completed: bool = Field(description="Whether rendering phase is completed", default=False)
    video_output_dir: Optional[str] = Field(description="Directory where individual scene videos are saved", default=None)
    
    # Composition phase
    composition_completed: bool = Field(description="Whether video composition is completed", default=False)
    composition_result: Optional[CompositionResult] = Field(description="Result from video composition", default=None)
    
    # Final output
    final_video_path: Optional[str] = Field(description="Path to final combined video", default=None)
    workflow_completed: bool = Field(description="Whether entire workflow is completed", default=False)
    
    # Metadata
    processing_time: float = Field(description="Total processing time", default=0.0)
    errors: List[str] = Field(description="Any errors encountered", default_factory=list)


class AgentConfig(BaseModel):
    """Configuration for the agents."""
    model_name: str = Field(description="LLM model to use", default="gpt-4o-mini")
    temperature: float = Field(description="Model temperature", default=0.1)
    max_tokens: int = Field(description="Maximum tokens for response", default=2000)
    tavily_api_key: Optional[str] = Field(description="Tavily API key for search", default=None)
    openai_api_key: Optional[str] = Field(description="OpenAI API key", default=None) 