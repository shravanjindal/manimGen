"""
Video Composition Module for the Manim Animation Generator.

This module handles combining individual scene videos into a final cohesive video
with smooth transitions between scenes.
"""

import os
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
from dataclasses import dataclass
from enum import Enum

# Fix PIL.Image.ANTIALIAS compatibility issue
try:
    import PIL.Image
    if not hasattr(PIL.Image, 'ANTIALIAS'):
        PIL.Image.ANTIALIAS = PIL.Image.LANCZOS
    if not hasattr(PIL.Image, 'LINEAR'):
        PIL.Image.LINEAR = PIL.Image.BILINEAR
except ImportError:
    pass

try:
    from moviepy.editor import VideoFileClip, concatenate_videoclips
    from moviepy.video.fx.all import fadeout, fadein
    MOVIEPY_AVAILABLE = True
    print("✅ MoviePy imported successfully")
except ImportError as e:
    print(f"❌ MoviePy import failed: {e}")
    MOVIEPY_AVAILABLE = False

logger = logging.getLogger(__name__)


class TransitionType(Enum):
    """Types of transitions between scenes."""
    NONE = "none"
    FADE = "fade"
    CROSSFADE = "crossfade"
    SLIDE_LEFT = "slide_left"
    SLIDE_RIGHT = "slide_right"
    BLACK_TRANSITION = "black_transition"


@dataclass
class SceneVideo:
    """Information about an individual scene video."""
    path: Path
    scene_name: str
    duration: float
    success: bool
    order: int


@dataclass
class TransitionConfig:
    """Configuration for transitions between scenes."""
    type: TransitionType = TransitionType.FADE
    duration: float = 0.5  # Duration of transition in seconds
    black_screen_duration: float = 0.2  # For black transitions


@dataclass
class CompositionConfig:
    """Configuration for video composition."""
    output_path: Path
    output_filename: str = "final_animation.mp4"
    fps: int = 30
    resolution: tuple = (1920, 1080)
    codec: str = "libx264"
    audio_codec: str = "aac"
    bitrate: str = "5000k"
    transitions: TransitionConfig = None
    add_intro_outro_padding: bool = True
    intro_padding: float = 1.0  # Seconds of fade-in at start
    outro_padding: float = 1.0  # Seconds of fade-out at end
    background_color: tuple = (30, 30, 30)  # RGB values for background


