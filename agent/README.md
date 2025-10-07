# Manim Animation Generator - Agent System

A robust, AI-powered system for generating educational Manim animations with enhanced positioning, text visibility, and collision avoidance capabilities.

## 🚀 Features

### Core Capabilities
- **Research Agent**: Web-based research using Tavily and DuckDuckGo
- **Planning Agent**: Intelligent video structure and scene planning
- **Coding Agent**: Manim code generation with enhanced safety features
- **Structured Output**: All agents use Pydantic models for reliable responses

### Enhanced Positioning System
- **Collision-Aware Positioning**: Automatic detection and avoidance of overlapping elements
- **Zone-Based Layout**: Predefined zones with automatic alternatives when occupied
- **Bounds Checking**: Ensures all elements stay within frame boundaries
- **Dynamic Positioning**: Smart offset generation when predefined positions are unavailable

### Text Visibility & Contrast
- **Automatic Color Contrast**: Ensures text is visible against dark backgrounds
- **Color Cycling**: Intelligent color selection for multiple text elements
- **Visibility Rules**: Built-in guidelines preventing dark-on-dark combinations

## 📁 System Architecture

```
agent/
├── __init__.py           # Package initialization
├── models.py             # Pydantic data models
├── tools.py              # Web search and utility tools
├── agents.py             # Core agent implementations
├── workflow.py           # Agent orchestration (if implemented)
├── config.py             # Configuration management
├── requirements.txt      # Python dependencies
└── README.md             # This file
```

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.8+
- OpenAI API key
- Tavily API key (optional, for enhanced web search)
- Manim installed and configured

### Environment Setup
```bash
# Set environment variables
export OPENAI_API_KEY="your-openai-api-key"
export TAVILY_API_KEY="your-tavily-api-key"  # Optional

# Install dependencies
pip install -r requirements.txt
```

### Basic Configuration
```python
from agent.models import AgentConfig
from agent.agents import create_agents

# Configure agents
config = AgentConfig(
    model_name="gpt-4o-mini",
    temperature=0.7,
    max_tokens=4000,
    openai_api_key="your-key-here"
)

# Create agent instances
agents = create_agents(config)
```

## 🎯 Usage Guide

### Basic Workflow

```python
from agent.agents import create_agents
from agent.models import AgentConfig

# 1. Configure and create agents
config = AgentConfig(model_name="gpt-4o-mini", temperature=0.7)
agents = create_agents(config)

# 2. Research phase
research_result = agents["research"].research("Fibonacci sequence in nature")

# 3. Planning phase
plan_result = agents["planning"].plan_video(research_result)

# 4. Coding phase
scene_codes = agents["coding"].generate_all_scenes(plan_result)

# 5. Render scenes (using your existing rendering engine)
# render_scenes(scene_codes)
```

### Advanced Configuration

```python
config = AgentConfig(
    model_name="gpt-4o-mini",
    temperature=0.3,          # Lower for more consistent output
    max_tokens=6000,          # Higher for complex scenes
    openai_api_key="your-key",
    use_tavily_search=True,   # Enhanced web search
    max_search_results=8      # More comprehensive research
)
```

## 🎨 Enhanced Features Guide

### Text Visibility System

The system automatically ensures text visibility through:

#### Contrasting Colors
- **Light colors on dark background**: White, Yellow, Cyan, Hot Pink, Light Green, Orange
- **Automatic cycling**: Each text element gets a different contrasting color
- **Built-in prevention**: Dark-on-dark combinations are automatically avoided

#### Usage in Generated Code
```python
# The system automatically generates code like this:
text_color = get_contrasting_color()  # Returns visible color
title = Text("My Title", font_size=36, color=text_color)
```

### Collision-Aware Positioning

#### Zone System
Predefined zones with automatic alternatives:

```python
# Primary zones
"title"         # Top center for main titles
"subtitle"      # Below title for secondary text
"main_content"  # Center for primary content
"left_panel"    # Left side for supporting content
"right_panel"   # Right side for comparisons
"bottom_info"   # Bottom for conclusions/notes

# Alternative zones (used automatically when primary is occupied)
"top_left", "top_center", "top_right"
"center_left", "center_right"
"bottom_left", "bottom_center", "bottom_right"
```

#### Automatic Collision Avoidance
```python
# When a zone is occupied, alternatives are used automatically
pos1 = get_zone_position("subtitle")  # Gets primary subtitle position
pos2 = get_zone_position("subtitle")  # Gets alternative position automatically
```

