"""
Sample configuration for the Animation Pipeline System.

Copy this file and modify as needed for your setup.
"""

import os
from pipeline.models import PipelineConfig
from agent.models import AgentConfig


def create_default_config() -> PipelineConfig:
    """Create default pipeline configuration."""
    
    # Agent configuration
    agent_config = AgentConfig(
        model_name=os.getenv("PIPELINE_MODEL", "gpt-4o-mini"),
        temperature=float(os.getenv("PIPELINE_TEMPERATURE", "0.7")),
        max_tokens=int(os.getenv("PIPELINE_MAX_TOKENS", "4000")),
        openai_api_key=os.getenv("OPENAI_API_KEY")
    )
    
    # Pipeline configuration
    config = PipelineConfig(
        agent_config=agent_config,
        storage_path=os.getenv("PIPELINE_STORAGE_PATH", "./pipeline_data"),
        output_path=os.getenv("PIPELINE_OUTPUT_PATH", "./outputs"),
        max_code_iterations=int(os.getenv("MAX_CODE_ITERATIONS", "3")),
        max_render_attempts=int(os.getenv("MAX_RENDER_ATTEMPTS", "2")),
        render_quality=os.getenv("RENDER_QUALITY", "medium_quality"),
        cache_enabled=True,
        cleanup_temp_files=True
    )
    
    return config


def create_development_config() -> PipelineConfig:
    """Create configuration optimized for development."""
    config = create_default_config()
    
    # Development optimizations
    config.max_code_iterations = 2
    config.max_render_attempts = 1
    config.render_quality = "low_quality"
    config.progress_update_interval = 1.0
    
    return config


def create_production_config() -> PipelineConfig:
    """Create configuration optimized for production."""
    config = create_default_config()
    
    # Production optimizations
    config.max_code_iterations = 3
    config.max_render_attempts = 2
    config.render_quality = "high_quality"
    config.parallel_rendering = True
    config.progress_update_interval = 2.0
    
    return config
