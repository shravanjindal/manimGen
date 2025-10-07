"""
LangGraph workflow for orchestrating the Manim Animation Generator agents.
"""

import time
import os
from typing import Dict, Any, List
from pathlib import Path
from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver
from .models import OverallState, AgentConfig, CodingState, CompositionResult
from .agents import ResearchAgent, PlanningAgent, CodingAgent

# Import the rendering engine
try:
    # Try relative import first
    from ..engine.manim_renderer import ManimRenderer, RenderConfig, RenderResult as EngineRenderResult
except ImportError:
    # Fallback to adding parent directory to path
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    from engine.manim_renderer import ManimRenderer, RenderConfig, RenderResult as EngineRenderResult

# Import video composition
try:
    from .video_composer import (
        VideoComposer, CompositionConfig, TransitionConfig, TransitionType,
        create_scene_videos_from_render_results, MOVIEPY_AVAILABLE
    )
    VIDEO_COMPOSITION_AVAILABLE = MOVIEPY_AVAILABLE
    if VIDEO_COMPOSITION_AVAILABLE:
        print("✅ Video composition available (MoviePy loaded)")
    else:
        print("⚠️  Video composition disabled: MoviePy not available")
except ImportError as e:
    print(f"⚠️  Video composition not available: {e}")
    print("💡 Install moviepy for video composition: pip install moviepy")
    VIDEO_COMPOSITION_AVAILABLE = False


