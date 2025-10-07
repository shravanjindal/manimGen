"""
Configuration utilities for the Manim Animation Generator Agentic Pipeline.

This module provides easy configuration setup and validation.
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any
from .models import AgentConfig


def load_config_from_env() -> AgentConfig:
    """
    Load configuration from environment variables.
    
    Returns:
        AgentConfig instance with settings from environment
    """
    return AgentConfig(
        model_name=os.getenv("MODEL_NAME", "gpt-4o-mini"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        tavily_api_key=os.getenv("TAVILY_API_KEY"),
        temperature=float(os.getenv("TEMPERATURE", "0.7")),
        max_tokens=int(os.getenv("MAX_TOKENS", "2000"))
    )


def create_config(
    openai_api_key: str,
    tavily_api_key: Optional[str] = None,
    model_name: str = "gpt-4o-mini",
    temperature: float = 0.7,
    max_tokens: int = 2000
) -> AgentConfig:
    """
    Create configuration with explicit parameters.
    
    Args:
        openai_api_key: OpenAI API key
        tavily_api_key: Tavily API key (optional)
        model_name: Model name to use
        temperature: LLM temperature
        max_tokens: Maximum tokens per request
        
    Returns:
        AgentConfig instance
    """
    return AgentConfig(
        model_name=model_name,
        openai_api_key=openai_api_key,
        tavily_api_key=tavily_api_key,
        temperature=temperature,
        max_tokens=max_tokens
    )


def validate_config(config: AgentConfig) -> Dict[str, Any]:
    """
    Validate configuration and return status.
    
    Args:
        config: Configuration to validate
        
    Returns:
        Dictionary with validation results
    """
    validation_result = {
        "valid": True,
        "warnings": [],
        "errors": []
    }
    
    # Check OpenAI API key
    if not config.openai_api_key:
        validation_result["valid"] = False
        validation_result["errors"].append("OpenAI API key is required")
    
    # Check Tavily API key (warning only)
    if not config.tavily_api_key:
        validation_result["warnings"].append(
            "Tavily API key not provided, will use DuckDuckGo for search"
        )
    
    # Check model name
    supported_models = [
        "gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-4", 
        "gpt-3.5-turbo", "gpt-3.5-turbo-16k"
    ]
    if config.model_name not in supported_models:
        validation_result["warnings"].append(
            f"Model '{config.model_name}' may not be supported. "
            f"Recommended: {', '.join(supported_models[:3])}"
        )
    
    # Check temperature range
    if not 0.0 <= config.temperature <= 2.0:
        validation_result["warnings"].append(
            f"Temperature {config.temperature} is outside recommended range (0.0-2.0)"
        )
    
    # Check max tokens
    if config.max_tokens < 100:
        validation_result["warnings"].append(
            f"Max tokens {config.max_tokens} may be too low for complex tasks"
        )
    elif config.max_tokens > 4000:
        validation_result["warnings"].append(
            f"Max tokens {config.max_tokens} may be very expensive"
        )
    
    return validation_result


def setup_environment_file(
    openai_api_key: str,
    tavily_api_key: Optional[str] = None,
    env_file_path: str = ".env"
) -> bool:
    """
    Create .env file with API keys.
    
    Args:
        openai_api_key: OpenAI API key
        tavily_api_key: Tavily API key (optional)
        env_file_path: Path to .env file
        
    Returns:
        True if successful, False otherwise
    """
    try:
        env_content = [
            "# Manim Animation Generator - Agent Configuration",
            f"OPENAI_API_KEY={openai_api_key}",
            "",
            "# Optional: Tavily search API key (will use DuckDuckGo if not provided)",
        ]
        
        if tavily_api_key:
            env_content.append(f"TAVILY_API_KEY={tavily_api_key}")
        else:
            env_content.append("# TAVILY_API_KEY=your-tavily-key")
        
        env_content.extend([
            "",
            "# Optional: Model configuration",
            "MODEL_NAME=gpt-4o-mini",
            "TEMPERATURE=0.7",
            "MAX_TOKENS=2000"
        ])
        
        with open(env_file_path, 'w') as f:
            f.write("\n".join(env_content))
        
        print(f"✅ Environment file created: {env_file_path}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to create environment file: {e}")
        return False


def quick_setup() -> AgentConfig:
    """
    Interactive setup for configuration.
    
    Returns:
        Configured AgentConfig instance
    """
    print("🔧 Manim Animation Generator - Quick Setup")
    print("=" * 50)
    
    # Get OpenAI API key
    openai_key = input("Enter your OpenAI API key: ").strip()
    if not openai_key:
        print("❌ OpenAI API key is required")
        return None
    
    # Get Tavily API key (optional)
    print("\nTavily provides better search results but requires an API key.")
    tavily_key = input("Enter your Tavily API key (optional, press Enter to skip): ").strip()
    if not tavily_key:
        tavily_key = None
        print("⚠️  Will use DuckDuckGo for search")
    
    # Model selection
    print("\nAvailable models:")
    models = ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"]
    for i, model in enumerate(models, 1):
        print(f"  {i}. {model}")
    
    model_choice = input(f"Select model (1-{len(models)}) [default: 1]: ").strip()
    try:
        model_idx = int(model_choice) - 1 if model_choice else 0
        model_name = models[model_idx]
    except (ValueError, IndexError):
        model_name = "gpt-4o-mini"
        print(f"Using default model: {model_name}")
    
    # Create configuration
    config = create_config(
        openai_api_key=openai_key,
        tavily_api_key=tavily_key,
        model_name=model_name
    )
    
    # Validate configuration
    validation = validate_config(config)
    
    print("\n📋 Configuration Summary:")
    print(f"  Model: {config.model_name}")
    print(f"  OpenAI Key: {'✅ Set' if config.openai_api_key else '❌ Missing'}")
    print(f"  Tavily Key: {'✅ Set' if config.tavily_api_key else '⚠️  Not set'}")
    
    if validation["warnings"]:
        print("\n⚠️  Warnings:")
        for warning in validation["warnings"]:
            print(f"  • {warning}")
    
    if not validation["valid"]:
        print("\n❌ Configuration errors:")
        for error in validation["errors"]:
            print(f"  • {error}")
        return None
    
    # Ask to save .env file
    save_env = input("\n💾 Save configuration to .env file? (y/n) [y]: ").strip().lower()
    if save_env in ['', 'y', 'yes']:
        setup_environment_file(openai_key, tavily_key)
    
    print("\n✅ Configuration complete!")
    return config


# Default configurations for different use cases
DEFAULT_CONFIGS = {
    "development": {
        "model_name": "gpt-4o-mini",
        "temperature": 0.7,
        "max_tokens": 1500
    },
    "production": {
        "model_name": "gpt-4o",
        "temperature": 0.5,
        "max_tokens": 2500
    },
    "cost_effective": {
        "model_name": "gpt-3.5-turbo",
        "temperature": 0.8,
        "max_tokens": 1200
    },
    "high_quality": {
        "model_name": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 3000
    }
}


def get_preset_config(
    preset: str,
    openai_api_key: str,
    tavily_api_key: Optional[str] = None
) -> AgentConfig:
    """
    Get a preset configuration.
    
    Args:
        preset: Preset name (development, production, cost_effective, high_quality)
        openai_api_key: OpenAI API key
        tavily_api_key: Tavily API key (optional)
        
    Returns:
        AgentConfig with preset values
    """
    if preset not in DEFAULT_CONFIGS:
        raise ValueError(f"Unknown preset: {preset}. Available: {list(DEFAULT_CONFIGS.keys())}")
    
    preset_config = DEFAULT_CONFIGS[preset]
    
    return AgentConfig(
        openai_api_key=openai_api_key,
        tavily_api_key=tavily_api_key,
        **preset_config
    ) 