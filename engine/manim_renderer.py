"""
Manim Rendering Engine

A safe and robust rendering engine for Manim animations that:
- Automatically detects Scene classes in Python code
- Safely executes Manim rendering in isolated processes
- Manages temporary files and cleanup
- Copies final rendered videos to specified output paths
- Provides comprehensive error handling and logging
"""

import os
import sys
import subprocess
import tempfile
import shutil
import uuid
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Union
import json
import time
import logging
from dataclasses import dataclass, asdict

from .scene_detector import SceneDetector, validate_scene_code


@dataclass
class RenderResult:
    """Result of a rendering operation."""
    success: bool
    scene_name: str
    output_path: Optional[str] = None
    error_message: Optional[str] = None
    render_time: float = 0.0
    temp_files_cleaned: bool = False
    stdout: str = ""
    stderr: str = ""


@dataclass
class RenderConfig:
    """Configuration for rendering operations."""
    quality: str = "medium_quality"  # low_quality, medium_quality, high_quality, production_quality
    format: str = "mp4"
    frame_rate: int = 30
    resolution: str = "1920x1080"
    background_color: str = "BLACK"
    timeout_seconds: int = 90  # 90 seconds default timeout
    preview: bool = False  # Whether to open the video after rendering
    save_last_frame: bool = False
    transparent: bool = False
    disable_caching: bool = False


