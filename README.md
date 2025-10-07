# 🎬 Manim Animation Generation Platform

A comprehensive platform for generating Manim animations using AI, featuring a React frontend, FastAPI backend, fine-tuned models, and robust rendering pipeline. This system provides multiple interfaces for creating mathematical and educational animations through natural language instructions.

## 🌟 Platform Overview

This platform combines several powerful components:

- **🖥️ React Frontend**: Modern, responsive web interface with real-time progress tracking
- **🚀 FastAPI Backend**: Robust API server with WebSocket support for live updates  
- **🤖 AI Agent System**: Multi-stage pipeline for research, planning, coding, and rendering
- **🧠 Fine-tuned Models**: Custom SFT and reasoning models trained on Manim code
- **🎥 Rendering Engine**: Safe, isolated Manim code execution with error handling
- **📊 Real-time Pipeline**: WebSocket-powered progress tracking through all stages

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     🌐 Frontend (React + TypeScript)                │
│                     Real-time Progress • Video Preview               │
└─────────────────────────┬───────────────────────────────────────────┘
                          │ HTTP/WebSocket
┌─────────────────────────▼───────────────────────────────────────────┐
│                     🚀 FastAPI Backend                              │
│                WebSocket Broadcasting • Pipeline API                │
└─────────────────────────┬───────────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────┐
│                    🤖 AI Agent Pipeline                             │
│     Research → Planning → Coding → Rendering → Composition          │
└─────────────────────────┬───────────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────┐
│                   🎥 Manim Rendering Engine                         │
│               Safe Execution • Error Handling • Cleanup             │
└─────────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
app/
├── 🖥️ frontend/                    # React frontend application
│   ├── src/
│   │   ├── components/             # React components (forms, progress, etc.)
│   │   ├── pages/                  # Main pages (home, preview, landing)
│   │   ├── services/              # API integration layer
│   │   ├── contexts/              # React contexts (theme, etc.)
│   │   └── types/                 # TypeScript type definitions
│   └── package.json               # Frontend dependencies
│
├── 🚀 pipeline/                    # FastAPI backend & pipeline system
│   ├── api.py                     # Main FastAPI application
│   ├── core.py                    # Pipeline orchestration
│   ├── models.py                  # Data models and schemas
│   ├── progress.py                # Real-time progress tracking
│   ├── storage.py                 # Database operations
│   └── web_server.py              # Production server setup
│
├── 🤖 agent/                       # AI agent system
│   ├── agents.py                  # Research, planning, coding agents
│   ├── workflow.py                # Agent workflow orchestration
│   ├── video_composer.py          # Video composition logic
│   ├── tools.py                   # Agent tools and utilities
│   └── config.py                  # Agent configuration
│
├── 🎥 engine/                      # Manim rendering engine
│   ├── manim_renderer.py          # Core rendering engine
│   ├── scene_detector.py          # AST-based scene detection
│   └── test_example.py            # Example scenes for testing
│
├── 🧠 finetune/                    # Fine-tuned model components
│   ├── models/                    # Pre-trained model adapters
│   ├── inference/                 # Inference scripts and APIs
│   ├── training/                  # Model training scripts
│   ├── streamlit_manim_generator.py # Streamlit UI for models
│   └── README.md                  # Detailed finetune documentation
│
├── 📊 outputs/                     # Generated animations and videos
├── 📋 requirements.txt             # Python dependencies
├── 🚀 start_production.py          # Production server launcher
└── 🌐 web_server.py               # Development server
```

## 🚀 Quick Start

### 1. Production Mode (Full Platform)

The easiest way to get started with the complete platform:

```bash
# Clone and navigate to the project
git clone <repository-url>
cd app

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your OpenAI API key

# Start the production server
python start_production.py
```

This will:
- ✅ Start the FastAPI backend on `http://localhost:8000`
- ✅ Serve the React frontend 
- ✅ Enable real-time WebSocket progress tracking
- ✅ Open your browser automatically

### 2. Fine-tuned Models (Streamlit UI)

For direct model inference with integrated rendering:

```bash
# Navigate to finetune directory
cd finetune

# Install additional dependencies
pip install streamlit

# Start the Streamlit app
streamlit run streamlit_manim_generator.py
```

Features:
- 🤖 Use fine-tuned SFT or reasoning models
- 🔄 Iterative refinement (up to 3 attempts)
- 🎬 Integrated rendering and video preview
- 📥 Download generated code and videos

### 3. Development Mode

For development and customization:

```bash
# Backend only
python web_server.py

# Frontend development (in another terminal)
cd frontend
npm install
npm run dev
```

## 🎯 Usage Examples

### Web Interface

1. **Navigate to** `http://localhost:8000`
2. **Enter your instruction**: "Create a sine wave animation with a moving dot"
3. **Watch real-time progress** through research → planning → coding → rendering
4. **Preview the result** and download the final video

### API Usage

```python
import requests

# Start animation generation
response = requests.post("http://localhost:8000/api/generate", 
    json={"query": "Create a rotating cube with changing colors"})

query_hash = response.json()["query_hash"]

# Check progress
status = requests.get(f"http://localhost:8000/api/status/{query_hash}")
print(status.json())

# Get final results
results = requests.get(f"http://localhost:8000/api/results/{query_hash}")
```

### Fine-tuned Models

```python
from finetune.inference.simple_inference import ManimCodeGenerator

# Initialize the generator
generator = ManimCodeGenerator(
    base_model_id="Qwen/Qwen2.5-Coder-7B-Instruct",
    adapter_path="finetune/models/manim_reasoning_sft_p100_adapter_v2"
)

# Generate code
code = generator.generate_code(
    "Create a bouncing ball animation",
    reasoning_mode=True
)

print(code)
```

