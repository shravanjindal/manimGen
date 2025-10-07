"""
Utility functions for the Animation Pipeline System.
"""

import os
import shutil
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Optional


def create_output_directory(base_path: str, query_hash: str) -> str:
    """
    Create organized output directory structure for a pipeline execution.
    
    Args:
        base_path: Base output directory
        query_hash: Unique hash for the query
        
    Returns:
        Path to the created output directory
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dir_name = f"{timestamp}_{query_hash[:8]}"
    output_dir = os.path.join(base_path, dir_name)
    
    # Create directory structure
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    Path(os.path.join(output_dir, "scenes")).mkdir(exist_ok=True)
    Path(os.path.join(output_dir, "temp")).mkdir(exist_ok=True)
    
    return output_dir


def cleanup_temp_files(output_directory: str):
    """
    Clean up temporary files in the output directory.
    
    Args:
        output_directory: Path to the output directory
    """
    temp_dir = os.path.join(output_directory, "temp")
    if os.path.exists(temp_dir):
        try:
            shutil.rmtree(temp_dir)
        except Exception as e:
            print(f"Warning: Failed to cleanup temp files: {e}")


def get_file_hash(file_path: str) -> str:
    """
    Calculate MD5 hash of a file.
    
    Args:
        file_path: Path to the file
        
    Returns:
        MD5 hash as hexadecimal string
    """
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
    except Exception:
        return ""
    return hash_md5.hexdigest()


def ensure_directory_exists(directory_path: str):
    """
    Ensure a directory exists, creating it if necessary.
    
    Args:
        directory_path: Path to the directory
    """
    Path(directory_path).mkdir(parents=True, exist_ok=True)


def get_file_size(file_path: str) -> int:
    """
    Get file size in bytes.
    
    Args:
        file_path: Path to the file
        
    Returns:
        File size in bytes, 0 if file doesn't exist
    """
    try:
        return os.path.getsize(file_path)
    except Exception:
        return 0


def list_video_files(directory: str) -> List[str]:
    """
    List all video files in a directory.
    
    Args:
        directory: Directory to search
        
    Returns:
        List of video file paths
    """
    video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm'}
    video_files = []
    
    try:
        for file_name in os.listdir(directory):
            file_path = os.path.join(directory, file_name)
            if os.path.isfile(file_path):
                _, ext = os.path.splitext(file_name)
                if ext.lower() in video_extensions:
                    video_files.append(file_path)
    except Exception:
        pass
    
    return sorted(video_files)


def safe_filename(name: str) -> str:
    """
    Convert a string to a safe filename.
    
    Args:
        name: Original name
        
    Returns:
        Safe filename string
    """
    # Remove or replace unsafe characters
    safe_chars = []
    for char in name:
        if char.isalnum() or char in '-_. ':
            safe_chars.append(char)
        else:
            safe_chars.append('_')
    
    # Replace spaces with underscores and limit length
    safe_name = ''.join(safe_chars).replace(' ', '_')
    return safe_name[:50]  # Limit to 50 characters


def format_duration(seconds: float) -> str:
    """
    Format duration in seconds to a human-readable string.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted duration string
    """
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes}m {secs:.1f}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours}h {minutes}m {secs:.1f}s"


def format_file_size(bytes_size: int) -> str:
    """
    Format file size in bytes to human-readable string.
    
    Args:
        bytes_size: Size in bytes
        
    Returns:
        Formatted size string
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f}{unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f}TB"


def validate_manim_installation() -> bool:
    """
    Check if Manim is properly installed and accessible.
    
    Returns:
        True if Manim is available, False otherwise
    """
    try:
        import manim
        return True
    except ImportError:
        return False


def get_system_info() -> dict:
    """
    Get system information for debugging and diagnostics.
    
    Returns:
        Dictionary with system information
    """
    import platform
    import sys
    
    info = {
        "platform": platform.platform(),
        "python_version": sys.version,
        "manim_available": validate_manim_installation(),
        "timestamp": datetime.now().isoformat()
    }
    
    try:
        import manim
        info["manim_version"] = manim.__version__
    except Exception:
        info["manim_version"] = "Not available"
    
    return info 