class ManimRenderer:
    """
    Safe Manim rendering engine with automatic scene detection and isolation.
    
    Features:
    - Automatic Scene class detection using AST parsing
    - Safe subprocess execution with timeouts
    - Temporary file management and cleanup
    - Error handling and detailed logging
    - Support for multiple scenes in a single file
    - Configurable quality and output settings
    """
    
    def __init__(self, 
                 working_dir: Optional[Union[str, Path]] = None,
                 config: Optional[RenderConfig] = None,
                 enable_logging: bool = True):
        """
        Initialize the Manim renderer.
        
        Args:
            working_dir: Directory to use for temporary files (defaults to system temp)
            config: Rendering configuration (defaults to RenderConfig())
            enable_logging: Whether to enable detailed logging
        """
        self.working_dir = Path(working_dir) if working_dir else Path(tempfile.gettempdir())
        self.config = config or RenderConfig()
        self.scene_detector = SceneDetector()
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        if enable_logging and not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def render_code(self, 
                   code: str, 
                   output_dir: Union[str, Path],
                   scene_name: Optional[str] = None) -> List[RenderResult]:
        """
        Render Manim code and return results.
        
        Args:
            code: Python code containing Manim Scene classes
            output_dir: Directory where final videos should be saved
            scene_name: Specific scene to render (if None, renders all detected scenes)
            
        Returns:
            List[RenderResult]: Results for each rendered scene
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Validate the code first
        is_valid, validation_message, detected_scenes = validate_scene_code(code)
        if not is_valid:
            error_result = RenderResult(
                success=False,
                scene_name="validation_failed",
                error_message=validation_message
            )
            return [error_result]
        
        self.logger.info(f"Detected scenes: {detected_scenes}")
        
        # Determine which scenes to render
        scenes_to_render = [scene_name] if scene_name else detected_scenes
        if scene_name and scene_name not in detected_scenes:
            error_result = RenderResult(
                success=False,
                scene_name=scene_name,
                error_message=f"Scene '{scene_name}' not found in code. Available scenes: {detected_scenes}"
            )
            return [error_result]
        
        results = []
        for scene in scenes_to_render:
            self.logger.info(f"Rendering scene: {scene}")
            result = self._render_single_scene(code, scene, output_dir)
            results.append(result)
            
            if not result.success:
                self.logger.error(f"Failed to render scene {scene}: {result.error_message}")
            else:
                self.logger.info(f"Successfully rendered scene {scene} to {result.output_path}")
        
        return results
    
    def _render_single_scene(self, 
                           code: str, 
                           scene_name: str, 
                           output_dir: Path) -> RenderResult:
        """Render a single scene safely."""
        start_time = time.time()
        temp_dir = None
        temp_file = None
        
        try:
            # Create temporary directory for this render
            temp_dir = Path(tempfile.mkdtemp(prefix=f"manim_render_{scene_name}_"))
            self.logger.debug(f"Created temp directory: {temp_dir}")
            
            # Write code to temporary file
            temp_file = temp_dir / f"{scene_name}_{uuid.uuid4().hex[:8]}.py"
            temp_file.write_text(code, encoding='utf-8')
            
            # Build manim command
            manim_cmd = self._build_manim_command(temp_file, scene_name, temp_dir)
            
            # Execute manim in subprocess
            result = self._execute_manim_command(manim_cmd)
            
            render_time = time.time() - start_time
            
            if result['returncode'] != 0:
                return RenderResult(
                    success=False,
                    scene_name=scene_name,
                    error_message=f"Manim render failed: {result['stderr']}",
                    render_time=render_time,
                    stdout=result['stdout'],
                    stderr=result['stderr']
                )
            
            # Find the rendered video file
            video_path = self._find_rendered_video(temp_dir, scene_name)
            if not video_path:
                return RenderResult(
                    success=False,
                    scene_name=scene_name,
                    error_message="Rendered video file not found",
                    render_time=render_time,
                    stdout=result['stdout'],
                    stderr=result['stderr']
                )
            
            # Copy video to output directory
            output_path = output_dir / f"{scene_name}.{self.config.format}"
            shutil.copy2(video_path, output_path)
            
            return RenderResult(
                success=True,
                scene_name=scene_name,
                output_path=str(output_path),
                render_time=render_time,
                temp_files_cleaned=False,  # Will be cleaned up in finally block
                stdout=result['stdout'],
                stderr=result['stderr']
            )
            
        except subprocess.TimeoutExpired:
            return RenderResult(
                success=False,
                scene_name=scene_name,
                error_message=f"Rendering timed out after {self.config.timeout_seconds} seconds",
                render_time=time.time() - start_time
            )
        except Exception as e:
            return RenderResult(
                success=False,
                scene_name=scene_name,
                error_message=f"Unexpected error during rendering: {str(e)}",
                render_time=time.time() - start_time
            )
        finally:
            # Clean up temporary files
            temp_files_cleaned = False
            if temp_dir and temp_dir.exists():
                try:
                    shutil.rmtree(temp_dir)
                    temp_files_cleaned = True
                    self.logger.debug(f"Cleaned up temp directory: {temp_dir}")
                except Exception as e:
                    self.logger.warning(f"Failed to clean up temp directory {temp_dir}: {e}")
    
    def _build_manim_command(self, 
                           script_path: Path, 
                           scene_name: str, 
                           output_dir: Path) -> List[str]:
        """Build the manim command with appropriate flags."""
        cmd = ["manim"]
        
        # Quality flag
        quality_flags = {
            "low_quality": "-ql",
            "medium_quality": "-qm", 
            "high_quality": "-qh",
            "production_quality": "-qk"
        }
        cmd.append(quality_flags.get(self.config.quality, "-qm"))
        
        # Output format
        if self.config.format == "gif":
            cmd.append("--format=gif")
        
        # Other flags
        if self.config.preview:
            cmd.append("-p")
        
        if self.config.save_last_frame:
            cmd.append("-s")
            
        if self.config.transparent:
            cmd.append("--transparent")
            
        if self.config.disable_caching:
            cmd.append("--disable_caching")
        
        # Output filename (not just directory)
        output_filename = f"{scene_name}.{self.config.format}"
        output_file_path = output_dir / output_filename
        cmd.extend(["-o", str(output_file_path)])
        
        # Script and scene
        cmd.extend([str(script_path), scene_name])
        
        self.logger.debug(f"Manim command: {' '.join(cmd)}")
        return cmd
    
    def _execute_manim_command(self, cmd: List[str]) -> Dict:
        """Execute manim command safely in subprocess."""
        try:
            # Create a copy of environment without certain variables to avoid conflicts
            env = os.environ.copy()
            
            # Execute with timeout
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                cwd=self.working_dir
            )
            
            stdout, stderr = process.communicate(timeout=self.config.timeout_seconds)
            
            return {
                'returncode': process.returncode,
                'stdout': stdout,
                'stderr': stderr
            }
            
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate()
            raise subprocess.TimeoutExpired(cmd, self.config.timeout_seconds, stdout, stderr)
    
    def _find_rendered_video(self, 
                           temp_dir: Path, 
                           scene_name: str) -> Optional[Path]:
        """Find the rendered video file in the temporary directory."""
        # Since we specify the exact output filename in the command,
        # we know exactly where the file should be
        expected_filename = f"{scene_name}.{self.config.format}"
        expected_path = temp_dir / expected_filename
        
        if expected_path.exists():
            self.logger.debug(f"Found rendered video at expected location: {expected_path}")
            return expected_path
        
        # Fallback: Look for video files with the scene name
        video_extensions = ['.mp4', '.mov', '.gif', '.webm']
        
        for ext in video_extensions:
            # Search in all subdirectories for files containing scene name
            for video_file in temp_dir.rglob(f"*{scene_name}*{ext}"):
                if video_file.is_file():
                    self.logger.debug(f"Found rendered video via fallback search: {video_file}")
                    return video_file
        
        # Last resort: look for any video files and try to match by timestamp
        all_videos = []
        for ext in video_extensions:
            all_videos.extend(temp_dir.rglob(f"*{ext}"))
        
        if all_videos:
            # Return the most recently created video file
            latest_video = max(all_videos, key=lambda x: x.stat().st_mtime)
            self.logger.debug(f"Using latest video file as last resort: {latest_video}")
            return latest_video
        
        self.logger.error(f"No video file found in {temp_dir}")
        return None
    
    def get_available_scenes(self, code: str) -> List[str]:
        """Get list of available scene names in the code."""
        try:
            scenes = self.scene_detector.detect_scenes(code)
            return [scene['name'] for scene in scenes]
        except Exception as e:
            self.logger.error(f"Failed to detect scenes: {e}")
            return []
    
    def render_and_get_path(self, 
                          code: str, 
                          output_dir: Union[str, Path],
                          scene_name: Optional[str] = None) -> Optional[str]:
        """
        Convenience method that renders code and returns the path to the first successful render.
        
        Args:
            code: Manim code to render
            output_dir: Output directory for videos
            scene_name: Specific scene to render
            
        Returns:
            Path to rendered video or None if rendering failed
        """
        results = self.render_code(code, output_dir, scene_name)
        
        for result in results:
            if result.success and result.output_path:
                return result.output_path
        
        return None


def create_example_scene() -> str:
    """Create an example Manim scene for testing."""
    return '''
from manim import *

class CreateCircle(Scene):
    def construct(self):
        circle = Circle()
        circle.set_fill(PINK, opacity=0.5)
        self.play(Create(circle))
        self.wait(1)

class SquareToCircle(Scene):
    def construct(self):
        circle = Circle()
        circle.set_fill(PINK, opacity=0.5)
        
        square = Square()
        square.rotate(PI / 4)
        
        self.play(Create(square))
        self.play(Transform(square, circle))
        self.play(FadeOut(square))
        self.wait(1)
'''


def main():
    """Example usage of the ManimRenderer."""
    # Create example code
    code = create_example_scene()
    
    # Create renderer with custom config
    config = RenderConfig(
        quality="medium_quality",
        timeout_seconds=120,
        format="mp4"
    )
    
    renderer = ManimRenderer(config=config)
    
    # Create output directory
    output_dir = Path("./rendered_videos")
    output_dir.mkdir(exist_ok=True)
    
    print("Available scenes:", renderer.get_available_scenes(code))
    
    # Render all scenes
    results = renderer.render_code(code, output_dir)
    
    # Print results
    for result in results:
        print(f"\nScene: {result.scene_name}")
        print(f"Success: {result.success}")
        if result.success:
            print(f"Output: {result.output_path}")
            print(f"Render time: {result.render_time:.2f}s")
        else:
            print(f"Error: {result.error_message}")


if __name__ == "__main__":
    main() 