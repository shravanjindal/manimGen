#!/usr/bin/env python3
"""
Interactive Manim Code Generator - Gradio Demo
==============================================

This script provides a web-based interface for generating Manim code
using Gradio. Users can input instructions and get animated code back.
"""

import gradio as gr
import argparse
import os
from simple_inference import ManimCodeGenerator
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GradioManimGenerator:
    def __init__(self, base_model_id, adapter_path, use_fp16=True):
        """Initialize the Gradio interface with the model."""
        self.generator = ManimCodeGenerator(base_model_id, adapter_path, use_fp16)
        self.reasoning_mode = "reasoning" in adapter_path.lower()
        
    def generate_manim_code(self, instruction, temperature, top_p, max_tokens, show_reasoning):
        """Generate Manim code and return formatted output."""
        try:
            if not instruction.strip():
                return "Please enter an instruction for the animation.", "", ""
            
            # Generate response
            response = self.generator.generate_code(
                instruction,
                max_new_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                reasoning_mode=show_reasoning and self.reasoning_mode
            )
            
            # Extract code
            code = self.generator.extract_python_code(response)
            
            # Extract reasoning if available
            reasoning = ""
            if show_reasoning and self.reasoning_mode and "### Response:" in response:
                reasoning_part = response.split("### Response:")[0]
                reasoning = reasoning_part.replace("### Reasoning:", "").strip()
            
            return code, reasoning, response
            
        except Exception as e:
            logger.error(f"Error generating code: {e}")
            return f"Error: {str(e)}", "", str(e)
    
    def create_interface(self):
        """Create and return the Gradio interface."""
        
        # Custom CSS for better styling
        css = """
        .gradio-container {
            font-family: 'Arial', sans-serif;
        }
        .main-header {
            text-align: center;
            color: #2D3748;
            margin-bottom: 2rem;
        }
        .code-output {
            font-family: 'Courier New', monospace;
            background-color: #f7f7f7;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 1rem;
        }
        """
        
        with gr.Blocks(css=css, title="Manim Code Generator") as demo:
            gr.Markdown("""
            # 🎬 Manim Animation Code Generator
            
            Generate Python code for Manim animations using AI! Simply describe what you want to animate,
            and the model will generate the corresponding Manim code.
            
            **Tips:**
            - Be specific about what objects, animations, and effects you want
            - Mention colors, positions, and timing if important
            - For complex animations, break them into simpler parts
            """, elem_classes=["main-header"])
            
            with gr.Row():
                with gr.Column(scale=1):
                    instruction_input = gr.Textbox(
                        label="Animation Instruction",
                        placeholder="Describe the animation you want to create...\n\nExample: Create a red circle that moves from left to right while rotating, with a blue square that appears in the center and fades out.",
                        lines=4,
                        max_lines=8
                    )
                    
                    with gr.Accordion("⚙️ Generation Settings", open=False):
                        temperature = gr.Slider(
                            minimum=0.01,
                            maximum=1.0,
                            value=0.1,
                            step=0.01,
                            label="Temperature (creativity)",
                            info="Lower values = more deterministic output"
                        )
                        top_p = gr.Slider(
                            minimum=0.1,
                            maximum=1.0,
                            value=0.9,
                            step=0.05,
                            label="Top-p (nucleus sampling)",
                            info="Controls diversity of output"
                        )
                        max_tokens = gr.Slider(
                            minimum=256,
                            maximum=4096,
                            value=2048,
                            step=256,
                            label="Max tokens",
                            info="Maximum length of generated code"
                        )
                        show_reasoning = gr.Checkbox(
                            label="Show reasoning (if available)",
                            value=self.reasoning_mode,
                            visible=self.reasoning_mode,
                            info="Display the model's reasoning process"
                        )
                    
                    generate_btn = gr.Button(
                        "🚀 Generate Manim Code", 
                        variant="primary",
                        size="lg"
                    )
                
                with gr.Column(scale=2):
                    with gr.Tabs():
                        with gr.Tab("🐍 Generated Code"):
                            code_output = gr.Code(
                                label="Manim Python Code",
                                language="python",
                                lines=20,
                                elem_classes=["code-output"]
                            )
                        
                        with gr.Tab("🧠 Reasoning", visible=self.reasoning_mode):
                            reasoning_output = gr.Textbox(
                                label="Model's Reasoning Process",
                                lines=10,
                                max_lines=15,
                                interactive=False
                            )
                        
                        with gr.Tab("📄 Full Response"):
                            full_response = gr.Textbox(
                                label="Complete Model Output",
                                lines=15,
                                max_lines=20,
                                interactive=False
                            )
            
            # Example instructions
            examples = [
                ["Create a red circle that moves from left to right across the screen"],
                ["Show text 'Hello Manim' that writes itself, then transforms into 'Goodbye!'"],
                ["A blue square rotates 360 degrees while scaling up and down"],
                ["Two circles collide in the center and create a flash effect"],
                ["A sine wave that draws itself from left to right with a moving dot tracing it"],
                ["Mathematical equation that appears term by term: x^2 + 2x + 1 = (x+1)^2"],
                ["A pendulum swinging back and forth with its trajectory traced"]
            ]
            
            gr.Examples(
                examples=examples,
                inputs=[instruction_input],
                label="💡 Example Instructions"
            )
            
            # Set up event handlers
            generate_btn.click(
                fn=self.generate_manim_code,
                inputs=[instruction_input, temperature, top_p, max_tokens, show_reasoning],
                outputs=[code_output, reasoning_output, full_response]
            )
            
            # Also trigger on Enter in the instruction input
            instruction_input.submit(
                fn=self.generate_manim_code,
                inputs=[instruction_input, temperature, top_p, max_tokens, show_reasoning],
                outputs=[code_output, reasoning_output, full_response]
            )
            
            # Footer
            gr.Markdown("""
            ---
            **Note:** The generated code is meant to be used with the Manim library. 
            Make sure you have Manim installed to run the generated animations.
            
            For more information about Manim, visit: [manim.community](https://www.manim.community/)
            """)
        
        return demo

def main():
    parser = argparse.ArgumentParser(description="Launch Gradio demo for Manim code generation")
    parser.add_argument("--adapter_path", type=str, required=True,
                        help="Path to the LoRA adapter directory")
    parser.add_argument("--base_model_id", type=str, 
                        default="Qwen/Qwen2.5-Coder-7B-Instruct",
                        help="Base model identifier")
    parser.add_argument("--port", type=int, default=7860,
                        help="Port to run the Gradio interface on")
    parser.add_argument("--host", type=str, default="127.0.0.1",
                        help="Host to run the Gradio interface on")
    parser.add_argument("--share", action="store_true",
                        help="Create a public Gradio link")
    parser.add_argument("--use_fp16", action="store_true", default=True,
                        help="Use FP16 precision")
    
    args = parser.parse_args()
    
    # Create the Gradio app
    logger.info("Initializing Manim code generator...")
    gradio_generator = GradioManimGenerator(
        args.base_model_id, 
        args.adapter_path, 
        args.use_fp16
    )
    
    demo = gradio_generator.create_interface()
    
    # Launch the interface
    logger.info(f"Launching Gradio interface on {args.host}:{args.port}")
    if args.share:
        logger.info("Creating public link...")
    
    demo.launch(
        server_name=args.host,
        server_port=args.port,
        share=args.share,
        show_error=True
    )

if __name__ == "__main__":
    main() 