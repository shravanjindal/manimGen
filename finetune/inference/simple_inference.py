#!/usr/bin/env python3
"""
Simple Manim Code Generation Inference Script
============================================

This script provides a simple interface for generating Manim animation code
using either the SFT or reasoning-trained models.
"""

import os
import argparse
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import PeftModel
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ManimCodeGenerator:
    def __init__(self, base_model_id, adapter_path, use_fp16=True):
        """
        Initialize the Manim code generator.
        
        Args:
            base_model_id: HuggingFace model ID (e.g., "Qwen/Qwen2.5-Coder-7B-Instruct")
            adapter_path: Path to the LoRA adapter directory
            use_fp16: Whether to use FP16 precision
        """
        self.base_model_id = base_model_id
        self.adapter_path = adapter_path
        self.use_fp16 = use_fp16
        self.model = None
        self.tokenizer = None
        
        self._load_model()
    
    def _load_model(self):
        """Load the base model, adapter, and tokenizer."""
        logger.info(f"Loading base model: {self.base_model_id}")
        
        # Configure quantization
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16 if self.use_fp16 else torch.bfloat16
        )
        
        # Load base model
        base_model = AutoModelForCausalLM.from_pretrained(
            self.base_model_id,
            quantization_config=bnb_config,
            device_map="auto",
            torch_dtype=torch.float16 if self.use_fp16 else torch.bfloat16,
            trust_remote_code=True
        )
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(self.base_model_id, trust_remote_code=True)
        self.tokenizer.pad_token = self.tokenizer.eos_token
        
        # Load LoRA adapter
        logger.info(f"Loading LoRA adapter from: {self.adapter_path}")
        self.model = PeftModel.from_pretrained(base_model, self.adapter_path)
        logger.info("Model and adapter loaded successfully!")
    
    def generate_code(self, instruction, max_new_tokens=2048, temperature=0.1, top_p=0.9, reasoning_mode=False):
        """
        Generate Manim code for the given instruction.
        
        Args:
            instruction: The instruction describing the desired animation
            max_new_tokens: Maximum number of tokens to generate
            temperature: Sampling temperature (lower = more deterministic)
            top_p: Top-p sampling parameter
            reasoning_mode: Whether to expect reasoning in the output (for reasoning models)
            
        Returns:
            Generated code string
        """
        # Format prompt
        if reasoning_mode:
            prompt_template = f"### Instruction:\n{instruction}\n\n### Reasoning:\n"
        else:
            prompt_template = f"### Instruction:\n{instruction}\n\n### Response:\n"
        
        logger.info("Generating Manim code...")
        
        # Tokenize
        inputs = self.tokenizer(prompt_template, return_tensors="pt")
        if torch.cuda.is_available():
            inputs = inputs.to("cuda")
        
        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=temperature,
                top_p=top_p,
                eos_token_id=self.tokenizer.eos_token_id,
                pad_token_id=self.tokenizer.pad_token_id
            )
        
        # Decode response (skip the prompt tokens)
        response = self.tokenizer.decode(
            outputs[0][len(inputs.input_ids[0]):], 
            skip_special_tokens=True
        )
        
        return response.strip()
    
    def extract_python_code(self, response):
        """Extract Python code from the response."""
        # Look for code blocks
        if "```python" in response:
            start = response.find("```python") + len("```python")
            end = response.find("```", start)
            if end != -1:
                return response[start:end].strip()
        elif "```" in response:
            start = response.find("```") + 3
            end = response.find("```", start)
            if end != -1:
                return response[start:end].strip()
        
        # If no code blocks found, return the whole response
        return response.strip()

def main():
    parser = argparse.ArgumentParser(description="Generate Manim code using fine-tuned model")
    parser.add_argument("--adapter_path", type=str, required=True,
                        help="Path to the LoRA adapter directory")
    parser.add_argument("--instruction", type=str, required=True,
                        help="Instruction for the animation to generate")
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
    parser.add_argument("--save_code", type=str, default=None,
                        help="Path to save the generated code (optional)")
    parser.add_argument("--use_fp16", action="store_true", default=True,
                        help="Use FP16 precision")
    
    args = parser.parse_args()
    
    # Create generator
    generator = ManimCodeGenerator(
        args.base_model_id, 
        args.adapter_path, 
        args.use_fp16
    )
    
    # Generate code
    response = generator.generate_code(
        args.instruction,
        args.max_tokens,
        args.temperature,
        args.top_p,
        args.reasoning_mode
    )
    
    # Extract and display code
    code = generator.extract_python_code(response)
    
    print("\n" + "="*80)
    print("INSTRUCTION:")
    print(args.instruction)
    print("\n" + "="*80)
    
    if args.reasoning_mode and "### Response:" in response:
        reasoning_part = response.split("### Response:")[0]
        print("REASONING:")
        print(reasoning_part.strip())
        print("\n" + "="*80)
    
    print("GENERATED CODE:")
    print(code)
    print("="*80)
    
    # Save code if requested
    if args.save_code:
        with open(args.save_code, 'w') as f:
            f.write(code)
        logger.info(f"Code saved to {args.save_code}")

if __name__ == "__main__":
    main() 