class VideoComposer:
    """
    Handles composition of individual scene videos into a final cohesive video.
    """
    
    def __init__(self, config: CompositionConfig):
        """Initialize the video composer."""
        self.config = config
        if not MOVIEPY_AVAILABLE:
            raise ImportError("MoviePy is required for video composition. Install with: pip install moviepy")
        
        # Set up logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Ensure output directory exists
        self.config.output_path.mkdir(parents=True, exist_ok=True)
    
    def compose_video(
        self, 
        scene_videos: List[SceneVideo], 
        planning_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compose individual scene videos into a final video.
        
        Args:
            scene_videos: List of SceneVideo objects with paths to individual videos
            planning_info: Optional planning information for better composition
            
        Returns:
            Dictionary with composition results
        """
        self.logger.info(f"🎬 Starting video composition with {len(scene_videos)} scenes")
        
        try:
            # Filter successful videos and sort by order
            valid_videos = [v for v in scene_videos if v.success and v.path.exists()]
            valid_videos.sort(key=lambda x: x.order)
            
            if not valid_videos:
                return {
                    "success": False,
                    "error": "No valid scene videos found for composition",
                    "output_path": None
                }
            
            self.logger.info(f"📹 Composing {len(valid_videos)} valid scenes")
            
            # Load video clips
            clips = self._load_video_clips(valid_videos)
            
            # Apply transitions and combine
            final_clip = self._apply_transitions_and_combine(clips)
            
            # Add intro/outro effects
            if self.config.add_intro_outro_padding:
                final_clip = self._add_intro_outro_effects(final_clip)
            
            # Generate output path
            output_file = self.config.output_path / self.config.output_filename
            
            # Export final video
            self.logger.info(f"💾 Exporting final video to {output_file}")
            final_clip.write_videofile(
                str(output_file),
                fps=self.config.fps,
                codec=self.config.codec,
                audio_codec=self.config.audio_codec,
                bitrate=self.config.bitrate,
                verbose=False,
                logger=None  # Suppress moviepy logs
            )
            
            # Clean up
            final_clip.close()
            for clip in clips:
                clip.close()
            
            # Calculate final duration
            final_duration = sum(v.duration for v in valid_videos)
            if self.config.transitions and self.config.transitions.type != TransitionType.NONE:
                # Add transition durations
                num_transitions = len(valid_videos) - 1
                final_duration += num_transitions * self.config.transitions.duration
            
            if self.config.add_intro_outro_padding:
                final_duration += self.config.intro_padding + self.config.outro_padding
            
            self.logger.info(f"✅ Video composition completed successfully")
            
            return {
                "success": True,
                "output_path": str(output_file),
                "duration": final_duration,
                "scenes_composed": len(valid_videos),
                "transitions_applied": len(valid_videos) - 1 if len(valid_videos) > 1 else 0,
                "resolution": self.config.resolution,
                "fps": self.config.fps
            }
            
        except Exception as e:
            self.logger.error(f"❌ Video composition failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "output_path": None
            }
    
    def _load_video_clips(self, scene_videos: List[SceneVideo]) -> List['VideoFileClip']:
        """Load video clips from scene video files."""
        clips = []
        
        for scene_video in scene_videos:
            try:
                self.logger.info(f"📂 Loading {scene_video.scene_name} from {scene_video.path}")
                clip = VideoFileClip(str(scene_video.path))
                
                # Resize if needed
                if clip.size != self.config.resolution:
                    clip = clip.resize(self.config.resolution)
                
                clips.append(clip)
                
            except Exception as e:
                self.logger.warning(f"⚠️  Failed to load {scene_video.path}: {e}")
                continue
        
        return clips
    
    def _apply_transitions_and_combine(self, clips: List['VideoFileClip']) -> 'VideoFileClip':
        """Apply transitions between clips and combine them."""
        if len(clips) == 0:
            raise ValueError("No clips to combine")
        
        if len(clips) == 1:
            return clips[0]
        
        transition_config = self.config.transitions or TransitionConfig()
        
        if transition_config.type == TransitionType.NONE:
            # Simple concatenation
            return concatenate_videoclips(clips, method="compose")
        
        elif transition_config.type == TransitionType.FADE:
            return self._apply_fade_transitions(clips, transition_config)
        
        elif transition_config.type == TransitionType.CROSSFADE:
            return self._apply_crossfade_transitions(clips, transition_config)
        
        elif transition_config.type == TransitionType.BLACK_TRANSITION:
            return self._apply_black_transitions(clips, transition_config)
        
        else:
            # Fallback to simple concatenation
            self.logger.warning(f"Unsupported transition type: {transition_config.type}")
            return concatenate_videoclips(clips, method="compose")
    
    def _apply_fade_transitions(self, clips: List['VideoFileClip'], config: TransitionConfig) -> 'VideoFileClip':
        """Apply fade-out/fade-in transitions between clips."""
        processed_clips = []
        
        for i, clip in enumerate(clips):
            current_clip = clip.copy()
            
            # Add fade-out to all clips except the last
            if i < len(clips) - 1:
                current_clip = current_clip.fx(fadeout, config.duration)
            
            # Add fade-in to all clips except the first
            if i > 0:
                current_clip = current_clip.fx(fadein, config.duration)
            
            processed_clips.append(current_clip)
        
        return concatenate_videoclips(processed_clips, method="compose")
    
    def _apply_crossfade_transitions(self, clips: List['VideoFileClip'], config: TransitionConfig) -> 'VideoFileClip':
        """Apply crossfade transitions between clips."""
        if len(clips) < 2:
            return clips[0] if clips else None
        
        # Start with the first clip
        result = clips[0]
        
        for i in range(1, len(clips)):
            # Apply crossfade between result and next clip
            next_clip = clips[i]
            
            # Create crossfade effect
            result = result.fx(fadeout, config.duration)
            next_clip = next_clip.fx(fadein, config.duration)
            
            # Combine with overlap
            result = concatenate_videoclips([result, next_clip], method="compose")
        
        return result
    
    def _apply_black_transitions(self, clips: List['VideoFileClip'], config: TransitionConfig) -> 'VideoFileClip':
        """Apply black screen transitions between clips."""
        processed_clips = []
        
        for i, clip in enumerate(clips):
            processed_clips.append(clip)
            
            # Add black screen between clips (except after the last one)
            if i < len(clips) - 1:
                # Create a simple black clip using existing video properties
                try:
                    # Use the first clip's properties to create black screen
                    black_clip = clips[0].subclip(0, config.black_screen_duration).fx(fadeout, config.black_screen_duration)
                    # Make it completely black by reducing brightness
                    black_clip = black_clip.fx(lambda clip: clip.set_opacity(0))
                    processed_clips.append(black_clip)
                except:
                    # If black screen creation fails, just add a pause
                    pass
        
        return concatenate_videoclips(processed_clips, method="compose")
    
    def _add_intro_outro_effects(self, clip: 'VideoFileClip') -> 'VideoFileClip':
        """Add intro and outro fade effects."""
        # Add fade-in at the beginning
        if self.config.intro_padding > 0:
            clip = clip.fx(fadein, self.config.intro_padding)
        
        # Add fade-out at the end
        if self.config.outro_padding > 0:
            clip = clip.fx(fadeout, self.config.outro_padding)
        
        return clip
    
    def create_preview_composition(
        self, 
        scene_videos: List[SceneVideo], 
        max_duration: float = 30.0
    ) -> Dict[str, Any]:
        """
        Create a quick preview composition with shortened clips.
        
        Args:
            scene_videos: List of scene videos
            max_duration: Maximum duration for preview
            
        Returns:
            Composition result dictionary
        """
        self.logger.info(f"🎬 Creating preview composition (max {max_duration}s)")
        
        # Calculate preview duration per clip
        valid_videos = [v for v in scene_videos if v.success and v.path.exists()]
        if not valid_videos:
            return {"success": False, "error": "No valid videos for preview"}
        
        preview_duration_per_clip = min(5.0, max_duration / len(valid_videos))
        
        try:
            clips = []
            for scene_video in valid_videos:
                clip = VideoFileClip(str(scene_video.path))
                # Take first few seconds of each clip
                preview_clip = clip.subclip(0, min(preview_duration_per_clip, clip.duration))
                clips.append(preview_clip)
            
            # Simple concatenation for preview
            preview_composition = concatenate_videoclips(clips, method="compose")
            
            # Add quick fade effects
            preview_composition = preview_composition.fx(fadein, 0.5).fx(fadeout, 0.5)
            
            # Export preview
            preview_path = self.config.output_path / "preview_composition.mp4"
            preview_composition.write_videofile(
                str(preview_path),
                fps=15,  # Lower FPS for faster processing
                codec=self.config.codec,
                bitrate="2000k",  # Lower bitrate for smaller file
                verbose=False,
                logger=None
            )
            
            # Clean up
            preview_composition.close()
            for clip in clips:
                clip.close()
            
            self.logger.info(f"✅ Preview composition created: {preview_path}")
            
            return {
                "success": True,
                "output_path": str(preview_path),
                "duration": preview_composition.duration,
                "scenes_included": len(valid_videos)
            }
            
        except Exception as e:
            self.logger.error(f"❌ Preview composition failed: {e}")
            return {"success": False, "error": str(e)}


def create_scene_videos_from_render_results(render_results: List[Any], output_dir: Path) -> List[SceneVideo]:
    """
    Convert render results to SceneVideo objects.
    
    Args:
        render_results: List of render results from the workflow
        output_dir: Directory containing the rendered videos
        
    Returns:
        List of SceneVideo objects
    """
    scene_videos = []
    
    for i, result in enumerate(render_results):
        if hasattr(result, 'output_path') and result.output_path:
            video_path = Path(result.output_path)
        else:
            # Try to find the video file in output directory
            scene_name = getattr(result, 'scene_name', f'Scene{i+1}')
            video_path = output_dir / f"{scene_name}.mp4"
        
        if video_path.exists():
            try:
                # Get video duration using moviepy
                if MOVIEPY_AVAILABLE:
                    clip = VideoFileClip(str(video_path))
                    duration = clip.duration
                    clip.close()
                else:
                    duration = 10.0  # Default duration if moviepy not available
            except:
                duration = 10.0  # Default duration if can't read
        else:
            duration = 0.0
        
        scene_video = SceneVideo(
            path=video_path,
            scene_name=getattr(result, 'scene_name', f'Scene{i+1}'),
            duration=duration,
            success=getattr(result, 'success', False) and video_path.exists(),
            order=i
        )
        
        scene_videos.append(scene_video)
    
    return scene_videos 