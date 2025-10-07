"""
Setup script for the Animation Pipeline System.

Initializes database, creates necessary directories, and validates system requirements.
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List


def check_python_version() -> bool:
    """Check if Python version is compatible."""
    return sys.version_info >= (3, 8)


def check_dependencies() -> Dict[str, bool]:
    """Check if required dependencies are installed."""
    dependencies = {
        "openai": False,
        "langchain": False,
        "langchain_openai": False,
        "pydantic": False,
        "sqlite3": False,
        "manim": False
    }
    
    # Check each dependency
    for dep in dependencies:
        try:
            if dep == "sqlite3":
                import sqlite3
            elif dep == "manim":
                import manim
            elif dep == "openai":
                import openai
            elif dep == "langchain":
                import langchain
            elif dep == "langchain_openai":
                import langchain_openai
            elif dep == "pydantic":
                import pydantic
            
            dependencies[dep] = True
        except ImportError:
            dependencies[dep] = False
    
    return dependencies


def create_directories(base_path: str = ".") -> List[str]:
    """Create necessary directories for the pipeline system."""
    directories = [
        os.path.join(base_path, "pipeline_data"),
        os.path.join(base_path, "outputs"),
        os.path.join(base_path, "outputs", "temp")
    ]
    
    created = []
    for directory in directories:
        try:
            Path(directory).mkdir(parents=True, exist_ok=True)
            created.append(directory)
        except Exception as e:
            print(f"Warning: Failed to create directory {directory}: {e}")
    
    return created


def initialize_database(db_path: str = "./pipeline_data/pipeline.db") -> bool:
    """Initialize the SQLite database."""
    try:
        # Handle both direct execution and module execution
        try:
            from .storage import setup_database
        except ImportError:
            # If relative import fails, try absolute import
            import sys
            import os
            # Add parent directory to path
            current_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(current_dir)
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)
            from pipeline.storage import setup_database
        
        return setup_database(db_path)
    except Exception as e:
        print(f"Failed to initialize database: {e}")
        return False


def create_env_template(path: str = ".env.template") -> bool:
    """Create environment variable template file."""
    template_content = """# Animation Pipeline Environment Variables

# Required: OpenAI API Key for AI agents
OPENAI_API_KEY=your_openai_api_key_here

# Optional: Tavily API Key for enhanced web search (will use DuckDuckGo if not provided)
TAVILY_API_KEY=your_tavily_api_key_here

# Optional: Custom paths
PIPELINE_STORAGE_PATH=./pipeline_data
PIPELINE_OUTPUT_PATH=./outputs

# Optional: Model configuration
PIPELINE_MODEL=gpt-4o-mini
PIPELINE_TEMPERATURE=0.7
PIPELINE_MAX_TOKENS=4000

# Optional: Rendering configuration
RENDER_QUALITY=medium_quality
MAX_CODE_ITERATIONS=3
MAX_RENDER_ATTEMPTS=2
"""
    
    try:
        with open(path, 'w') as f:
            f.write(template_content)
        return True
    except Exception as e:
        print(f"Failed to create environment template: {e}")
        return False


def create_config_file(path: str = "pipeline_config.py") -> bool:
    """Create a sample configuration file."""
    config_content = '''"""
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
'''
    
    try:
        with open(path, 'w') as f:
            f.write(config_content)
        return True
    except Exception as e:
        print(f"Failed to create config file: {e}")
        return False


def create_demo_script(path: str = "pipeline_demo.py") -> bool:
    """Create a demo script showing how to use the pipeline."""
    demo_content = '''"""
Demo script for the Animation Pipeline System.

Shows basic usage of the pipeline API.
"""

import os
from pipeline.api import create_pipeline_api


def progress_callback(stage: str, progress: float, details: str):
    """Callback function to receive progress updates."""
    print(f"[{progress:5.1f}%] {stage}: {details}")


