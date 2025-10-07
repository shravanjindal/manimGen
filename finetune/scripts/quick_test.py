#!/usr/bin/env python3
"""
Quick Test Script for Manim Code Generator
==========================================

This script performs basic tests to validate the repository setup.
"""

import os
import sys
import torch
from pathlib import Path

# Add repo root to path
repo_root = Path(__file__).parent.parent
sys.path.append(str(repo_root))

def test_imports():
    """Test that all required imports work."""
    print("🔧 Testing imports...")
    
    try:
        import transformers
        import datasets
        import peft
        import trl
        print("✅ Core ML libraries imported successfully")
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    
    try:
        import pandas as pd
        import numpy as np
        print("✅ Data processing libraries imported successfully")
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    
    return True

def test_cuda():
    """Test CUDA availability."""
    print("\n🖥️ Testing CUDA...")
    
    if torch.cuda.is_available():
        device_count = torch.cuda.device_count()
        device_name = torch.cuda.get_device_name(0)
        memory_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
        
        print(f"✅ CUDA available: {device_count} device(s)")
        print(f"   Device 0: {device_name}")
        print(f"   Memory: {memory_gb:.1f} GB")
        return True
    else:
        print("⚠️ CUDA not available - will use CPU (much slower)")
        return False

def test_data_files():
    """Test that data files exist."""
    print("\n📊 Testing data files...")
    
    data_dir = repo_root / "data"
    final_dir = data_dir / "final"
    
    required_files = [
        final_dir / "final_manim_dataset.parquet",
        final_dir / "final_manim_reasoning.parquet"
    ]
    
    all_exist = True
    for file_path in required_files:
        if file_path.exists():
            size_mb = file_path.stat().st_size / 1e6
            print(f"✅ {file_path.name} ({size_mb:.1f} MB)")
        else:
            print(f"❌ Missing: {file_path.name}")
            all_exist = False
    
    return all_exist

def test_model_files():
    """Test that model adapter files exist."""
    print("\n🤖 Testing model files...")
    
    models_dir = repo_root / "models"
    
    adapters = [
        models_dir / "manim_sft_p100_adapter",
        models_dir / "manim_reasoning_sft_p100_adapter_v2"
    ]
    
    all_exist = True
    for adapter_path in adapters:
        if adapter_path.exists() and (adapter_path / "adapter_config.json").exists():
            print(f"✅ {adapter_path.name}")
        else:
            print(f"❌ Missing or incomplete: {adapter_path.name}")
            all_exist = False
    
    return all_exist

def test_utils():
    """Test utility imports."""
    print("\n🔧 Testing utilities...")
    
    try:
        from utils.data_utils import format_prompt
        from utils.model_utils import create_quantization_config
        
        # Test basic functionality
        prompt = format_prompt("test instruction", "test code")
        config = create_quantization_config()
        
        print("✅ Utility functions working")
        return True
    except Exception as e:
        print(f"❌ Utility test failed: {e}")
        return False

def test_inference_scripts():
    """Test that inference scripts can be imported."""
    print("\n🚀 Testing inference scripts...")
    
    try:
        # Test imports without loading models
        from inference.simple_inference import ManimCodeGenerator
        from inference.batch_inference import load_instructions_from_file
        
        print("✅ Inference scripts can be imported")
        return True
    except Exception as e:
        print(f"❌ Inference script import failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🎬 Manim Code Generator - Quick Test Suite")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("CUDA", test_cuda),
        ("Data Files", test_data_files),
        ("Model Files", test_model_files),
        ("Utilities", test_utils),
        ("Inference Scripts", test_inference_scripts),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 Test Summary:")
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Repository is ready to use.")
    else:
        print("⚠️ Some tests failed. Check the errors above.")
        print("\nCommon fixes:")
        print("- Install missing dependencies: pip install -r requirements.txt")
        print("- Download model adapters to models/ directory")
        print("- Ensure data files are in data/final/ directory")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 