"""
Comprehensive data models for the Animation Pipeline System.

These models define the structure for all data flowing through the pipeline,
including query states, scene progress, and configuration.
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any, Callable
from pydantic import BaseModel, Field
import hashlib
import json

# Import existing models from agent system
from agent.models import AgentConfig, SearchResult, VideoStructure, SceneInfo, PlanningState


class PipelineStatus(str, Enum):
    """Overall pipeline execution status."""
    PENDING = "pending"
    RESEARCHING = "researching"
    PLANNING = "planning"
    CODING = "coding"
    RENDERING = "rendering"
    COMPOSING = "composing"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL_SUCCESS = "partial_success"


class SceneStatus(str, Enum):
    """Individual scene processing status."""
    PENDING = "pending"
    GENERATING_CODE = "generating_code"
    FIXING_CODE = "fixing_code"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class CodeIteration(BaseModel):
    """Represents a single attempt at generating/fixing scene code."""
    iteration_number: int = Field(description="Iteration number (1, 2, 3...)")
    generated_code: str = Field(description="The Manim code generated")
    error_message: Optional[str] = Field(default=None, description="Error if generation failed")
    fix_attempt: bool = Field(default=False, description="Whether this was a fix attempt")
    timestamp: datetime = Field(default_factory=datetime.now)
    success: bool = Field(description="Whether this iteration was successful")
    render_time_seconds: Optional[float] = Field(default=None, description="Time taken to render")
    validation_render_path: Optional[str] = Field(default=None, description="Path to validation render if successful")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class SceneProgress(BaseModel):
    """Complete progress tracking for a single scene."""
    scene_number: int = Field(description="Scene number in sequence")
    scene_name: str = Field(description="Scene class/identifier name")
    scene_plan: str = Field(description="High-level plan for this scene")
    scene_description: str = Field(description="Detailed scene description")
    scene_voiceover: str = Field(description="Voice-over text for the scene")
    
    # Code generation tracking
    code_iterations: List[CodeIteration] = Field(default_factory=list, description="All code generation attempts")
    current_code: Optional[str] = Field(default=None, description="Latest working code")
    
    # Rendering tracking
    rendered_scene_location: Optional[str] = Field(default=None, description="Path to rendered video file")
    render_attempts: int = Field(default=0, description="Number of render attempts")
    
    # Status and errors
    status: SceneStatus = Field(default=SceneStatus.PENDING)
    error_logs: List[str] = Field(default_factory=list, description="All errors encountered")
    skip_reason: Optional[str] = Field(default=None, description="Reason if scene was skipped")
    
    # Timing
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    
    def add_code_iteration(self, code: str, error: Optional[str] = None, fix_attempt: bool = False, validation_render_path: Optional[str] = None) -> CodeIteration:
        """Add a new code iteration."""
        iteration = CodeIteration(
            iteration_number=len(self.code_iterations) + 1,
            generated_code=code,
            error_message=error,
            fix_attempt=fix_attempt,
            success=error is None,
            validation_render_path=validation_render_path
        )
        self.code_iterations.append(iteration)
        
        if error is None:
            self.current_code = code
            
        return iteration
    
    def get_latest_successful_code(self) -> Optional[str]:
        """Get the most recent successful code."""
        for iteration in reversed(self.code_iterations):
            if iteration.success:
                return iteration.generated_code
        return None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }


class PipelineMetrics(BaseModel):
    """Performance and execution metrics."""
    total_execution_time: Optional[float] = Field(default=None, description="Total pipeline execution time")
    research_time: Optional[float] = Field(default=None)
    planning_time: Optional[float] = Field(default=None)
    coding_time: Optional[float] = Field(default=None)
    rendering_time: Optional[float] = Field(default=None)
    composition_time: Optional[float] = Field(default=None)
    
    # Success metrics
    scenes_attempted: int = Field(default=0)
    scenes_completed: int = Field(default=0)
    scenes_failed: int = Field(default=0)
    scenes_skipped: int = Field(default=0)
    
    # Error metrics
    total_code_iterations: int = Field(default=0)
    total_render_attempts: int = Field(default=0)
    
    def calculate_success_rate(self) -> float:
        """Calculate overall success rate."""
        if self.scenes_attempted == 0:
            return 0.0
        return (self.scenes_completed / self.scenes_attempted) * 100


class PipelineState(BaseModel):
    """Complete state of a pipeline execution."""
    # Core query information
    query: str = Field(description="Original user query")
    query_hash: str = Field(description="Unique hash for this query")
    timestamp: datetime = Field(default_factory=datetime.now, description="When pipeline was started")
    
    # Configuration
    agent_config: AgentConfig = Field(description="Agent configuration used")
    
    # Research phase results
    search_results: List[SearchResult] = Field(default_factory=list, description="Web search results")
    research_completed: bool = Field(default=False)
    research_summary: Optional[str] = Field(default=None, description="Summary of research findings")
    
    # Planning phase results
    plan: Optional["PlanningState"] = Field(default=None, description="Complete video plan")
    planning_completed: bool = Field(default=False)
    
    # Scene processing
    scenes: List[SceneProgress] = Field(default_factory=list, description="All scene progress data")
    
    # Final output
    final_rendered_location: Optional[str] = Field(default=None, description="Path to final composed video")
    
    # Status tracking
    overall_status: PipelineStatus = Field(default=PipelineStatus.PENDING)
    progress_percentage: float = Field(default=0.0, description="Overall completion percentage")
    current_stage: str = Field(default="Initializing", description="Current processing stage")
    
    # Error handling
    error_logs: List[str] = Field(default_factory=list, description="All errors encountered")
    has_partial_success: bool = Field(default=False, description="Whether pipeline completed with some failures")
    
    # Metrics and metadata
    metrics: PipelineMetrics = Field(default_factory=PipelineMetrics)
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    # File organization
    output_directory: Optional[str] = Field(default=None, description="Base output directory for this pipeline")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    @classmethod
    def create_from_query(cls, query: str, agent_config: AgentConfig) -> "PipelineState":
        """Create a new pipeline state from a query."""
        query_hash = cls.generate_query_hash(query)
        return cls(
            query=query,
            query_hash=query_hash,
            agent_config=agent_config
        )
    
    @staticmethod
    def generate_query_hash(query: str) -> str:
        """Generate a unique hash for a query."""
        # Include timestamp to allow same query at different times
        timestamp_str = datetime.now().strftime("%Y%m%d%H")  # Hour-level granularity
        combined = f"{query.strip().lower()}_{timestamp_str}"
        return hashlib.md5(combined.encode()).hexdigest()
    
    def update_progress(self, stage: str, percentage: float, details: Optional[str] = None):
        """Update pipeline progress."""
        self.current_stage = stage
        self.progress_percentage = min(100.0, max(0.0, percentage))
        
        if details:
            self.metadata["last_update"] = details
            self.metadata["last_update_time"] = datetime.now().isoformat()
    
    def add_error(self, error: str, stage: Optional[str] = None):
        """Add an error to the error log."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        stage_info = f"[{stage}] " if stage else ""
        formatted_error = f"{timestamp} - {stage_info}{error}"
        self.error_logs.append(formatted_error)
    
    def get_completion_summary(self) -> Dict[str, Any]:
        """Get a summary of pipeline completion."""
        return {
            "query": self.query,
            "status": self.overall_status,
            "progress": self.progress_percentage,
            "scenes_total": len(self.scenes),
            "scenes_completed": self.metrics.scenes_completed,
            "scenes_failed": self.metrics.scenes_failed,
            "has_final_video": self.final_rendered_location is not None,
            "execution_time": self.metrics.total_execution_time,
            "success_rate": self.metrics.calculate_success_rate()
        }


