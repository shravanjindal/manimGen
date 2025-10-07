"""
Progress tracking system for real-time pipeline updates.

Provides callback mechanisms and progress calculation for frontend integration.
"""

import time
from datetime import datetime
from typing import Callable, Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum

try:
    from .models import PipelineStatus, SceneStatus, ProgressCallback
except ImportError:
    # Handle direct execution
    import sys
    import os
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    from pipeline.models import PipelineStatus, SceneStatus, ProgressCallback


class ProgressStage(str, Enum):
    """Progress stages with percentage ranges."""
    INITIALIZING = "initializing"          # 0-5%
    RESEARCHING = "researching"           # 5-25%
    PLANNING = "planning"                 # 25-40%
    CODING = "coding"                     # 40-70%
    RENDERING = "rendering"               # 70-95%
    COMPOSING = "composing"               # 95-100%
    COMPLETED = "completed"               # 100%
    FAILED = "failed"                     # Any%


@dataclass
class ProgressUpdate:
    """Represents a single progress update."""
    stage: str
    progress_percentage: float
    details: str
    timestamp: datetime
    scene_info: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class ProgressTracker:
    """Manages progress tracking and callbacks for pipeline execution."""
    
    def __init__(self, callback: Optional[ProgressCallback] = None, update_interval: float = 2.0):
        """
        Initialize progress tracker.
        
        Args:
            callback: Function to call with progress updates
            update_interval: Minimum seconds between progress updates
        """
        self.callback = callback
        self.update_interval = update_interval
        self.last_update_time = 0.0
        self.current_stage = ProgressStage.INITIALIZING
        self.current_progress = 0.0
        self.stage_start_time = time.time()
        self.total_scenes = 0
        self.completed_scenes = 0
        self.failed_scenes = 0
        
        # Stage progress ranges
        self.stage_ranges = {
            ProgressStage.INITIALIZING: (0, 5),
            ProgressStage.RESEARCHING: (5, 25),
            ProgressStage.PLANNING: (25, 40),
            ProgressStage.CODING: (40, 70),
            ProgressStage.RENDERING: (70, 95),
            ProgressStage.COMPOSING: (95, 100),
            ProgressStage.COMPLETED: (100, 100),
            ProgressStage.FAILED: (0, 100)  # Can fail at any stage
        }
        
        # Detailed progress history
        self.progress_history: List[ProgressUpdate] = []
    
    def set_total_scenes(self, total: int):
        """Set the total number of scenes for progress calculation."""
        self.total_scenes = total
    
    def update_stage(self, stage: ProgressStage, details: str = ""):
        """Move to a new stage of the pipeline."""
        self.current_stage = stage
        self.stage_start_time = time.time()
        
        # Calculate base progress for this stage
        start_pct, _ = self.stage_ranges[stage]
        self.current_progress = start_pct
        
        self._send_update(details or f"Starting {stage.value} phase")
    
    def update_stage_progress(self, stage_progress: float, details: str = ""):
        """
        Update progress within the current stage.
        
        Args:
            stage_progress: Progress within current stage (0.0 to 1.0)
            details: Detailed description of current activity
        """
        start_pct, end_pct = self.stage_ranges[self.current_stage]
        stage_range = end_pct - start_pct
        
        # Calculate overall progress
        self.current_progress = start_pct + (stage_progress * stage_range)
        
        self._send_update(details)
    
    def update_scene_progress(self, scene_number: int, scene_status: SceneStatus, details: str = ""):
        """Update progress for a specific scene."""
        if self.current_stage == ProgressStage.CODING:
            # During coding phase, progress is based on scenes coded
            if scene_status in [SceneStatus.COMPLETED, SceneStatus.FAILED, SceneStatus.SKIPPED]:
                if scene_status == SceneStatus.COMPLETED:
                    self.completed_scenes += 1
                elif scene_status in [SceneStatus.FAILED, SceneStatus.SKIPPED]:
                    self.failed_scenes += 1
            
            if self.total_scenes > 0:
                scenes_processed = self.completed_scenes + self.failed_scenes
                stage_progress = scenes_processed / self.total_scenes
                self.update_stage_progress(stage_progress, details)
        
        elif self.current_stage == ProgressStage.RENDERING:
            # During rendering phase, track scene rendering
            if self.total_scenes > 0:
                stage_progress = scene_number / self.total_scenes
                self.update_stage_progress(stage_progress, details)
        
        # Include scene-specific information
        scene_info = {
            "scene_number": scene_number,
            "scene_status": scene_status.value,
            "total_scenes": self.total_scenes,
            "completed_scenes": self.completed_scenes,
            "failed_scenes": self.failed_scenes
        }
        
        self._send_update(details, scene_info=scene_info)
    
    def report_error(self, error: str, stage: Optional[str] = None):
        """Report an error during pipeline execution."""
        error_stage = stage or self.current_stage.value
        details = f"Error in {error_stage}: {error}"
        self._send_update(details, error=error)
    
    def complete_pipeline(self, success: bool = True, final_details: str = ""):
        """Mark pipeline as completed."""
        if success:
            self.current_stage = ProgressStage.COMPLETED
            self.current_progress = 100.0
            details = final_details or "Pipeline completed successfully"
        else:
            self.current_stage = ProgressStage.FAILED
            details = final_details or "Pipeline failed"
        
        self._send_update(details, force=True)
    
    def _send_update(self, details: str, scene_info: Optional[Dict[str, Any]] = None, error: Optional[str] = None, force: bool = False):
        """Send progress update to callback if enough time has passed."""
        current_time = time.time()
        
        # Check if enough time has passed or if this is a forced update
        if not force and (current_time - self.last_update_time) < self.update_interval:
            return
        
        # Create progress update
        update = ProgressUpdate(
            stage=self.current_stage.value,
            progress_percentage=self.current_progress,
            details=details,
            timestamp=datetime.now(),
            scene_info=scene_info,
            error=error
        )
        
        # Add to history
        self.progress_history.append(update)
        
        # Call callback if provided
        if self.callback:
            try:
                self.callback(
                    update.stage,
                    update.progress_percentage,
                    update.details
                )
            except Exception as e:
                # Don't let callback errors stop the pipeline
                print(f"Warning: Progress callback failed: {e}")
        
        self.last_update_time = current_time
    
    def get_current_status(self) -> Dict[str, Any]:
        """Get current progress status."""
        return {
            "stage": self.current_stage.value,
            "progress_percentage": self.current_progress,
            "total_scenes": self.total_scenes,
            "completed_scenes": self.completed_scenes,
            "failed_scenes": self.failed_scenes,
            "elapsed_time": time.time() - self.stage_start_time,
            "last_update": self.progress_history[-1].dict() if self.progress_history else None
        }
    
    def get_progress_summary(self) -> Dict[str, Any]:
        """Get a summary of all progress updates."""
        return {
            "current_status": self.get_current_status(),
            "total_updates": len(self.progress_history),
            "recent_updates": [update.dict() for update in self.progress_history[-5:]],  # Last 5 updates
            "stage_breakdown": {
                "completed_scenes": self.completed_scenes,
                "failed_scenes": self.failed_scenes,
                "remaining_scenes": max(0, self.total_scenes - self.completed_scenes - self.failed_scenes)
            }
        }


