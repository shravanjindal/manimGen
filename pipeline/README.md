# Animation Pipeline System

A comprehensive backend system for generating educational Manim animations from natural language queries. This pipeline orchestrates AI agents for research, planning, and code generation with robust progress tracking, error handling, and data persistence.

## 🚀 Quick Start

### 1. Setup

```bash
# Run the setup script
cd pipeline
python setup.py

# Copy environment template and configure
cp .env.template .env
# Edit .env with your API keys

# Install dependencies
pip install -r requirements.txt
```

### 2. Basic Usage

```python
from pipeline.api import create_pipeline_api

# Create API instance
api = create_pipeline_api()

# Define progress callback
def progress_callback(stage, progress, details):
    print(f"[{progress:5.1f}%] {stage}: {details}")

# Start animation generation
result = api.start_animation_generation(
    query="Explain how neural networks work",
    progress_callback=progress_callback
)

if result["success"]:
    query_hash = result["query_hash"]
    print(f"Started generation: {query_hash}")
```

## 📊 System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Pipeline      │    │   Agents        │
│   Application   │◄──►│   API Layer     │◄──►│   (Research,    │
│                 │    │                 │    │   Planning,     │
└─────────────────┘    └─────────────────┘    │   Coding)       │
                                               └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   Storage       │
                       │   (SQLite)      │
                       └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   Rendering     │
                       │   Engine        │
                       └─────────────────┘
```

## 📁 Directory Structure

```
pipeline/
├── __init__.py              # Package initialization
├── models.py                # Data models (Pydantic)
├── core.py                  # Main pipeline orchestrator
├── api.py                   # Frontend API interface
├── storage.py               # SQLite database operations
├── progress.py              # Progress tracking system
├── utils.py                 # Utility functions
├── exceptions.py            # Custom exceptions
├── setup.py                 # Setup and initialization script
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

## 🎯 Core Features

### Pipeline Orchestration
- **Multi-stage execution**: Research → Planning → Coding → Rendering → Composition
- **Error recovery**: Automatic retry mechanisms with graceful degradation
- **Progress tracking**: Real-time updates with detailed stage information
- **Data persistence**: Complete state management with SQLite storage

### Comprehensive Data Tracking
For each query execution, the system tracks:

```python
{
    "query": "Original user query",
    "query_hash": "Unique identifier",
    "timestamp": "Execution start time",
    "agent_config": "AI agent configuration",
    "search_results": ["Web search results"],
    "plan": "Video structure and scene breakdown",
    "scenes": [
        {
            "scene_name": "Scene identifier",
            "scene_plan": "High-level scene plan",
            "scene_description": "Detailed description",
            "scene_voiceover": "Narration text",
            "code_iterations": ["All generation attempts"],
            "rendered_scene_location": "Output file path"
        }
    ],
    "final_rendered_location": "Complete video path",
    "metrics": "Performance and success statistics"
}
```

### Real-time Progress Updates
- **Stage-based progress**: 5 main stages with percentage completion
- **Scene-level tracking**: Individual scene progress with error details
- **Callback system**: Customizable progress notifications
- **Frontend integration**: Easy polling and status checking

## 🔧 Configuration

### Environment Variables
```bash
# Required
OPENAI_API_KEY=your_openai_api_key

# Optional
TAVILY_API_KEY=your_tavily_api_key
PIPELINE_STORAGE_PATH=./pipeline_data
PIPELINE_OUTPUT_PATH=./outputs
PIPELINE_MODEL=gpt-4o-mini
```

### Pipeline Configuration
```python
from pipeline.models import PipelineConfig
from agent.models import AgentConfig

config = PipelineConfig(
    agent_config=AgentConfig(
        model_name="gpt-4o-mini",
        temperature=0.7,
        max_tokens=4000
    ),
    max_code_iterations=3,
    max_render_attempts=2,
    render_quality="medium_quality",
    continue_on_scene_failure=True,
    cache_enabled=True
)
```