class PipelineConfig(BaseModel):
    """Configuration for pipeline execution."""
    # Agent configuration
    agent_config: AgentConfig = Field(description="Configuration for AI agents")
    
    # Storage configuration
    storage_path: str = Field(default="./pipeline_data", description="Base path for storing pipeline data")
    output_path: str = Field(default="./outputs", description="Base path for output files")
    
    # Execution configuration
    max_code_iterations: int = Field(default=3, description="Max code generation attempts per scene")
    max_render_attempts: int = Field(default=2, description="Max render attempts per scene")
    continue_on_scene_failure: bool = Field(default=True, description="Continue pipeline if individual scenes fail")
    skip_scene_threshold: int = Field(default=2, description="Skip scene after this many failures")
    
    # Progress configuration
    progress_update_interval: float = Field(default=2.0, description="Seconds between progress updates")
    
    # Cache configuration
    cache_enabled: bool = Field(default=True, description="Enable query result caching")
    cache_research_results: bool = Field(default=True, description="Cache research results")
    
    # Performance configuration
    parallel_rendering: bool = Field(default=False, description="Enable parallel scene rendering")
    cleanup_temp_files: bool = Field(default=True, description="Clean up temporary files")
    
    # Quality configuration
    render_quality: str = Field(default="medium_quality", description="Rendering quality preset")
    
    def get_render_config(self) -> Dict[str, Any]:
        """Get rendering configuration for the engine."""
        quality_configs = {
            "low_quality": {"quality": "low_quality", "frame_rate": 15},
            "medium_quality": {"quality": "medium_quality", "frame_rate": 30},
            "high_quality": {"quality": "high_quality", "frame_rate": 60}
        }
        return quality_configs.get(self.render_quality, quality_configs["medium_quality"])


# Callback type for progress updates
ProgressCallback = Callable[[str, float, str], None] 