class ManimAnimationWorkflow:
    """Main workflow that orchestrates all agents."""
    
    def __init__(self, config: AgentConfig, output_dir: str = "demo_outputs"):
        self.config = config
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize renderer
        render_config = RenderConfig(
            quality="medium_quality",
            timeout_seconds=300,
            format="mp4"
        )
        self.renderer = ManimRenderer(config=render_config)
        
        self.agents = {
            "research": ResearchAgent(config),
            "planning": PlanningAgent(config),
            "coding": CodingAgent(config)
        }
        self.workflow = self._build_workflow()
        self.app = None
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(OverallState)
        
        # Add nodes
        workflow.add_node("research", self._research_node)
        workflow.add_node("planning", self._planning_node)
        workflow.add_node("coding", self._coding_node)
        workflow.add_node("render", self._render_node)
        workflow.add_node("compose", self._compose_node)
        workflow.add_node("finalize", self._finalize_node)
        
        # Set entry point and edges
        workflow.set_entry_point("research")
        workflow.add_edge("research", "planning")
        workflow.add_edge("planning", "coding")
        workflow.add_edge("coding", "render")
        workflow.add_edge("render", "compose")
        workflow.add_edge("compose", "finalize")
        workflow.add_edge("finalize", END)
        
        return workflow
    
    def _research_node(self, state: OverallState) -> Dict[str, Any]:
        """Research node - gathers information."""
        print("🔍 RESEARCH PHASE")
        try:
            result = self.agents["research"].research(state.user_query)
            return {"research_completed": True, "research_state": result}
        except Exception as e:
            return {"errors": state.errors + [f"Research failed: {str(e)}"]}
    
    def _planning_node(self, state: OverallState) -> Dict[str, Any]:
        """Planning node - creates video structure."""
        print("📋 PLANNING PHASE")
        if not state.research_completed:
            return {"errors": state.errors + ["Planning skipped: Research not completed"]}
        
        try:
            result = self.agents["planning"].plan_video(state.research_state)
            return {"planning_completed": True, "planning_state": result}
        except Exception as e:
            return {"errors": state.errors + [f"Planning failed: {str(e)}"]}
    
    def _coding_node(self, state: OverallState) -> Dict[str, Any]:
        """Coding node - generates Manim code."""
        print("💻 CODING PHASE")
        if not state.planning_completed:
            return {"errors": state.errors + ["Coding skipped: Planning not completed"]}
        
        try:
            coding_results = []
            for scene in state.planning_state.scenes:
                result = self.agents["coding"].generate_scene_code(
                    scene_info=scene,
                    video_structure=state.planning_state.video_structure
                )
                coding_results.append(result)
            
            return {"coding_results": coding_results}
        except Exception as e:
            return {"errors": state.errors + [f"Coding failed: {str(e)}"]}
    
    def _render_node(self, state: OverallState) -> Dict[str, Any]:
        """Render node - renders the animation with retry logic."""
        print("🎥 RENDERING PHASE")
        if not state.coding_results:
            return {"errors": state.errors + ["Rendering skipped: Coding results not available"]}
        
        try:
            render_results = []
            updated_coding_results = []
            
            for i, coding_result in enumerate(state.coding_results, 1):
                print(f"🎬 Rendering Scene {i}: {coding_result.scene_info.scene_name}")
                
                # Create scene-specific output directory
                scene_output_dir = self.output_dir / "individual_scenes"
                scene_output_dir.mkdir(exist_ok=True)
                
                # Try rendering with retry logic
                final_coding_result, final_render_result = self._render_with_retry(
                    coding_result, scene_output_dir, max_retries=3
                )
                
                render_results.append(final_render_result)
                updated_coding_results.append(final_coding_result)
                
                # Print results
                if final_render_result.success:
                    print(f"✅ Rendered {final_render_result.scene_name} -> {final_render_result.output_path}")
                else:
                    print(f"❌ Failed to render {final_render_result.scene_name} after all retries: {final_render_result.error_message}")
            
            # Count successful renders
            successful_renders = [r for r in render_results if r.success]
            print(f"🎥 Rendering complete: {len(successful_renders)}/{len(render_results)} scenes rendered")
            
            return {
                "rendering_completed": True,
                "render_results": render_results,
                "video_output_dir": str(scene_output_dir),
                "coding_results": updated_coding_results  # Return updated coding results
            }
            
        except Exception as e:
            return {"errors": state.errors + [f"Rendering failed: {str(e)}"]}
    
    def _render_with_retry(self, coding_result: CodingState, output_dir: Path, max_retries: int = 3) -> tuple:
        """
        Render a scene with intelligent retry logic. Returns (final_coding_result, final_render_result).
        """
        current_coding_result = coding_result
        last_render_result = None
        error_history = []
        
        for attempt in range(max_retries):
            # Attempt to render
            render_results = self.renderer.render_code(
                code=current_coding_result.manim_code,
                output_dir=output_dir,
                scene_name=current_coding_result.scene_info.scene_name
            )
            
            # Get the first (and usually only) result
            if render_results:
                render_result = render_results[0]
            else:
                render_result = type('RenderResult', (), {
                    'success': False,
                    'scene_name': current_coding_result.scene_info.scene_name,
                    'error_message': 'No render results returned',
                    'output_path': None
                })()
            
            # Check for scene name mismatch and try to fix it
            if not render_result.success and "not found" in (render_result.error_message or ""):
                # Try to detect the actual scene name from the error
                error_msg = render_result.error_message or ""
                if "Available scenes:" in error_msg:
                    # Extract available scenes and use the first one
                    try:
                        available_part = error_msg.split("Available scenes:")[1]
                        available_scenes = available_part.strip().replace("[", "").replace("]", "").replace("'", "").split(",")
                        if available_scenes and available_scenes[0].strip():
                            actual_scene_name = available_scenes[0].strip()
                            print(f"  🔧 Scene name mismatch detected. Trying with: {actual_scene_name}")
                            
                            # Retry with the correct scene name
                            render_results = self.renderer.render_code(
                                code=current_coding_result.manim_code,
                                output_dir=output_dir,
                                scene_name=actual_scene_name
                            )
                            
                            if render_results:
                                render_result = render_results[0]
                                if render_result.success:
                                    return current_coding_result, render_result
                    except Exception as e:
                        print(f"  ⚠️  Could not auto-fix scene name: {e}")
            
            if render_result.success:
                return current_coding_result, render_result
            
            # Track error for analysis
            error_history.append(render_result.error_message or "Unknown error")
            last_render_result = render_result
            
            # Don't retry on final attempt
            if attempt == max_retries - 1:
                break
            
            print(f"  ❌ Attempt {attempt + 1} failed: {render_result.error_message}")
            print(f"  🔄 Retrying with intelligent fixes... (attempt {attempt + 2}/{max_retries})")
            
            # Apply intelligent fixes
            is_final_attempt = (attempt == max_retries - 2)
            current_coding_result = self._fix_code_with_enhanced_agent(
                current_coding_result, render_result, attempt + 1, is_final_attempt, error_history
            )
            
            print(f"  🛠️  Applying intelligent fixes for attempt {attempt + 1}...")
            print(f"  🔧 Generated fixed code ({len(current_coding_result.manim_code.splitlines())} lines)")
        
        print(f"  ❌ All {max_retries} attempts failed")
        return current_coding_result, last_render_result
    
    def _fix_code_with_enhanced_agent(self, coding_result: CodingState, render_result: EngineRenderResult, 
                           attempt_number: int, is_final_attempt: bool, error_history: List[str]) -> CodingState:
        """
        Ask the enhanced coding agent to fix problematic code with better context.
        """
        # Prepare enhanced context for the coding agent
        error_context = {
            "original_scene": coding_result.scene_info,
            "failing_code": coding_result.manim_code,
            "error_message": render_result.error_message if render_result else "Unknown rendering error",
            "stderr_output": getattr(render_result, 'stderr', ''),
            "stdout_output": getattr(render_result, 'stdout', ''),
            "attempt_number": attempt_number,
            "is_final_attempt": is_final_attempt,
            "error_history": error_history,
            "previous_fixes": [note for note in coding_result.notes if "Fixed error" in note]
        }
        
        print(f"  🛠️  Applying intelligent fixes for attempt {attempt_number}...")
        
        # Call the enhanced coding agent's fix method
        fixed_result = self.agents["coding"].fix_scene_code(
            original_coding_result=coding_result,
            error_context=error_context,
            simplify_if_final=is_final_attempt
        )
        
        return fixed_result
    
    def _create_fallback_scene(self, original_coding_result: CodingState) -> CodingState:
        """
        Create a ultra-simple fallback scene when all else fails.
        """
        scene_info = original_coding_result.scene_info
        
        fallback_code = f'''from manim import *

class {scene_info.scene_name}(Scene):
    def construct(self):
        # Ultra-simple fallback scene
        self.camera.background_color = "#1e1e1e"
        
        # Simple title
        title = Text("{scene_info.title}", font_size=36, color=WHITE)
        title.to_edge(UP)
        
        # Main content as simple text
        content = Text("Educational Content", font_size=24, color=BLUE)
        content.move_to(ORIGIN)
        
        # Simple animations
        self.play(Write(title))
        self.wait(1)
        self.play(FadeIn(content))
        self.wait(2)
        self.play(FadeOut(title), FadeOut(content))
'''
        
        # Create new coding result with fallback
        fallback_result = CodingState(
            scene_info=scene_info,
            manim_code=fallback_code,
            element_positions=[],
            imports_used=["from manim import *"],
            color_scheme={"primary": "WHITE", "secondary": "BLUE"},
            estimated_render_time=10,
            complexity_score=1,
            notes=["Fallback scene - ultra-simplified for reliability"]
        )
        
        print(f"  🚑 Created fallback scene for {scene_info.scene_name}")
        return fallback_result
    
    def _finalize_node(self, state: OverallState) -> Dict[str, Any]:
        """Finalize node - completion."""
        print("🏁 FINALIZATION")
        return {
            "workflow_completed": True
        }
    
    def compile(self):
        """Compile the workflow."""
        checkpointer = MemorySaver()
        self.app = self.workflow.compile(checkpointer=checkpointer)
        return self.app
    
    def run(self, user_query: str) -> OverallState:
        """Run the complete workflow."""
        if not self.app:
            self.compile()
        
        print(f"🚀 Starting workflow for: {user_query}")
        start_time = time.time()
        
        initial_state = OverallState(user_query=user_query)
        config = {"configurable": {"thread_id": "default"}}
        
        try:
            # LangGraph returns a dictionary, not the state object
            final_state_dict = self.app.invoke(initial_state, config=config)
            print("✅ Workflow completed successfully")
            
            # Convert the dictionary back to OverallState
            # Create a new state with initial values
            final_state = OverallState(user_query=user_query)
            
            # Update with values from the final state dictionary
            for key, value in final_state_dict.items():
                if hasattr(final_state, key):
                    setattr(final_state, key, value)
            
            # Calculate processing time
            final_state.processing_time = time.time() - start_time
                
            return final_state
            
        except Exception as e:
            print(f"❌ Workflow failed: {e}")
            return OverallState(
                user_query=user_query,
                errors=[f"Workflow failed: {str(e)}"],
                processing_time=time.time() - start_time
            )
    
    def _compose_node(self, state: OverallState) -> Dict[str, Any]:
        """Compose node - combines individual scene videos into final video."""
        print("🎞️ COMPOSITION PHASE")
        
        if not state.rendering_completed:
            return {"errors": state.errors + ["Composition skipped: Rendering not completed"]}
        
        if not VIDEO_COMPOSITION_AVAILABLE:
            print("⚠️  Video composition not available - MoviePy not installed")
            print("💡 Individual scene videos are available in:", state.video_output_dir)
            return {
                "composition_completed": False,
                "composition_result": CompositionResult(
                    success=False,
                    error="MoviePy not available for video composition"
                ),
                "final_video_path": None
            }
        
        try:
            # Create scene videos from render results
            output_dir = Path(state.video_output_dir) if state.video_output_dir else Path("demo_outputs/individual_scenes")
            scene_videos = create_scene_videos_from_render_results(state.render_results, output_dir)
            
            # Count successful scenes
            successful_scenes = [v for v in scene_videos if v.success]
            print(f"📹 Found {len(successful_scenes)} successful scene videos for composition")
            
            if len(successful_scenes) < 1:
                return {
                    "composition_completed": False,
                    "composition_result": CompositionResult(
                        success=False,
                        error="No successful scene videos found for composition"
                    ),
                    "final_video_path": None
                }
            
            # Configure composition
            composition_config = CompositionConfig(
                output_path=output_dir.parent,  # Parent of individual_scenes
                output_filename="final_animation.mp4",
                fps=30,
                resolution=(1920, 1080),
                transitions=TransitionConfig(
                    type=TransitionType.FADE,
                    duration=0.5
                ),
                add_intro_outro_padding=True,
                intro_padding=1.0,
                outro_padding=1.0
            )
            
            # Create composer and compose video
            composer = VideoComposer(composition_config)
            
            # Add planning info for better composition
            planning_info = None
            if state.planning_state:
                planning_info = {
                    "theme_color": state.planning_state.video_structure.theme_color,
                    "visual_style": state.planning_state.video_structure.visual_style,
                    "total_estimated_duration": state.planning_state.video_structure.estimated_duration
                }
            
            print(f"🎬 Composing {len(successful_scenes)} scenes with fade transitions...")
            composition_result_dict = composer.compose_video(successful_scenes, planning_info)
            
            # Convert dict to CompositionResult model
            composition_result = CompositionResult(**composition_result_dict)
            
            # Create preview if composition was successful and there are multiple scenes
            preview_result = None
            if composition_result.success and len(successful_scenes) > 1:
                try:
                    print("🎥 Creating preview composition...")
                    preview_result = composer.create_preview_composition(successful_scenes, max_duration=30.0)
                    if preview_result.get("success"):
                        composition_result.preview_path = preview_result.get("output_path")
                        print(f"✅ Preview created: {composition_result.preview_path}")
                except Exception as e:
                    print(f"⚠️  Preview creation failed: {e}")
            
            # Update final video path
            final_video_path = composition_result.output_path if composition_result.success else None
            
            if composition_result.success:
                print(f"✅ Video composition completed successfully")
                print(f"🎬 Final video: {final_video_path}")
                print(f"⏱️  Duration: {composition_result.duration:.1f}s")
                print(f"🎞️  Scenes: {composition_result.scenes_composed}")
                print(f"🔄 Transitions: {composition_result.transitions_applied}")
            else:
                print(f"❌ Video composition failed: {composition_result.error}")
            
            return {
                "composition_completed": composition_result.success,
                "composition_result": composition_result,
                "final_video_path": final_video_path
            }
            
        except Exception as e:
            error_msg = f"Composition failed: {str(e)}"
            print(f"❌ {error_msg}")
            return {
                "composition_completed": False,
                "composition_result": CompositionResult(
                    success=False,
                    error=error_msg
                ),
                "final_video_path": None,
                "errors": state.errors + [error_msg]
            } 