def main():
    """Run a simple animation generation demo."""
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set")
        print("Please set your OpenAI API key before running the demo")
        return
    
    # Create API instance
    api = create_pipeline_api(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        tavily_api_key=os.getenv("TAVILY_API_KEY")
    )
    
    # Test query
    query = "Explain how photosynthesis works in plants"
    
    print(f"🚀 Starting animation generation for: {query}")
    print("This may take 3-5 minutes...")
    print()
    
    # Start generation
    result = api.start_animation_generation(
        query=query,
        progress_callback=progress_callback
    )
    
    if result["success"]:
        query_hash = result["query_hash"]
        print(f"✅ Generation started successfully!")
        print(f"   Query Hash: {query_hash}")
        print(f"   Track progress with: api.get_execution_status('{query_hash}')")
        
        # Wait for completion (in a real app, you'd poll periodically)
        import time
        while True:
            status = api.get_execution_status(query_hash)
            if status and status["status"] in ["completed", "failed"]:
                break
            time.sleep(5)
        
        # Get final results
        if status["status"] == "completed":
            results = api.get_execution_results(query_hash)
            print(f"\\n🎉 Animation completed successfully!")
            print(f"   Final video: {results['final_video']['path']}")
            print(f"   Scenes completed: {results['metrics']['scenes_completed']}")
        else:
            print(f"\\n❌ Animation generation failed")
            print(f"   Error: {status.get('error', 'Unknown error')}")
    
    else:
        print(f"❌ Failed to start generation: {result.get('error')}")


if __name__ == "__main__":
    main()
'''
    
    try:
        with open(path, 'w') as f:
            f.write(demo_content)
        return True
    except Exception as e:
        print(f"Failed to create demo script: {e}")
        return False


def run_setup(base_path: str = ".") -> Dict[str, Any]:
    """Run the complete setup process."""
    print("🚀 Setting up Animation Pipeline System...")
    print()
    
    setup_results = {
        "python_version_ok": False,
        "dependencies": {},
        "directories_created": [],
        "database_initialized": False,
        "env_template_created": False,
        "config_file_created": False,
        "demo_script_created": False,
        "success": False
    }
    
    # Check Python version
    print("1. Checking Python version...")
    setup_results["python_version_ok"] = check_python_version()
    if setup_results["python_version_ok"]:
        print("   ✅ Python version is compatible")
    else:
        print("   ❌ Python 3.8+ required")
        return setup_results
    
    # Check dependencies
    print("\\n2. Checking dependencies...")
    setup_results["dependencies"] = check_dependencies()
    missing_deps = [dep for dep, available in setup_results["dependencies"].items() if not available]
    
    if missing_deps:
        print(f"   ❌ Missing dependencies: {', '.join(missing_deps)}")
        print("   Install missing dependencies with:")
        for dep in missing_deps:
            if dep == "manim":
                print(f"      pip install manim")
            else:
                print(f"      pip install {dep}")
    else:
        print("   ✅ All dependencies available")
    
    # Create directories
    print("\\n3. Creating directories...")
    setup_results["directories_created"] = create_directories(base_path)
    print(f"   ✅ Created {len(setup_results['directories_created'])} directories")
    
    # Initialize database
    print("\\n4. Initializing database...")
    db_path = os.path.join(base_path, "pipeline_data", "pipeline.db")
    setup_results["database_initialized"] = initialize_database(db_path)
    if setup_results["database_initialized"]:
        print("   ✅ Database initialized successfully")
    else:
        print("   ❌ Database initialization failed")
    
    # Create environment template
    print("\\n5. Creating environment template...")
    env_path = os.path.join(base_path, ".env.template")
    setup_results["env_template_created"] = create_env_template(env_path)
    if setup_results["env_template_created"]:
        print("   ✅ Environment template created")
    else:
        print("   ❌ Failed to create environment template")
    
    # Create config file
    print("\\n6. Creating configuration file...")
    config_path = os.path.join(base_path, "pipeline_config.py")
    setup_results["config_file_created"] = create_config_file(config_path)
    if setup_results["config_file_created"]:
        print("   ✅ Configuration file created")
    else:
        print("   ❌ Failed to create configuration file")
    
    # Create demo script
    print("\\n7. Creating demo script...")
    demo_path = os.path.join(base_path, "pipeline_demo.py")
    setup_results["demo_script_created"] = create_demo_script(demo_path)
    if setup_results["demo_script_created"]:
        print("   ✅ Demo script created")
    else:
        print("   ❌ Failed to create demo script")
    
    # Determine overall success
    critical_components = [
        setup_results["python_version_ok"],
        setup_results["database_initialized"],
        len(missing_deps) == 0
    ]
    setup_results["success"] = all(critical_components)
    
    print("\\n" + "="*50)
    if setup_results["success"]:
        print("🎉 Setup completed successfully!")
        print()
        print("Next steps:")
        print("1. Copy .env.template to .env and fill in your API keys")
        print("2. Run: python pipeline_demo.py")
        print("3. Check the documentation for integration examples")
    else:
        print("⚠️  Setup completed with issues")
        print("Please resolve the issues above before using the system")
    
    return setup_results


if __name__ == "__main__":
    run_setup() 