## 📡 API Reference

### Starting Pipeline Execution

```python
result = api.start_animation_generation(
    query="Your animation request",
    progress_callback=callback_function,
    config_override={"render_quality": "high_quality"}
)
```

**Returns:**
```python
{
    "success": True,
    "query_hash": "abc123...",
    "message": "Animation generation started",
    "estimated_duration": "3-5 minutes"
}
```

### Checking Execution Status

```python
status = api.get_execution_status(query_hash)
```

**Returns:**
```python
{
    "query": "Original query",
    "query_hash": "abc123...",
    "status": "rendering",  # pending, running, completed, failed
    "progress": 75.5,
    "stage": "rendering",
    "last_update": "Rendering scene 3 of 5",
    "thread_alive": True
}
```

### Retrieving Results

```python
results = api.get_execution_results(query_hash)
```

**Returns comprehensive results including:**
- Research findings and sources
- Video plan and scene breakdown
- Individual scene details and code iterations
- Final video location and metrics
- Error logs and debugging information

### System Management

```python
# List recent executions
recent = api.list_recent_executions(limit=10)

# Get system status
status = api.get_system_status()

# Health check
health = api.health_check()

# Cancel execution
api.cancel_execution(query_hash)
```

## 🔄 Execution Flow

### 1. Research Phase (5-25%)
- Web search using Tavily/DuckDuckGo
- Result filtering and relevance scoring
- Research summary generation
- Caching for similar queries

### 2. Planning Phase (25-40%)
- Video structure creation
- Scene breakdown with voice-over text
- Visual element planning
- Duration and complexity assessment

### 3. Coding Phase (40-70%)
- Scene-by-scene code generation
- Enhanced positioning and collision avoidance
- Text visibility optimization
- Automatic error fixing with retries

### 4. Rendering Phase (70-95%)
- Individual scene rendering using Manim
- Error recovery and alternative approaches
- Output file management
- Quality control and validation

### 5. Composition Phase (95-100%)
- Scene combination and sequencing
- Final video generation
- Metadata and summary creation
- Cleanup and file organization

## 💾 Data Persistence

### Database Schema
The system uses SQLite with these main tables:

- **pipeline_states**: Main execution records
- **scene_progress**: Individual scene tracking
- **code_iterations**: All code generation attempts
- **query_cache**: Research result caching

### File Organization
```
outputs/
├── 20241201_143022_abc12345/    # Timestamp + query hash
│   ├── scenes/
│   │   ├── scene_001.py
│   │   ├── scene_001.mp4
│   │   └── ...
│   ├── final_animation.mp4
│   └── pipeline_state.json
```

## 🔍 Error Handling

### Scene-Level Failures
- **Code generation errors**: Automatic fixing with agent feedback
- **Rendering failures**: Alternative approaches and simplification
- **Partial success**: Continue with remaining scenes
- **Skip thresholds**: Automatic scene skipping after repeated failures

### Pipeline-Level Recovery
- **Agent failures**: Graceful degradation with error logging
- **Storage failures**: Temporary storage with eventual consistency
- **Progress tracking**: Continues even if callbacks fail
- **Resource cleanup**: Automatic temporary file management

## 📈 Performance Optimization

### Caching Strategy
- **Research results**: 24-hour cache for search queries
- **Query deduplication**: Hour-level granularity for same queries
- **Incremental updates**: Resume from last successful stage

### Resource Management
- **Background execution**: Non-blocking API with threading
- **Memory efficiency**: Streaming progress updates
- **Disk optimization**: Automatic cleanup of temporary files
- **Concurrent execution**: Multiple pipeline support

## 🧪 Testing and Development

### Running Tests
```bash
# Basic functionality test
python pipeline_demo.py

# Health check
python -c "from pipeline.api import create_pipeline_api; print(create_pipeline_api().health_check())"

# Setup validation
python setup.py
```