class DetailedProgressTracker(ProgressTracker):
    """Extended progress tracker with more detailed scene-level tracking."""
    
    def __init__(self, callback: Optional[ProgressCallback] = None, update_interval: float = 1.0):
        super().__init__(callback, update_interval)
        self.scene_details: Dict[int, Dict[str, Any]] = {}
        self.current_scene = None
    
    def start_scene(self, scene_number: int, scene_name: str, description: str = ""):
        """Start tracking a specific scene."""
        self.current_scene = scene_number
        self.scene_details[scene_number] = {
            "scene_name": scene_name,
            "description": description,
            "status": SceneStatus.PENDING.value,
            "started_at": datetime.now().isoformat(),
            "code_iterations": 0,
            "render_attempts": 0,
            "errors": []
        }
        
        details = f"Starting Scene {scene_number}: {scene_name}"
        self._send_update(details, scene_info=self.scene_details[scene_number])
    
    def update_scene_code_iteration(self, scene_number: int, iteration: int, success: bool, error: Optional[str] = None):
        """Update code generation progress for a scene."""
        if scene_number not in self.scene_details:
            return
        
        self.scene_details[scene_number]["code_iterations"] = iteration
        self.scene_details[scene_number]["status"] = SceneStatus.GENERATING_CODE.value
        
        if error:
            self.scene_details[scene_number]["errors"].append(error)
            details = f"Scene {scene_number}: Code iteration {iteration} failed - {error[:100]}..."
        else:
            details = f"Scene {scene_number}: Code iteration {iteration} successful"
        
        self._send_update(details, scene_info=self.scene_details[scene_number])
    
    def update_scene_render_attempt(self, scene_number: int, attempt: int, success: bool, error: Optional[str] = None):
        """Update rendering progress for a scene."""
        if scene_number not in self.scene_details:
            return
        
        self.scene_details[scene_number]["render_attempts"] = attempt
        self.scene_details[scene_number]["status"] = SceneStatus.RENDERING.value
        
        if error:
            self.scene_details[scene_number]["errors"].append(error)
            details = f"Scene {scene_number}: Render attempt {attempt} failed - {error[:100]}..."
        else:
            details = f"Scene {scene_number}: Render attempt {attempt} successful"
        
        self._send_update(details, scene_info=self.scene_details[scene_number])
    
    def complete_scene(self, scene_number: int, status: SceneStatus, output_path: Optional[str] = None):
        """Mark a scene as completed with final status."""
        if scene_number not in self.scene_details:
            return
        
        self.scene_details[scene_number]["status"] = status.value
        self.scene_details[scene_number]["completed_at"] = datetime.now().isoformat()
        
        if output_path:
            self.scene_details[scene_number]["output_path"] = output_path
        
        if status == SceneStatus.COMPLETED:
            self.completed_scenes += 1
            details = f"Scene {scene_number}: Completed successfully"
        elif status == SceneStatus.FAILED:
            self.failed_scenes += 1
            details = f"Scene {scene_number}: Failed after all attempts"
        elif status == SceneStatus.SKIPPED:
            self.failed_scenes += 1
            details = f"Scene {scene_number}: Skipped due to repeated failures"
        
        self._send_update(details, scene_info=self.scene_details[scene_number])
    
    def get_scene_details(self, scene_number: int) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific scene."""
        return self.scene_details.get(scene_number)
    
    def get_all_scene_details(self) -> Dict[int, Dict[str, Any]]:
        """Get detailed information about all scenes."""
        return self.scene_details.copy()


def create_progress_tracker(detailed: bool = True, callback: Optional[ProgressCallback] = None, update_interval: float = 2.0) -> ProgressTracker:
    """Factory function to create appropriate progress tracker."""
    if detailed:
        return DetailedProgressTracker(callback, update_interval)
    else:
        return ProgressTracker(callback, update_interval) 