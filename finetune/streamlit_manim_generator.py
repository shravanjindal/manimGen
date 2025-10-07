#!/usr/bin/env python3
"""
Streamlit Manim Animation Generator
==================================

A web interface for generating Manim animations using fine-tuned models.
Features:
- Uses fine-tuned SFT and reasoning models
- Integrates with the existing rendering engine
- Iterative refinement (up to 3 attempts)
- Real-time code generation and rendering
- Video preview and download
"""

import streamlit as st
import os
import sys
import tempfile
import shutil
from pathlib import Path
import time
import traceback
import logging
from typing import Optional, Tuple, List

# Add the parent directory to sys.path to import engine modules
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

try:
    from inference.simple_inference import ManimCodeGenerator
    from engine.manim_renderer import ManimRenderer, RenderConfig, RenderResult
except ImportError as e:
    st.error(f"❌ Import Error: {e}")
    st.error("Make sure you're running this from the correct directory and have all dependencies installed.")
    st.stop()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="🎬 Manim Animation Generator",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .success-box {
        padding: 1rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        color: #155724;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 5px;
        color: #721c24;
        margin: 1rem 0;
    }
    .iteration-box {
        padding: 0.5rem;
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 5px;
        color: #856404;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

class StreamlitManimApp:
    def __init__(self):
        """Initialize the Streamlit Manim application."""
        self.generator = None
        self.renderer = None
        self.models_loaded = False
        
    def load_models(self, adapter_path: str, base_model_id: str = "Qwen/Qwen2.5-Coder-7B-Instruct"):
        """Load the fine-tuned model and renderer."""
        try:
            if not self.models_loaded:
                with st.spinner("🔄 Loading fine-tuned model..."):
                    self.generator = ManimCodeGenerator(
                        base_model_id=base_model_id,
                        adapter_path=adapter_path,
                        use_fp16=True
                    )
                    
                    # Configure renderer
                    config = RenderConfig(
                        quality="medium_quality",
                        timeout_seconds=60,
                        frame_rate=30
                    )
                    self.renderer = ManimRenderer(config=config)
                    
                    self.models_loaded = True
                    st.success("✅ Models loaded successfully!")
            
            return True
            
        except Exception as e:
            st.error(f"❌ Failed to load models: {str(e)}")
            logger.error(f"Model loading error: {traceback.format_exc()}")
            return False
    
    def generate_code(self, instruction: str, reasoning_mode: bool = False, 
                     temperature: float = 0.1, top_p: float = 0.9, 
                     max_tokens: int = 2048) -> Tuple[str, str]:
        """Generate Manim code from instruction."""
        try:
            response = self.generator.generate_code(
                instruction=instruction,
                max_new_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                reasoning_mode=reasoning_mode
            )
            
            code = self.generator.extract_python_code(response)
            
            # Extract reasoning if available
            reasoning = ""
            if reasoning_mode and "### Response:" in response:
                reasoning_part = response.split("### Response:")[0]
                reasoning = reasoning_part.replace("### Reasoning:", "").strip()
            
            return code, reasoning
            
        except Exception as e:
            logger.error(f"Code generation error: {traceback.format_exc()}")
            raise e
    
    def render_code(self, code: str, scene_name: str = None) -> Tuple[bool, str, List[RenderResult]]:
        """Render the generated code."""
        try:
            # Create temporary output directory
            temp_output_dir = Path(tempfile.mkdtemp(prefix="streamlit_manim_"))
            
            # Render the code
            results = self.renderer.render_code(
                code=code,
                output_dir=temp_output_dir,
                scene_name=scene_name
            )
            
            # Check if any render was successful
            successful_results = [r for r in results if r.success]
            
            if successful_results:
                # Return the first successful video
                video_path = successful_results[0].output_path
                return True, str(video_path), results
            else:
                error_messages = [r.error_message for r in results if r.error_message]
                combined_error = "\n".join(error_messages)
                return False, combined_error, results
                
        except Exception as e:
            logger.error(f"Rendering error: {traceback.format_exc()}")
            return False, str(e), []
    
    def iterative_generate_and_render(self, instruction: str, reasoning_mode: bool = False,
                                    max_iterations: int = 3) -> dict:
        """Generate code and render with iterative refinement."""
        results = {
            'success': False,
            'final_code': '',
            'video_path': None,
            'iterations': [],
            'reasoning': ''
        }
        
        for iteration in range(max_iterations):
            st.markdown(f'<div class="iteration-box">🔄 <strong>Iteration {iteration + 1}/{max_iterations}</strong></div>', 
                       unsafe_allow_html=True)
            
            try:
                # Generate code
                iteration_instruction = instruction
                if iteration > 0:
                    # Add error context for subsequent iterations
                    last_error = results['iterations'][-1]['error'] if results['iterations'] else ""
                    iteration_instruction = f"""
{instruction}

Previous attempt failed with error: {last_error}
Please fix the code to avoid this error.
"""
                
                with st.spinner(f"🤖 Generating code (attempt {iteration + 1})..."):
                    code, reasoning = self.generate_code(
                        iteration_instruction, 
                        reasoning_mode=reasoning_mode
                    )
                
                if iteration == 0:
                    results['reasoning'] = reasoning
                
                st.code(code, language='python', line_numbers=True)
                
                # Try to render
                with st.spinner(f"🎬 Rendering animation (attempt {iteration + 1})..."):
                    render_success, result_message, render_results = self.render_code(code)
                
                iteration_result = {
                    'iteration': iteration + 1,
                    'code': code,
                    'render_success': render_success,
                    'message': result_message,
                    'render_results': render_results
                }
                
                if render_success:
                    results['success'] = True
                    results['final_code'] = code
                    results['video_path'] = result_message
                    results['iterations'].append(iteration_result)
                    
                    st.markdown('<div class="success-box">✅ <strong>Success!</strong> Animation rendered successfully!</div>', 
                               unsafe_allow_html=True)
                    break
                else:
                    iteration_result['error'] = result_message
                    results['iterations'].append(iteration_result)
                    
                    st.markdown(f'<div class="error-box">❌ <strong>Attempt {iteration + 1} failed:</strong><br>{result_message}</div>', 
                               unsafe_allow_html=True)
                    
                    if iteration < max_iterations - 1:
                        st.info(f"🔄 Trying again with error feedback... ({max_iterations - iteration - 1} attempts remaining)")
            
            except Exception as e:
                error_msg = f"Generation error in iteration {iteration + 1}: {str(e)}"
                results['iterations'].append({
                    'iteration': iteration + 1,
                    'error': error_msg,
                    'render_success': False
                })
                
                st.markdown(f'<div class="error-box">❌ <strong>Error in attempt {iteration + 1}:</strong><br>{error_msg}</div>', 
                           unsafe_allow_html=True)
                
                if iteration < max_iterations - 1:
                    st.info(f"🔄 Trying again... ({max_iterations - iteration - 1} attempts remaining)")
        
        if not results['success']:
            st.markdown('<div class="error-box">❌ <strong>All attempts failed.</strong> Please try a different instruction or check the model setup.</div>', 
                       unsafe_allow_html=True)
        
        return results

def main():
    """Main Streamlit application."""
    app = StreamlitManimApp()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🎬 Manim Animation Generator</h1>
        <p>Generate animations using fine-tuned AI models with iterative refinement</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Model selection
        st.subheader("🤖 Model Selection")
        model_type = st.selectbox(
            "Choose model type:",
            ["Basic SFT", "Reasoning SFT"],
            help="Basic SFT: Direct code generation\nReasoning SFT: Step-by-step reasoning then code"
        )
        
        # Model paths
        if model_type == "Basic SFT":
            adapter_path = "models/manim_sft_p100_adapter"
            reasoning_mode = False
        else:
            adapter_path = "models/manim_reasoning_sft_p100_adapter_v2"
            reasoning_mode = True
        
        # Check if model exists
        full_adapter_path = Path(__file__).parent / adapter_path
        if not full_adapter_path.exists():
            st.error(f"❌ Model not found: {adapter_path}")
            st.info("Please ensure the model adapters are downloaded and in the correct location.")
            return
        
        # Generation settings
        st.subheader("🎛️ Generation Settings")
        temperature = st.slider("Temperature", 0.01, 1.0, 0.1, 0.01, 
                               help="Lower = more deterministic")
        top_p = st.slider("Top-p", 0.1, 1.0, 0.9, 0.05, 
                         help="Controls diversity")
        max_tokens = st.slider("Max tokens", 256, 4096, 2048, 256)
        max_iterations = st.slider("Max iterations", 1, 5, 3, 1,
                                 help="Number of attempts if rendering fails")
        
        # Load models
        if st.button("🔄 Load Models", type="primary"):
            app.load_models(str(full_adapter_path))
    
    # Main interface
    if not app.models_loaded:
        st.info("👈 Please load the models from the sidebar to get started.")
        return
    
    # Instruction input
    st.subheader("📝 Animation Instruction")
    instruction = st.text_area(
        "Describe the animation you want to create:",
        placeholder="Example: Create a red circle that moves from left to right while rotating, with a blue square that appears in the center and fades out.",
        height=100,
        help="Be specific about objects, animations, colors, and effects you want."
    )
    
    # Example instructions
    with st.expander("💡 Example Instructions"):
        examples = [
            "Create a red circle that moves from left to right across the screen",
            "Show text 'Hello Manim' that writes itself, then transforms into 'Goodbye!'",
            "A blue square rotates 360 degrees while scaling up and down",
            "Two circles collide in the center and create a flash effect",
            "A sine wave that draws itself from left to right with a moving dot tracing it",
            "Mathematical equation that appears term by term: x^2 + 2x + 1 = (x+1)^2",
            "A pendulum swinging back and forth with its trajectory traced"
        ]
        
        for i, example in enumerate(examples):
            if st.button(f"📋 Use Example {i+1}", key=f"example_{i}"):
                st.session_state.instruction_input = example
                st.experimental_rerun()
    
    # Generation button
    if st.button("🚀 Generate Animation", type="primary", disabled=not instruction.strip()):
        if not instruction.strip():
            st.warning("Please enter an instruction for the animation.")
            return
        
        # Clear previous results
        if 'results' in st.session_state:
            del st.session_state.results
        
        # Generate and render with iterations
        with st.container():
            st.subheader("🎬 Generation Process")
            
            results = app.iterative_generate_and_render(
                instruction=instruction,
                reasoning_mode=reasoning_mode,
                max_iterations=max_iterations
            )
            
            st.session_state.results = results
    
    # Display results
    if 'results' in st.session_state:
        results = st.session_state.results
        
        if results['success']:
            st.subheader("🎉 Final Result")
            
            # Show reasoning if available
            if results['reasoning']:
                with st.expander("🧠 Model's Reasoning Process"):
                    st.text(results['reasoning'])
            
            # Show final code
            st.subheader("📝 Final Generated Code")
            st.code(results['final_code'], language='python', line_numbers=True)
            
            # Show video
            if results['video_path'] and Path(results['video_path']).exists():
                st.subheader("🎬 Rendered Animation")
                
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.video(results['video_path'])
                
                with col2:
                    # Download button
                    with open(results['video_path'], 'rb') as video_file:
                        st.download_button(
                            label="📥 Download Video",
                            data=video_file.read(),
                            file_name=f"manim_animation_{int(time.time())}.mp4",
                            mime="video/mp4"
                        )
                    
                    # Download code
                    st.download_button(
                        label="📄 Download Code",
                        data=results['final_code'],
                        file_name=f"manim_code_{int(time.time())}.py",
                        mime="text/plain"
                    )
        
        # Show iteration history
        if results['iterations']:
            with st.expander(f"📊 Iteration History ({len(results['iterations'])} attempts)"):
                for iteration in results['iterations']:
                    st.markdown(f"**Iteration {iteration['iteration']}**")
                    
                    if iteration['render_success']:
                        st.success("✅ Success!")
                    else:
                        st.error(f"❌ Failed: {iteration.get('error', 'Unknown error')}")
                    
                    with st.expander(f"Code from iteration {iteration['iteration']}"):
                        st.code(iteration.get('code', 'No code generated'), language='python')
                    
                    st.markdown("---")

if __name__ == "__main__":
    main() 