### Bounds Checking

All positioning functions include automatic bounds checking:

```python
# Grid layouts auto-adjust spacing
positions = arrange_in_grid(6, max_cols=3)  # Automatically fits in frame

# Circle arrangements auto-adjust radius
positions = arrange_in_circle(8, radius=3.0)  # Keeps within bounds
```

## 🔧 Scene Code Structure

Generated scenes follow this enhanced structure:

```python
from manim import *
import math

class SceneName(Scene):
    def construct(self):
        self.camera.background_color = "#1e1e1e"
        
        # Enhanced positioning helpers (automatically included)
        def get_zone_position(zone_name, object_width=1, object_height=1):
            # Collision-aware positioning logic
            pass
        
        def get_contrasting_color():
            # Auto-cycling visible colors
            pass
        
        def arrange_in_grid(num_objects, max_cols=3, spacing=1.2):
            # Bounds-aware grid positioning
            pass
        
        # Scene content with enhanced positioning
        title = Text("Scene Title", font_size=36, color=get_contrasting_color())
        title.move_to(get_zone_position("title"))
        
        content = Text("Content", font_size=24, color=get_contrasting_color())
        content.move_to(get_zone_position("main_content"))
        
        # Animations
        self.play(Write(title))
        self.wait(1)
        self.play(FadeIn(content))
        self.wait(2)
```

## 📊 Best Practices

### For Research Agent
- Use specific, educational-focused queries
- Research agents perform multiple targeted searches automatically
- Results are filtered and ranked for relevance

### For Planning Agent
- Scenes automatically include intro/outro unless specified otherwise
- Voice-over text is generated for each scene
- Scene complexity is adjusted based on topic difficulty
- Positioning zones are specified in scene descriptions

### For Coding Agent
- All code includes enhanced positioning helpers automatically
- Text visibility is ensured through automatic color selection
- Bounds checking prevents out-of-frame elements
- Collision avoidance handles overlapping elements

### Error Handling
- Automatic code fixing for common Manim errors
- Graceful degradation for complex scenes
- Comprehensive error categorization and targeted fixes

## 🐛 Troubleshooting

### Common Issues

**Text Not Visible**
- Check that `get_contrasting_color()` is being used
- Verify dark background with light text combinations

**Overlapping Elements**
- Ensure `get_zone_position()` is used for all positioning
- Check that collision avoidance helpers are included

**Out-of-Bounds Elements**
- Verify bounds checking functions are embedded
- Use positioning helpers instead of manual coordinates

**Rendering Failures**
- Check generated code includes all required helper functions
- Verify only Text() objects are used (no Tex/MathTex)
- Ensure no external file references

### Debug Mode
```python
# Enable debugging for layout manager
layout_manager = LayoutManager()
print(layout_manager.get_positioning_summary())
```

## 🔄 Integration with Existing Systems

### With Existing Rendering Engine
```python
# Use with your existing manim_renderer.py
from engine.manim_renderer import ManimRenderer

renderer = ManimRenderer()
for scene_code in scene_codes:
    result = renderer.render_scene(scene_code.manim_code)
    if not result.success:
        # Use automatic fixing
        fixed_code = agents["coding"].fix_scene_code(
            scene_code, 
            {"error_message": result.error}
        )
        result = renderer.render_scene(fixed_code.manim_code)
```

### With Video Composition
```python
# After rendering individual scenes
from your_video_composer import VideoComposer

composer = VideoComposer()
final_video = composer.compose_scenes([
    scene.output_path for scene in rendered_scenes
])
```

## 📈 Performance Tips

1. **Batch Processing**: Generate all scenes before rendering
2. **Caching**: Research results can be cached for similar topics
3. **Parallel Rendering**: Process multiple scenes simultaneously
4. **Quality Settings**: Use lower quality for testing, high for final output

## 🤝 Contributing

### Adding New Features
1. Add Pydantic models to `models.py`
2. Implement new functionality in appropriate agent
3. Update positioning helpers if needed
4. Add tests and documentation

### Extending Positioning System
1. Add new zones to `LayoutManager.zones`
2. Define alternatives in `zone_alternatives`
3. Update helper function templates in agents

## 📝 License

This project is part of the larger Manim Animation Generator system. See main project for licensing details.

---

*For more information, see the main project documentation or contact the development team.* 