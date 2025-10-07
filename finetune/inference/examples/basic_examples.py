#!/usr/bin/env python3
"""
Basic Examples for Manim Code Generation
========================================

This file contains simple examples of how to use the Manim code generator
for basic animations.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simple_inference import ManimCodeGenerator

def basic_generation_example():
    """Basic example of generating Manim code."""
    
    # Initialize generator (you need to provide the actual adapter path)
    adapter_path = "../models/manim_sft_p100_adapter"  # Update this path
    generator = ManimCodeGenerator(
        base_model_id="Qwen/Qwen2.5-Coder-7B-Instruct",
        adapter_path=adapter_path
    )
    
    # Example instructions
    instructions = [
        "Create a red circle that moves from left to right",
        "Show text 'Hello World' that appears with a writing animation",
        "A blue square that rotates 360 degrees",
        "Two circles that collide in the center",
        "A sine wave that draws itself from left to right"
    ]
    
    print("🎬 Basic Manim Code Generation Examples")
    print("=" * 60)
    
    for i, instruction in enumerate(instructions, 1):
        print(f"\n📝 Example {i}: {instruction}")
        print("-" * 40)
        
        # Generate code
        response = generator.generate_code(instruction, temperature=0.1)
        code = generator.extract_python_code(response)
        
        print("Generated Code:")
        print(code)
        print("-" * 40)

def temperature_comparison_example():
    """Example showing how temperature affects generation."""
    
    adapter_path = "../models/manim_sft_p100_adapter"  # Update this path
    generator = ManimCodeGenerator(
        base_model_id="Qwen/Qwen2.5-Coder-7B-Instruct",
        adapter_path=adapter_path
    )
    
    instruction = "Create a bouncing ball animation"
    temperatures = [0.1, 0.5, 0.9]
    
    print("\n🌡️ Temperature Comparison Example")
    print("=" * 60)
    print(f"Instruction: {instruction}")
    
    for temp in temperatures:
        print(f"\n🔥 Temperature: {temp}")
        print("-" * 30)
        
        response = generator.generate_code(instruction, temperature=temp)
        code = generator.extract_python_code(response)
        
        print("Generated Code:")
        print(code[:300] + "..." if len(code) > 300 else code)
        print("-" * 30)

def save_generated_code_example():
    """Example of generating and saving code to files."""
    
    adapter_path = "../models/manim_sft_p100_adapter"  # Update this path
    generator = ManimCodeGenerator(
        base_model_id="Qwen/Qwen2.5-Coder-7B-Instruct",
        adapter_path=adapter_path
    )
    
    # Create output directory
    output_dir = "generated_examples"
    os.makedirs(output_dir, exist_ok=True)
    
    examples = [
        ("rotating_square", "A blue square that rotates continuously"),
        ("moving_text", "Text that moves across the screen and changes color"),
        ("growing_circle", "A circle that grows from a small dot to fill the screen"),
    ]
    
    print("\n💾 Saving Generated Code Examples")
    print("=" * 60)
    
    for filename, instruction in examples:
        print(f"Generating: {instruction}")
        
        response = generator.generate_code(instruction, temperature=0.1)
        code = generator.extract_python_code(response)
        
        # Add proper imports and formatting
        full_code = f'''"""
Generated Manim Animation
Instruction: {instruction}
"""

from manim import *

{code}
'''
        
        # Save to file
        output_path = os.path.join(output_dir, f"{filename}.py")
        with open(output_path, 'w') as f:
            f.write(full_code)
        
        print(f"✅ Saved to: {output_path}")
    
    print(f"\n📁 All examples saved to: {output_dir}/")

if __name__ == "__main__":
    print("🚀 Running Basic Manim Generation Examples")
    print("Note: Make sure to update the adapter_path in the examples!")
    
    try:
        # Uncomment the examples you want to run:
        # basic_generation_example()
        # temperature_comparison_example()
        # save_generated_code_example()
        
        print("\n⚠️  To run examples, uncomment the function calls in the main section")
        print("and update the adapter_path to point to your trained model.")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Make sure you have:")
        print("1. Updated the adapter_path to your trained model")
        print("2. Installed all required dependencies")
        print("3. Have sufficient GPU memory available") 