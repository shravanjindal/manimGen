"""
Custom exceptions for the Animation Pipeline System.
"""


class PipelineError(Exception):
    """Base exception for pipeline errors."""
    pass


class AgentError(PipelineError):
    """Error occurred in one of the AI agents."""
    pass


class SceneRenderError(PipelineError):
    """Error occurred during scene rendering."""
    pass


class StorageError(PipelineError):
    """Error occurred in storage operations."""
    pass


class ConfigurationError(PipelineError):
    """Error in pipeline configuration."""
    pass 