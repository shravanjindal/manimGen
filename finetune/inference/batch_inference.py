#!/usr/bin/env python3
"""
Batch Manim Code Generation Script
=================================

This script processes multiple instructions from a file and generates
Manim code for each one, saving the results to individual files.
"""

import os
import argparse
import json
import csv
from pathlib import Path
from simple_inference import ManimCodeGenerator
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_instructions_from_file(file_path):
    """Load instructions from various file formats."""
    file_path = Path(file_path)
    instructions = []
    
    if file_path.suffix.lower() == '.json':
        with open(file_path, 'r') as f:
            data = json.load(f)
            if isinstance(data, list):
                instructions = data
            elif isinstance(data, dict) and 'instructions' in data:
                instructions = data['instructions']
            else:
                raise ValueError("JSON file should contain a list of instructions or a dict with 'instructions' key")
    
    elif file_path.suffix.lower() == '.csv':
        with open(file_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if 'instruction' in row:
                    instructions.append(row['instruction'])
                else:
                    # If no 'instruction' column, take the first column
                    instructions.append(list(row.values())[0])
    
    elif file_path.suffix.lower() == '.txt':
        with open(file_path, 'r') as f:
            instructions = [line.strip() for line in f if line.strip()]
    
    else:
        raise ValueError(f"Unsupported file format: {file_path.suffix}")
    
    return instructions

def save_results(results, output_dir):
    """Save batch results to files."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Save individual code files
    for i, result in enumerate(results):
        code_file = output_dir / f"generated_code_{i+1:03d}.py"
        with open(code_file, 'w') as f:
            f.write(result['code'])
        
        # Save full response if reasoning was used
        if result.get('reasoning'):
            response_file = output_dir / f"full_response_{i+1:03d}.txt"
            with open(response_file, 'w') as f:
                f.write(f"INSTRUCTION:\n{result['instruction']}\n\n")
                f.write(f"REASONING:\n{result['reasoning']}\n\n")
                f.write(f"CODE:\n{result['code']}")
    
    # Save summary JSON
    summary_file = output_dir / "batch_summary.json"
    with open(summary_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    logger.info(f"Results saved to {output_dir}")
    logger.info(f"Generated {len(results)} code files")

def main():
    parser = argparse.ArgumentParser(description="Batch generate Manim code")
    parser.add_argument("--adapter_path", type=str, required=True,
                        help="Path to the LoRA adapter directory")
    parser.add_argument("--instructions_file", type=str, required=True,
                        help="File containing instructions (JSON, CSV, or TXT)")
    parser.add_argument("--output_dir", type=str, required=True,
                        help="Directory to save generated code files")
    parser.add_argument("--base_model_id", type=str, 
                        default="Qwen/Qwen2.5-Coder-7B-Instruct",
                        help="Base model identifier")
    parser.add_argument("--max_tokens", type=int, default=2048,
                        help="Maximum tokens to generate")
    parser.add_argument("--temperature", type=float, default=0.1,
                        help="Sampling temperature")
    parser.add_argument("--top_p", type=float, default=0.9,
                        help="Top-p sampling parameter")
    parser.add_argument("--reasoning_mode", action="store_true",
                        help="Use reasoning mode (for reasoning-trained models)")
    parser.add_argument("--use_fp16", action="store_true", default=True,
                        help="Use FP16 precision")
    
    args = parser.parse_args()
    
    # Load instructions
    logger.info(f"Loading instructions from {args.instructions_file}")
    instructions = load_instructions_from_file(args.instructions_file)
    logger.info(f"Loaded {len(instructions)} instructions")
    
    # Create generator
    generator = ManimCodeGenerator(
        args.base_model_id, 
        args.adapter_path, 
        args.use_fp16
    )
    
    # Process instructions
    results = []
    for i, instruction in enumerate(instructions):
        logger.info(f"Processing instruction {i+1}/{len(instructions)}")
        
        try:
            response = generator.generate_code(
                instruction,
                args.max_tokens,
                args.temperature,
                args.top_p,
                args.reasoning_mode
            )
            
            code = generator.extract_python_code(response)
            
            result = {
                'instruction': instruction,
                'code': code,
                'full_response': response
            }
            
            # Extract reasoning if in reasoning mode
            if args.reasoning_mode and "### Response:" in response:
                reasoning_part = response.split("### Response:")[0]
                result['reasoning'] = reasoning_part.strip()
            
            results.append(result)
            
        except Exception as e:
            logger.error(f"Error processing instruction {i+1}: {e}")
            results.append({
                'instruction': instruction,
                'code': f"# Error generating code: {e}",
                'full_response': f"Error: {e}",
                'error': str(e)
            })
    
    # Save results
    save_results(results, args.output_dir)
    
    logger.info("Batch processing completed!")

if __name__ == "__main__":
    main() 