## 📋 Features

### 🖥️ Frontend Features
- **Modern React Interface**: Built with TypeScript and Vite
- **Real-time Progress**: WebSocket-powered live updates
- **Video Preview**: Integrated video player with scrub controls
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Dark/Light Theme**: Automatic theme switching

### 🚀 Backend Features
- **FastAPI Framework**: High-performance async API
- **WebSocket Support**: Real-time bidirectional communication
- **SQLite Database**: Persistent storage for pipelines and results
- **File Serving**: Optimized video and asset serving
- **Health Monitoring**: Built-in health checks and status endpoints

### 🤖 AI Pipeline Features
- **Multi-Agent System**: Specialized agents for each pipeline stage
- **Web Research**: Automatic research using Tavily API
- **Intelligent Planning**: Video structure and scene breakdown
- **Code Generation**: OpenAI-powered Manim code creation
- **Error Recovery**: Automatic error detection and fixing
- **Video Composition**: MoviePy-based video concatenation

### 🎥 Rendering Engine Features
- **Safe Execution**: Isolated subprocess rendering
- **Scene Detection**: AST-based automatic scene discovery
- **Error Handling**: Comprehensive error capture and reporting
- **Timeout Protection**: Configurable rendering timeouts
- **File Management**: Automatic cleanup and organization

### 🧠 Fine-tuned Model Features
- **Two-Stage Training**: SFT + Reasoning enhancement
- **Memory Optimized**: Works on single GPU with QLoRA
- **Multiple Interfaces**: Streamlit, Gradio, and CLI options
- **Iterative Refinement**: Automatic error fixing and retry logic

## 🛠️ Configuration

### Environment Variables

```bash
# Required
OPENAI_API_KEY=your_openai_api_key_here

# Optional
TAVILY_API_KEY=your_tavily_api_key_here  # For web research
DATABASE_URL=sqlite:///pipeline_data/pipeline.db
LOG_LEVEL=INFO
```

### Pipeline Configuration

The pipeline behavior can be customized through `pipeline/pipeline_config.py`:

```python
# Agent settings
MAX_SCENES = 8
RETRY_ATTEMPTS = 3
RESEARCH_TIMEOUT = 60

# Rendering settings
RENDER_QUALITY = "medium_quality"
RENDER_TIMEOUT = 120

# Video composition
DEFAULT_TRANSITION_DURATION = 0.5
```

## 📊 Pipeline Stages

The AI pipeline consists of five main stages:

1. **🔍 Research** (5-15%): Web research using Tavily API to gather relevant information
2. **📝 Planning** (15-25%): Video structure planning and scene breakdown
3. **💻 Coding** (25-80%): Manim code generation with iterative error fixing
4. **🎬 Rendering** (80-95%): Safe execution and video generation
5. **🎞️ Composition** (95-100%): Video concatenation with transitions

Each stage provides real-time progress updates via WebSocket to the frontend.

## 🧪 Testing

### Run Full System Test
```bash
python test_enhanced_pipeline.py
```

### Test Individual Components
```bash
# Test rendering engine
python engine/test_example.py

# Test fine-tuned models
cd finetune
python inference/examples/basic_examples.py

# Test API endpoints
python test_api_directly.py
```

## 🔧 Development

### Adding New Agents
```python
# In agent/agents.py
class CustomAgent(BaseAgent):
    def execute(self, instruction: str) -> str:
        # Your custom logic here
        return result
```

### Extending the Pipeline
```python
# In pipeline/core.py
async def custom_stage(self, query: str) -> str:
    # Add your custom pipeline stage
    return result
```

### Frontend Development
```bash
cd frontend
npm run dev          # Development server
npm run build        # Production build
npm run type-check   # TypeScript checking
```

## 📈 Performance

### System Requirements
- **Minimum**: 8GB RAM, 4GB VRAM (for inference)
- **Recommended**: 16GB RAM, 8GB VRAM (for full pipeline)
- **Optimal**: 32GB RAM, 16GB VRAM (for training)

### Scaling
- **Horizontal**: Multiple backend instances with load balancer
- **Vertical**: Increase worker processes and GPU memory
- **Caching**: Redis for session storage and result caching

## 🤝 Contributing

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Install development dependencies**: `pip install -r requirements-dev.txt`
4. **Make your changes** and add tests
5. **Run the test suite**: `python -m pytest`
6. **Submit a pull request**

### Development Guidelines
- Follow PEP 8 for Python code
- Use TypeScript for frontend components
- Add tests for new features
- Update documentation as needed

## 📄 Documentation

- **📋 [Pipeline README](pipeline/README.md)**: Backend architecture and API details
- **🧠 [Finetune README](finetune/README.md)**: Model training and inference
- **🖥️ [Frontend Integration](FRONTEND_INTEGRATION_README.md)**: Frontend setup and development
- **🔧 [Troubleshooting Guide](TROUBLESHOOTING_QUICK_REFERENCE.md)**: Common issues and solutions

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **[Manim Community](https://www.manim.community/)**: The amazing animation engine
- **[OpenAI](https://openai.com/)**: GPT models for code generation
- **[Qwen2.5-Coder](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)**: Base model for fine-tuning
- **[React](https://reactjs.org/)** and **[FastAPI](https://fastapi.tiangolo.com/)**: Frontend and backend frameworks

---

**🎬 Ready to create amazing animations? Start with `python start_production.py` and let AI bring your mathematical ideas to life!**