### Development Configuration
```python
config = PipelineConfig(
    max_code_iterations=2,      # Faster iteration
    max_render_attempts=1,      # Quick feedback
    render_quality="low_quality", # Speed over quality
    progress_update_interval=1.0  # More frequent updates
)
```

## 🔧 Troubleshooting

### Common Issues

**Database Errors**
```bash
# Re-initialize database
python -c "from pipeline.storage import setup_database; setup_database()"
```

**Missing Dependencies**
```bash
pip install -r requirements.txt
```

**API Key Issues**
```bash
# Verify environment variables
echo $OPENAI_API_KEY
```

**Permission Errors**
```bash
# Check directory permissions
ls -la pipeline_data/
chmod 755 pipeline_data/
```

### Debug Mode
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Get detailed execution info
status = api.get_execution_status(query_hash)
print(f"Detailed status: {status}")
```

## 🔗 Integration Examples

### Web Application (Flask)
```python
from flask import Flask, jsonify, request
from pipeline.api import create_pipeline_api

app = Flask(__name__)
api = create_pipeline_api()

@app.route('/generate', methods=['POST'])
def generate_animation():
    query = request.json['query']
    result = api.start_animation_generation(query)
    return jsonify(result)

@app.route('/status/<query_hash>')
def get_status(query_hash):
    status = api.get_execution_status(query_hash)
    return jsonify(status)
```

### WebSocket Progress Streaming
```python
import asyncio
import websockets
import json

async def progress_handler(websocket, path):
    query_hash = path.split('/')[-1]
    
    while True:
        status = api.get_execution_status(query_hash)
        if status:
            await websocket.send(json.dumps(status))
            if status['status'] in ['completed', 'failed']:
                break
        await asyncio.sleep(2)
```

### React Frontend Integration
```javascript
// Start generation
const startGeneration = async (query) => {
  const response = await fetch('/api/generate', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({query})
  });
  return response.json();
};

// Poll for progress
const pollProgress = (queryHash, callback) => {
  const interval = setInterval(async () => {
    const status = await fetch(`/api/status/${queryHash}`);
    const data = await status.json();
    callback(data);
    
    if (data.status === 'completed' || data.status === 'failed') {
      clearInterval(interval);
    }
  }, 2000);
};
```

## 📚 Advanced Usage

### Custom Progress Callbacks
```python
def detailed_progress(stage, progress, details):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{timestamp} [{progress:5.1f}%] {stage}")
    
    # Log to file
    with open('progress.log', 'a') as f:
        f.write(f"{timestamp},{stage},{progress},{details}\n")
    
    # Send to monitoring system
    send_to_monitoring(stage, progress, details)
```

### Batch Processing
```python
queries = [
    "Explain photosynthesis",
    "How do neural networks work",
    "Describe the water cycle"
]

for query in queries:
    result = api.start_animation_generation(query)
    print(f"Started: {result['query_hash']}")
```

### Custom Configuration Profiles
```python
# Production config
prod_config = PipelineConfig(
    render_quality="high_quality",
    max_code_iterations=3,
    parallel_rendering=True,
    cache_enabled=True
)

# Development config  
dev_config = PipelineConfig(
    render_quality="low_quality",
    max_code_iterations=1,
    progress_update_interval=0.5
)

# Testing config
test_config = PipelineConfig(
    max_render_attempts=1,
    cleanup_temp_files=True,
    continue_on_scene_failure=False
)
```

## 🤝 Contributing

### Adding New Features
1. Update data models in `models.py`
2. Implement core logic in appropriate modules
3. Update API interface in `api.py`
4. Add tests and documentation
5. Update setup script if needed

### Code Style
- Follow PEP 8 conventions
- Use type hints throughout
- Include comprehensive docstrings
- Add error handling for all external calls

## 📄 License

This pipeline system is part of the larger Manim Animation Generator project. See the main project for licensing details.

---

*For more information, examples, and updates, visit the main project repository.* 