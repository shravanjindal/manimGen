"""
Specialized agents for the Manim Animation Generator pipeline.

This module contains the Research, Planning, and Coding agents that work together
to create comprehensive Manim animations from user queries.
"""

import os
from typing import List, Optional, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from .models import (
    AgentConfig, ResearchState, PlanningState, CodingState, 
    SceneInfo, VideoStructure, SearchResult, ElementPosition
)
from .tools import WebSearchTool
from math import cos, sin, sqrt, atan2, pi as PI
from manim import *
import numpy as np
import random


class BaseAgent:
    """Base class for all agents with common functionality."""
    
    def __init__(self, config: AgentConfig):
        """Initialize the base agent with configuration."""
        self.config = config
        self.llm = self._setup_llm()
    
    def _setup_llm(self) -> ChatOpenAI:
        """Setup the language model with structured output."""
        return ChatOpenAI(
            model=self.config.model_name,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            openai_api_key=self.config.openai_api_key or os.getenv("OPENAI_API_KEY")
        )


class ResearchAgent(BaseAgent):
    """
    Research Agent responsible for gathering information about the topic.
    
    This agent searches the web for comprehensive information about the user's query
    and provides structured research findings.
    """
    
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.search_tool = WebSearchTool(
            use_tavily=True, 
            max_results=5
        )
        self.structured_llm = self.llm.with_structured_output(ResearchState, method="function_calling")
    
    def research(self, query: str) -> ResearchState:
        """
        Conduct comprehensive research on the given query.
        
        Args:
            query: User's original query
            
        Returns:
            ResearchState with comprehensive findings
        """
        print(f"🔍 Research Agent: Starting research on '{query}'")
        
        # Perform web searches
        search_results = self._perform_searches(query)
        
        # Create system prompt
        system_prompt = """You are a Research Agent specialized in gathering comprehensive information for educational video creation.

Your task is to:
1. Analyze the search results and extract key concepts
2. Identify different approaches to explaining the topic
3. Assess the complexity level (basic, intermediate, advanced)
4. Recommend appropriate video duration
5. Provide a comprehensive summary

Focus on finding information that would help create an engaging educational video.
Consider different learning styles and explanation approaches.
Be thorough but concise in your analysis."""

        # Create user prompt with search results
        search_content = self._format_search_results(search_results)
        user_prompt = f"""
Query: {query}

Search Results:
{search_content}

Please analyze this information and provide a comprehensive research summary that will help in creating an educational video about this topic.
"""

        # Get structured response
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        result = self.structured_llm.invoke(messages)
        result.search_results = search_results
        
        print(f"✅ Research Agent: Completed research with {len(search_results)} sources")
        return result
    
    def _perform_searches(self, query: str) -> List[SearchResult]:
        """Perform multiple targeted searches."""
        search_queries = [
            f"{query} explanation",
            f"{query} tutorial how to understand",
            f"{query} examples and applications",
            f"learn {query} step by step"
        ]
        
        all_results = []
        for search_query in search_queries:
            try:
                results = self.search_tool.search(search_query)
                all_results.extend(results)
            except Exception as e:
                print(f"Search error for '{search_query}': {e}")
        
        # Remove duplicates and limit results
        unique_results = {}
        for result in all_results:
            if result.url not in unique_results:
                unique_results[result.url] = result
        
        return list(unique_results.values())[:10]  # Limit to top 10 unique results
    
    def _format_search_results(self, results: List[SearchResult]) -> str:
        """Format search results for prompt."""
        formatted = []
        for i, result in enumerate(results, 1):
            formatted.append(f"""
Result {i}:
Title: {result.title}
URL: {result.url}
Content: {result.content[:500]}...
Relevance: {result.relevance_score}
""")
        return "\n".join(formatted)


class PlanningAgent(BaseAgent):
    """
    Planning Agent responsible for creating detailed video structure and scene breakdown.
    
    This agent takes research findings and creates a comprehensive plan for the video,
    including scene breakdown, voice-over text, and Manim-specific guidelines.
    """
    
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.structured_llm = self.llm.with_structured_output(PlanningState, method="function_calling")
    
    def plan_video(self, research_state: ResearchState) -> PlanningState:
        """
        Create a comprehensive video plan based on research findings.
        
        Args:
            research_state: Research findings from the Research Agent
            
        Returns:
            PlanningState with detailed video plan
        """
        print(f"📋 Planning Agent: Creating video plan for '{research_state.query}'")
        
        system_prompt = """You are a Planning Agent specialized in creating educational video structures for Manim animations.

Your responsibilities:
1. Create a logical scene breakdown that flows naturally with DYNAMIC scene count based on topic complexity
2. Always include intro and outro scenes unless explicitly told not to
3. Write engaging voice-over text for each scene
4. Consider Manim's capabilities and limitations
5. Ensure visual consistency across scenes
6. Plan for smooth transitions between scenes
7. Keep elements within frame boundaries
8. Avoid overly complex animations that might break

DYNAMIC SCENE COUNT STRATEGY:
- **Simple topics** (basic math, simple concepts): 3-4 scenes total
- **Medium complexity** (intermediate science, processes): 5-7 scenes total  
- **Complex topics** (advanced theories, multi-step processes): 7-10 scenes total
- **Highly complex** (research-level content, intricate systems): 10+ scenes total

Always justify your scene count choice in the planning notes.

ENGAGING SCENE DESCRIPTIONS - CREATE RICH, DETAILED NARRATIVES:
Instead of bland descriptions like:
❌ "The scene opens with a dynamic background illustrating molecular structures"

Create rich, engaging descriptions like:
✅ "The scene begins with vibrant, dancing molecular models floating across the screen in a mesmerizing ballet of chemistry. Colorful spheres representing atoms spin and connect, creating an immediate sense of wonder. The camera slowly zooms in on a specific molecule, highlighting its unique structure with glowing animations that pulse with life. Text labels elegantly appear next to each component, explaining their roles in simple, captivating language."

RICH DESCRIPTION REQUIREMENTS:
- Use vivid, descriptive language that paints a clear picture
- Specify exact visual movements and animations (spinning, pulsing, zooming, flowing)
- Include specific color schemes and visual metaphors
- Describe the emotional tone of the scene (exciting, mysterious, calming, dramatic)
- Detail the progression of visual elements (what appears first, how things transform)
- Specify unique visual effects and transitions between elements
- Include metaphors and analogies that make complex concepts accessible

IMPORTANT Manim Guidelines:
- Use programmatic positioning with collision-aware zone system
- Plan for element positions to avoid overlaps using zone alternatives
- Ensure text visibility with proper color contrast (light on dark background)
- Think about color consistency and readability
- Each scene should be standalone but cohesive with others
- Plan for fade transitions between scenes

TEXT VISIBILITY REQUIREMENTS:
- All text MUST use high-contrast colors (white, yellow, cyan, pink, light green, orange)
- NEVER use dark colors (black, dark blue, dark green) on dark background
- Plan for multiple text elements to use different contrasting colors
- Specify text positioning using named zones (title, subtitle, main_content, etc.)

POSITIONING STRATEGY:
- Use named zones: "title", "subtitle", "main_content", "left_panel", "right_panel", "bottom_info"
- For multiple similar elements, plan for automatic alternatives (the system will handle collisions)
- When describing scenes, specify preferred zones but trust the collision avoidance system
- Be specific about element placement: "Place main title in 'title' zone, supporting text in 'subtitle' zone"
- For multiple objects, specify layout type: "Arrange 4 circles in grid layout" or "Place 5 concepts in circle arrangement"

DETAILED SCENE DESCRIPTIONS:
- Be descriptive and detailed about the types of scenes you want with additional details about the position and type of movement you want.
  For example, if you want a scene with a red ball bouncing across the scene, you should describe the scene as "A red ball moving from left to right, bouncing off the bottom of the scene in a smooth motion".
- Be specific about the location and placement of objects as well as text in a particular scene using zone names.
- Strictly specify position of certain elements that should be correct for cohesion, such as if you want to denote an element of a matrix, instruct the coder to first get the location of the element, then draw an arrow such that it doesn't cover something unintentionally.
- Always specify text color requirements: "Use contrasting colors for all text elements"

Scene Duration Guidelines:
- Intro: 5-10 seconds
- Content scenes: 15-30 seconds each (longer for complex topics)
- Outro: 5-10 seconds
- Total video: Match research recommendation but allow flexibility

Voice-over Guidelines:
- Write natural, conversational text
- Keep it educational but engaging
- Match the complexity level from research
- Ensure smooth flow between scenes
- Use storytelling techniques and analogies
- Include questions to engage viewers
- Add emotional elements to maintain interest
"""

        user_prompt = f"""
Research Summary:
Query: {research_state.query}
Complexity Level: {research_state.complexity_level}
Recommended Duration: {research_state.recommended_duration}
Key Concepts: {', '.join(research_state.key_concepts)}

Research Summary: {research_state.summary}

Explanation Approaches Found:
{chr(10).join([f"- {approach}" for approach in research_state.explanation_approaches])}

Create a comprehensive video plan that transforms this research into an engaging educational video. 
Break it down into logical scenes with clear voice-over text and implementation guidelines.
"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        result = self.structured_llm.invoke(messages)
        
        print(f"✅ Planning Agent: Created plan with {len(result.scenes)} scenes")
        return result


class CodingAgent(BaseAgent):
    """
    Coding Agent responsible for generating Manim code for individual scenes.
    
    This agent takes scene specifications and creates standalone Manim code
    with precise element positioning and visual consistency.
    """
    
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.structured_llm = self.llm.with_structured_output(CodingState, method="function_calling")
        self.manim_knowledge = self._get_manim_knowledge()
        self.layout_manager = LayoutManager()
    
    def _get_manim_knowledge(self) -> str:
        """Comprehensive Manim API knowledge with enhanced positioning capabilities."""
        return """
MANIM API REFERENCE WITH ENHANCED POSITIONING (Current Version):

ESSENTIAL RULES - NEVER VIOLATE THESE:
1. NEVER use Always() - IT DOES NOT EXIST
2. NEVER use ShowCreation() - use Create() instead
3. NEVER use Code() with code= parameter - IT DOES NOT EXIST
4. ALWAYS use Text() for simple text, NOT Tex() or MathTex()
5. ALWAYS add required imports at the top
6. Scene class name MUST EXACTLY match the scene_name from scene_info
7. ALWAYS use the LayoutManager for precise positioning
8. Use embedded SVG elements for complex visual elements

REQUIRED IMPORTS (ALWAYS INCLUDE THESE AT THE TOP):
```python
from manim import *
import numpy as np
import random
from math import cos, sin, sqrt, atan2, pi as PI
```

🎨 SVG INTEGRATION FOR ENHANCED VISUALS:

**WHEN SVG IS ESSENTIAL:**
- Molecular structures and chemical compounds
- Anatomical diagrams and biological systems
- Electronic circuits and technical schematics
- Mathematical function plots and geometric constructions
- Custom educational icons and symbols
- Flow charts and process diagrams
- Artistic elements that significantly enhance learning

**SVG CREATION EXAMPLES:**

1. **Simple Molecule (Water):**
```python
water_molecule_svg = '''<svg viewBox="0 0 200 150" xmlns="http://www.w3.org/2000/svg">
    <circle cx="100" cy="75" r="20" fill="#FF4444" stroke="#FFFFFF" stroke-width="2"/>
    <circle cx="60" cy="110" r="12" fill="#4444FF" stroke="#FFFFFF" stroke-width="1"/>
    <circle cx="140" cy="110" r="12" fill="#4444FF" stroke="#FFFFFF" stroke-width="1"/>
    <line x1="100" y1="75" x2="60" y2="110" stroke="#FFFFFF" stroke-width="3"/>
    <line x1="100" y1="75" x2="140" y2="110" stroke="#FFFFFF" stroke-width="3"/>
    <text x="100" y="45" text-anchor="middle" fill="#FFFFFF" font-size="14">O</text>
    <text x="45" y="125" text-anchor="middle" fill="#FFFFFF" font-size="12">H</text>
    <text x="155" y="125" text-anchor="middle" fill="#FFFFFF" font-size="12">H</text>
</svg>'''
molecule = self.create_svg_element(water_molecule_svg)
```

2. **Mathematical Function:**
```python
function_graph_svg = '''<svg viewBox="0 0 300 200" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
            <polygon points="0 0, 10 3.5, 0 7" fill="#FFFFFF"/>
        </marker>
    </defs>
    <line x1="30" y1="170" x2="270" y2="170" stroke="#FFFFFF" stroke-width="2" marker-end="url(#arrowhead)"/>
    <line x1="30" y1="170" x2="30" y2="30" stroke="#FFFFFF" stroke-width="2" marker-end="url(#arrowhead)"/>
    <path d="M 30 170 Q 80 120 130 100 Q 180 80 230 60" stroke="#FFD700" stroke-width="3" fill="none"/>
    <text x="250" y="185" fill="#FFFFFF" font-size="14">x</text>
    <text x="15" y="25" fill="#FFFFFF" font-size="14">y</text>
    <text x="130" y="195" fill="#FFD700" font-size="12">f(x) = x²</text>
</svg>'''
graph = self.create_svg_element(function_graph_svg)
```

3. **Cell Structure:**
```python
cell_diagram_svg = '''<svg viewBox="0 0 250 200" xmlns="http://www.w3.org/2000/svg">
    <ellipse cx="125" cy="100" rx="110" ry="80" fill="none" stroke="#FFFFFF" stroke-width="3"/>
    <circle cx="125" cy="70" r="25" fill="#FF6B6B" stroke="#FFFFFF" stroke-width="2"/>
    <circle cx="90" cy="120" r="8" fill="#4ECDC4"/>
    <circle cx="160" cy="110" r="6" fill="#4ECDC4"/>
    <circle cx="110" cy="140" r="5" fill="#4ECDC4"/>
    <rect x="100" y="130" width="50" height="20" rx="10" fill="#95E1D3" stroke="#FFFFFF"/>
    <text x="125" y="70" text-anchor="middle" fill="#FFFFFF" font-size="10">Nucleus</text>
    <text x="125" y="155" text-anchor="middle" fill="#FFFFFF" font-size="8">Mitochondria</text>
</svg>'''
cell = self.create_svg_element(cell_diagram_svg)
```

**SVG POSITIONING AND ANIMATION:**
```python
# Create and position SVG element
svg_element = self.create_svg_element(my_svg_string)
svg_element.scale(0.8).move_to(self.get_zone_position("main_content"))

# Animate SVG elements
self.play(Create(svg_element), run_time=2)
self.play(svg_element.animate.rotate(PI/4), run_time=1)
self.play(svg_element.animate.scale(1.2), run_time=1)
```

**SVG COLOR GUIDELINES FOR DARK BACKGROUNDS:**
- Use bright colors: #FFFFFF (white), #FFD700 (gold), #FF6B6B (coral), #4ECDC4 (turquoise)
- Avoid dark colors: #000000, #333333, #666666
- Use stroke outlines to ensure visibility
- Test color contrast for educational clarity

CRITICAL COLOR USAGE - NEVER USE STRING COLORS:
❌ WRONG: color="cyan", color="white", color="yellow"
✅ CORRECT: color=CYAN, color=WHITE, color=YELLOW

AVAILABLE MANIM COLOR CONSTANTS:
- RED, GREEN, BLUE, YELLOW, ORANGE, PURPLE, PINK
- WHITE, BLACK, GRAY, GREY, LIGHT_GRAY, DARK_GRAY
- CYAN, MAGENTA, MAROON, TEAL, OLIVE, NAVY
- For visibility: Use WHITE, YELLOW, CYAN, ORANGE for text on dark backgrounds

ENHANCED POSITIONING SYSTEM:

LAYOUT ZONES (use with embedded get_zone_position function):
- "title" - Top center for main titles
- "subtitle" - Below title for subtitles  
- "main_content" - Center for primary content
- "left_panel" - Left side for secondary content
- "right_panel" - Right side for supplementary content
- "bottom_info" - Bottom for conclusions/notes
- "top_left", "top_right", "bottom_left", "bottom_right" - Corner positions

POSITIONING METHODS:

1. ABSOLUTE POSITIONING:
   ```python
   obj.move_to([x, y, 0])              # Exact coordinates
   obj.move_to(get_zone_position("title"))  # Zone-based (embed function)
   obj.to_edge(UP, buff=0.5)           # Edge positioning
   obj.to_corner(UL)                   # Corner positioning
   ```

2. RELATIVE POSITIONING:
   ```python
   obj2.next_to(obj1, RIGHT, buff=0.5)           # Next to another object
   obj2.next_to(obj1, DOWN, aligned_edge=LEFT)   # Aligned positioning
   obj.shift(UP * 0.5)                           # Relative movement
   ```

3. GROUP ARRANGEMENTS:
   ```python
   group.arrange(DOWN, buff=0.3)                 # Vertical arrangement
   group.arrange(RIGHT, center=False)            # Horizontal arrangement
   group.arrange_in_grid(rows=2, cols=3, buff=0.5)  # Grid layout
   ```

4. MATHEMATICAL POSITIONING:
   ```python
   # Built-in helper functions (embed these in your scene)
   def arrange_in_circle(num_objects, radius=2.5):
       positions = []
       for i in range(num_objects):
           angle = 2 * PI * i / num_objects
           x = radius * cos(angle)
           y = radius * sin(angle)
           positions.append([x, y, 0])
       return positions
   
   def arrange_in_grid(num_objects, max_cols=3, spacing=1.5):
       positions = []
       rows = (num_objects + max_cols - 1) // max_cols
       cols = min(num_objects, max_cols)
       start_x = -(cols - 1) * spacing / 2
       start_y = (rows - 1) * spacing / 2
       for i in range(num_objects):
           row = i // max_cols
           col = i % max_cols
           x = start_x + col * spacing
           y = start_y - row * spacing
           positions.append([x, y, 0])
       return positions
   
   # Usage
   objects = [Circle(), Square(), Triangle()]
   positions = arrange_in_circle(len(objects), radius=2)
   for obj, pos in zip(objects, positions):
       obj.move_to(pos)
   ```

ENHANCED SCENE STRUCTURE (ALWAYS USE THIS TEMPLATE):
```python
from manim import *
import numpy as np
import random
from math import cos, sin, sqrt, atan2, pi as PI

class SceneName(Scene):
    def construct(self):
        self.camera.background_color = "#1e1e1e"
        
        # Built-in positioning methods (always include these helper functions)
        def get_zone_position(zone_name):
            zones = {
                "title": [0, 3.2, 0],
                "subtitle": [0, 2.4, 0], 
                "main_content": [0, 0, 0],
                "left_panel": [-4.5, 0, 0],
                "right_panel": [4.5, 0, 0],
                "bottom_info": [0, -3.2, 0],
                "top_left": [-3, 2, 0], "top_right": [3, 2, 0],
                "bottom_left": [-3, -2, 0], "bottom_right": [3, -2, 0]
            }
            return zones.get(zone_name, [0, 0, 0])
        
        def arrange_in_circle(num_objects, radius=2.5):
            positions = []
            for i in range(num_objects):
                angle = 2 * PI * i / num_objects
                x = radius * cos(angle)
                y = radius * sin(angle)
                # Ensure within bounds
                x = max(-6, min(6, x))
                y = max(-3.5, min(3.5, y))
                positions.append([x, y, 0])
            return positions
        
        def arrange_in_grid(num_objects, max_cols=3, spacing=1.5):
            positions = []
            rows = (num_objects + max_cols - 1) // max_cols
            cols = min(num_objects, max_cols)
            start_x = -(cols - 1) * spacing / 2
            start_y = (rows - 1) * spacing / 2
            for i in range(num_objects):
                row = i // max_cols
                col = i % max_cols
                x = start_x + col * spacing
                y = start_y - row * spacing
                # Ensure within bounds
                x = max(-6, min(6, x))
                y = max(-3.5, min(3.5, y))
                positions.append([x, y, 0])
            return positions
        
        def get_random_color():
            colors = [RED, GREEN, BLUE, YELLOW, ORANGE, PURPLE, PINK, TEAL, MAROON]
            return random.choice(colors)
        
        def create_svg_element(svg_string, **kwargs):
            \"\"\"Create SVG element from embedded SVG string\"\"\"
            try:
                import tempfile
                import os
                with tempfile.NamedTemporaryFile(mode='w', suffix='.svg', delete=False) as f:
                    f.write(svg_string)
                    temp_path = f.name
                
                svg_obj = SVGMobject(temp_path, **kwargs)
                os.unlink(temp_path)
                return svg_obj
            except:
                return Circle(radius=0.5, color=WHITE)
        
        # Your scene content here - use ONLY Manim color constants
        # Example: title = Text("Hello", color=WHITE)
        # Example: circle = Circle(color=BLUE, fill_opacity=0.5)
        # Example: svg_element = create_svg_element(my_svg_string)
```

COLLISION-AWARE POSITIONING:
```python
# Simple collision avoidance with spacing
objects = [Circle(), Square(), Triangle()]
positions = arrange_in_circle(len(objects), radius=2.5)  # Ensures spacing
for obj, pos in zip(objects, positions):
    obj.move_to(pos)
```

RESPONSIVE LAYOUTS:
```python
# Adapt layout based on number of objects
def get_adaptive_positions(objects):
    num_objects = len(objects)
    if num_objects <= 3:
        return arrange_in_circle(num_objects, radius=2)
    elif num_objects <= 9:
        return arrange_in_grid(num_objects, max_cols=3)
    else:
        return arrange_in_grid(num_objects, max_cols=4, spacing=1.2)

# Usage
positions = get_adaptive_positions(my_objects)
for obj, pos in zip(my_objects, positions):
    obj.move_to(pos)
```

FRAME BOUNDARIES:
- Frame width: 14.22 units (safe range: -6.5 to 6.5)
- Frame height: 8 units (safe range: -3.5 to 3.5)  
- Always check positions are within bounds manually or use built-in positioning

ADVANCED POSITIONING PATTERNS:
```python
# Golden ratio positioning
phi = 1.618
obj.move_to([phi, 1, 0])

# Fibonacci spiral
for i, obj in enumerate(objects):
    angle = i * 0.618 * 2 * PI
    radius = 0.5 * sqrt(i)
    pos = [radius * cos(angle), radius * sin(angle), 0]
    obj.move_to(pos)

# Symmetrical layouts
center_objects = objects[:3]
side_objects = objects[3:]
for i, obj in enumerate(center_objects):
    obj.move_to([0, (i-1) * 1.5, 0])
for i, obj in enumerate(side_objects):
    obj.move_to([(-1)**i * 3, 0, 0])
```

ANIMATION PATTERNS THAT WORK:
- self.play(Write(text))
- self.play(Create(shape))
- self.play(FadeIn(object))
- self.play(*[Create(obj) for obj in objects])  # Multiple objects
- self.play(Transform(obj1, obj2))
- self.wait(1)

THINGS TO NEVER USE:
- Always() - DOES NOT EXIST
- ShowCreation() - DEPRECATED
- Code() - INCORRECT API
- Tex() - CAUSES LATEX ERRORS
- Complex animations that might fail
- External file references
- Hardcoded positions without boundary checks

LAYOUT BEST PRACTICES:
1. Embed positioning helper functions directly in your scene
2. Use zone-based positioning for consistency (get_zone_position)
3. Apply mathematical arrangements for aesthetic appeal
4. Use arrange_in_circle() and arrange_in_grid() for multiple objects
5. Implement responsive layouts based on content amount
6. Validate all positions are within frame boundaries (-6.5 to 6.5, -3.5 to 3.5)
7. Use relative positioning with next_to() for related objects
8. Group similar objects and arrange them systematically with VGroup().arrange()
9. Use embedded SVG elements for complex educational visuals
10. Always include SVG fallbacks for robustness
"""

    def generate_scene_code(
        self, 
        scene_info: SceneInfo, 
        video_structure: VideoStructure,
        previous_context: Optional[str] = None
    ) -> CodingState:
        """
        Generate Manim code for a specific scene.
        
        Args:
            scene_info: Detailed scene information
            video_structure: Overall video structure for consistency
            previous_context: Context from previous scenes if needed
            
        Returns:
            CodingState with complete Manim code and metadata
        """
        print(f"💻 Coding Agent: Generating code for Scene {scene_info.scene_number}: {scene_info.title}")
        
        system_prompt = f"""You are a Manim Expert specializing in creating robust, error-free animation code with enhanced positioning capabilities, text visibility, and SVG art generation.

🚨 CRITICAL: EVERY SCENE MUST START WITH THIS EXACT TEMPLATE:

```python
from manim import *
import numpy as np
import random
from math import cos, sin, sqrt, atan2, pi as PI

class SceneName(Scene):
    def __init__(self):
        super().__init__()
        self.color_index = 0
    
    def get_zone_position(self, zone_name):
        zones = {{
            "title": [0, 3, 0],
            "subtitle": [0, 2, 0], 
            "main_content": [0, 0, 0],
            "bottom": [0, -2.5, 0],
            "top_left": [-3, 2, 0],
            "top_right": [3, 2, 0],
            "bottom_left": [-3, -2, 0],
            "bottom_right": [3, -2, 0]
        }}
        return zones.get(zone_name, [0, 0, 0])
    
    def get_contrasting_color(self):
        # ONLY VERIFIED MANIM COLORS - NO CYAN!
        safe_colors = [WHITE, YELLOW, ORANGE, LIGHT_PINK, TEAL, GOLD]
        color = safe_colors[self.color_index % len(safe_colors)]
        self.color_index += 1
        return color
    
    def create_svg_element(self, svg_string, **kwargs):
        \"\"\"Create SVG element from embedded SVG string\"\"\"
        try:
            # Write SVG to temporary string and create SVGMobject
            import tempfile
            import os
            with tempfile.NamedTemporaryFile(mode='w', suffix='.svg', delete=False) as f:
                f.write(svg_string)
                temp_path = f.name
            
            svg_obj = SVGMobject(temp_path, **kwargs)
            os.unlink(temp_path)  # Clean up temp file
            return svg_obj
        except:
            # Fallback to simple shapes if SVG fails
            return Circle(radius=0.5, color=WHITE)
    
    def construct(self):
        # Your scene content here
        pass
```

🚨 SVG GENERATION REQUIREMENTS:
**WHEN TO USE SVG:**
- Complex visual elements (molecules, diagrams, icons, illustrations)
- Detailed scientific/mathematical diagrams
- Custom shapes that are hard to create with basic Manim objects
- Artistic elements that enhance educational value
- Logos, symbols, or specialized notation

**SVG EMBEDDING RULES - ABSOLUTELY CRITICAL:**
1. **ALWAYS embed the complete SVG string directly in your code**
2. **NEVER reference external SVG files - THIS WILL CAUSE FATAL ERRORS**
3. **FORBIDDEN: SVGMobject('plant.svg'), SVGMobject("molecule.svg"), any .svg file references**
4. **REQUIRED: Use the create_svg_element() helper function provided above**
5. **Include proper SVG headers and closing tags**
6. **Keep SVG complexity reasonable for rendering**

**SVG TEMPLATE TO FOLLOW:**
```python
# Example of properly embedded SVG
dna_helix_svg = '''<svg viewBox="0 0 200 300" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <pattern id="dnaPattern" patternUnits="userSpaceOnUse" width="20" height="40">
            <circle cx="5" cy="10" r="3" fill="#FF6B6B"/>
            <circle cx="15" cy="30" r="3" fill="#4ECDC4"/>
        </pattern>
    </defs>
    <path d="M 50 50 Q 100 75 50 100 Q 0 125 50 150 Q 100 175 50 200" 
          stroke="url(#dnaPattern)" stroke-width="4" fill="none"/>
    <path d="M 150 50 Q 100 75 150 100 Q 200 125 150 150 Q 100 175 150 200" 
          stroke="url(#dnaPattern)" stroke-width="4" fill="none"/>
</svg>'''

# Use it in scene
dna_helix = self.create_svg_element(dna_helix_svg)
dna_helix.scale(0.8).move_to(self.get_zone_position("main_content"))
```

**SVG BEST PRACTICES:**
- Use relative coordinates with viewBox for scalability
- Include colors that work well on dark backgrounds
- Keep paths and shapes reasonably simple
- Add descriptive comments for complex SVG elements
- Test that SVG renders correctly in Manim context
- Use gradients and patterns for visual appeal
- Ensure SVG elements are educational, not just decorative

**SVG FALLBACK STRATEGY:**
Always include a fallback in create_svg_element() that creates simple shapes if SVG fails:
```python
def create_svg_element(self, svg_string, **kwargs):
    try:
        # SVG creation code here
        return svg_obj
    except:
        # Return appropriate fallback shape
        return Circle(radius=0.5, color=WHITE)  # or Rectangle, Polygon, etc.
```

🚨 VERIFIED SAFE COLORS ONLY (NEVER USE CYAN, HOT_PINK, LIGHT_GREEN, BROWN):
✅ SAFE: WHITE, YELLOW, ORANGE, LIGHT_PINK, TEAL, GOLD, RED, GREEN, BLUE, PURPLE, PINK, MAROON
❌ FORBIDDEN: CYAN, HOT_PINK, LIGHT_GREEN, BROWN, any colors with underscores except LIGHT_PINK

🚨 POSITIONING RULES:
- ALWAYS use: obj.move_to(self.get_zone_position("zone_name"))
- NEVER use: obj.move_to(self.get_zone_position("zone_name")[0]) 
- The function returns coordinates directly, not a list to index

{self.manim_knowledge}
"""

        # Prepare context information
        context_info = ""
        if previous_context:
            context_info = f"\nContext from previous scenes: {previous_context}"
        if scene_info.context_from_previous:
            context_info += f"\nRequired context: {scene_info.context_from_previous}"

        user_prompt = f"""
SCENE SPECIFICATION:
Scene: {scene_info.scene_number} - {scene_info.scene_name}
Title: {scene_info.title}
Description: {scene_info.description}
Voice-over: {scene_info.voice_over_text}
Duration: {scene_info.duration_seconds} seconds
Key Elements: {', '.join(scene_info.key_visual_elements)}

VIDEO THEME:
Theme Color: {video_structure.theme_color}
Visual Style: {video_structure.visual_style}

{context_info}

TASK:
Generate complete, standalone Manim code that:
1. Creates an educational visualization for this scene
2. Uses ONLY the current Manim API (no deprecated methods)
3. Uses systematic positioning to avoid overlaps
4. Includes smooth animations and proper timing
5. Uses Text() objects for all text (no LaTeX dependencies)
6. Uses only built-in shapes and colors
7. Runs without external dependencies
8. **CRITICALLY: Use embedded SVG elements when the scene requires complex visual elements like:**
   - Scientific diagrams (molecules, cell structures, anatomical parts)
   - Mathematical visualizations (graphs, geometric constructions, formulas)
   - Technical illustrations (circuits, mechanical parts, flow charts)
   - Educational icons and symbols
   - Complex artistic elements that enhance learning
   
   **SVG USAGE GUIDELINES:**
   - Always embed the complete SVG string in your code using the provided create_svg_element() method
   - Never reference external files
   - Include appropriate fallbacks for each SVG element
   - Ensure SVG colors work well on dark backgrounds
   - Scale and position SVG elements using standard Manim methods

Focus on clarity, educational value, and visual appeal while ensuring the code will definitely render successfully. When appropriate, create beautiful, embedded SVG illustrations that significantly enhance the educational experience.
"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        result = self.structured_llm.invoke(messages)
        result.scene_info = scene_info
        
        # Post-process the code to fix common issues
        result.manim_code = self._post_process_code(result.manim_code)
        
        # Extract and track element positions
        result.element_positions = self.layout_manager.extract_positions_from_code(result.manim_code)
        
        print(f"✅ Coding Agent: Generated {len(result.manim_code.splitlines())} lines of code")
        return result
    
    def generate_all_scenes(
        self, 
        planning_state: PlanningState
    ) -> List[CodingState]:
        """
        Generate code for all scenes in the video plan.
        
        Args:
            planning_state: Complete planning state with all scenes
            
        Returns:
            List of CodingState objects for each scene
        """
        coding_results = []
        previous_context = None
        
        for scene in planning_state.scenes:
            # Generate code for this scene
            coding_result = self.generate_scene_code(
                scene_info=scene,
                video_structure=planning_state.video_structure,
                previous_context=previous_context
            )
            
            coding_results.append(coding_result)
            
            # Update context for next scene
            if scene.context_for_next:
                previous_context = scene.context_for_next
        
        return coding_results
    
    def fix_scene_code(
        self,
        original_coding_result: CodingState,
        error_context: Dict[str, Any],
        simplify_if_final: bool = False
    ) -> CodingState:
        """
        Fix problematic Manim code based on render errors.
        
        Args:
            original_coding_result: The original coding result that failed
            error_context: Context about the error including error messages
            simplify_if_final: Whether this is the final attempt (should simplify)
            
        Returns:
            CodingState with corrected code
        """
        error_message = error_context.get('error_message', 'Unknown error')
        attempt_number = error_context.get('attempt_number', 1)
        is_final = error_context.get('is_final_attempt', False)
        
        # Categorize the error for targeted fixes
        error_category = self._categorize_error(error_message)
        fix_strategy = self._get_fix_strategy(error_category, is_final)
        
        system_prompt = f"""You are a Manim Debugging Expert specializing in fixing rendering errors.

{self.manim_knowledge}

ERROR ANALYSIS:
Error Category: {error_category}
Fix Strategy: {fix_strategy}

COMMON ERROR FIXES:

1. LaTeX/Tex Errors:
   - Replace Tex() with Text()
   - Remove mathematical symbols unless essential
   - Use simple text formatting

2. API Errors:
   - ShowCreation → Create
   - Code(code=...) → Don't use Code class at all, use Text instead
   - Missing imports → Add 'from manim import *'

3. Positioning Errors:
   - Move objects to safe positions within frame
   - Use .move_to(ORIGIN) for center positioning
   - Scale down large objects

4. Missing Dependencies:
   - Remove SVGMobject, ImageMobject references
   - Use only built-in shapes
   - Replace external assets with simple shapes

5. Animation Errors:
   - Use basic animations: Write, Create, FadeIn, FadeOut
   - Add proper wait times
   - Simplify complex animation sequences

DEBUGGING APPROACH:
1. Identify the exact error line and cause
2. Apply the targeted fix for that error type
3. Ensure all remaining code uses current API
4. Verify positioning stays within bounds
5. Test that no external dependencies remain

{fix_strategy}"""

        user_prompt = f"""
DEBUGGING TASK:
Attempt: {attempt_number}
Error Type: {error_category}

ORIGINAL SCENE:
Title: {original_coding_result.scene_info.title}
Description: {original_coding_result.scene_info.description}
Voice-over: {original_coding_result.scene_info.voice_over_text}

ERROR MESSAGE:
{error_message}

FAILING CODE:
```python
{original_coding_result.manim_code}
```

TASK: Fix the specific error and return corrected code that will render successfully.
Maintain the educational purpose while ensuring robust, error-free execution.
"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        result = self.structured_llm.invoke(messages)
        result.scene_info = original_coding_result.scene_info
        
        # Add debugging notes
        result.notes = [
            f"Fixed error: {error_category}",
            f"Strategy applied: {fix_strategy}",
            f"Attempt: {attempt_number}"
        ]
        
        print(f"  🔧 Generated fixed code ({len(result.manim_code.splitlines())} lines)")
        return result
    
    def _post_process_code(self, code: str) -> str:
        """Automatically fix common color and positioning issues in generated code."""
        # Fix color constants that don't exist in Manim's global namespace
        color_fixes = {
            'CYAN': 'TEAL',
            'HOT_PINK': 'LIGHT_PINK', 
            'LIGHT_GREEN': 'GREEN',
            'color=CYAN': 'color=TEAL',
            'color=HOT_PINK': 'color=LIGHT_PINK',
            'color=LIGHT_GREEN': 'color=GREEN',
            'CYAN,': 'TEAL,',
            'HOT_PINK,': 'LIGHT_PINK,',
            'LIGHT_GREEN,': 'GREEN,'
        }
        
        for bad_color, safe_color in color_fixes.items():
            code = code.replace(bad_color, safe_color)
        
        # Fix positioning issues - incorrect list indexing
        positioning_fixes = {
            'get_zone_position("title")[0]': 'get_zone_position("title")',
            'get_zone_position("subtitle")[0]': 'get_zone_position("subtitle")',
            'get_zone_position("main_content")[0]': 'get_zone_position("main_content")',
            'get_zone_position("bottom")[0]': 'get_zone_position("bottom")',
            'get_zone_position("top_left")[0]': 'get_zone_position("top_left")',
            'get_zone_position("top_right")[0]': 'get_zone_position("top_right")',
            'get_zone_position("bottom_left")[0]': 'get_zone_position("bottom_left")',
            'get_zone_position("bottom_right")[0]': 'get_zone_position("bottom_right")',
            # Fix similar patterns with any zone name
        }
        
        for bad_pos, safe_pos in positioning_fixes.items():
            code = code.replace(bad_pos, safe_pos)
        
        # Fix generic positioning pattern with regex-like replacement
        import re
        # Pattern: get_zone_position("anything")[0] -> get_zone_position("anything")
        code = re.sub(r'get_zone_position\("([^"]+)"\)\[0\]', r'get_zone_position("\1")', code)
        # Pattern: get_zone_position("anything")[1] -> get_zone_position("anything") 
        code = re.sub(r'get_zone_position\("([^"]+)"\)\[1\]', r'get_zone_position("\1")', code)
        
        # Ensure proper imports are always present
        if 'from manim import *' not in code:
            code = 'from manim import *\n' + code
        if 'import numpy as np' not in code:
            code = code.replace('from manim import *', 'from manim import *\nimport numpy as np')
        if 'import random' not in code:
            code = code.replace('import numpy as np', 'import numpy as np\nimport random')
        if 'from math import' not in code:
            code = code.replace('import random', 'import random\nfrom math import cos, sin, sqrt, atan2, pi as PI')
        
        return code

    def _categorize_error(self, error_message: str) -> str:
        """Categorize error for targeted fixing."""
        error_lower = error_message.lower()
        
        # Critical API errors first
        if 'always' in error_lower and 'not defined' in error_lower:
            return "always_updater_error"
        if 'showcreation' in error_lower:
            return "deprecated_animation"
        if 'code' in error_lower and 'unexpected keyword' in error_lower:
            return "code_api_error"
            
        # Import errors
        if any(missing in error_lower for missing in ['random', 'numpy', 'cos', 'sin', 'pi']) and 'not defined' in error_lower:
            return "missing_import_error"
        if 'np' in error_lower and 'not defined' in error_lower:
            return "missing_import_error"
            
        # Color errors
        if 'color' in error_lower and ('not found' in error_lower or 'invalid' in error_lower):
            return "color_error"
            
        # Scene naming errors
        if 'scene' in error_lower and 'not found' in error_lower:
            return "scene_naming_error"
            
        # LaTeX errors  
        if 'latex' in error_lower or 'tex' in error_lower:
            return "latex_error"
            
        # Asset errors
        if 'svgmobject' in error_lower or 'could not find' in error_lower or 'osError' in error_lower:
            return "missing_asset"
        
        # SVG external file errors
        if any(svg_ref in error_lower for svg_ref in ['svgmobject(\'', 'svgmobject("', '.svg']):
            return "external_svg_error"
            
        # Positioning errors
        if 'position' in error_lower or 'move_to' in error_lower:
            return "positioning_error"
        if 'broadcast' in error_lower and 'shapes' in error_lower:
            return "positioning_error"
        if 'concatenate' in error_lower and ('list' in error_lower or 'array' in error_lower):
            return "positioning_error"
            
        # Complex animation errors
        if 'transform' in error_lower or 'animation' in error_lower:
            return "complex_animation_error"
            
        # Camera animation errors
        if 'camera' in error_lower and 'animate' in error_lower:
            return "camera_animation_error"
        if 'camera' in error_lower and 'frame' in error_lower:
            return "camera_animation_error"
            
        return "unknown_error"
    
    def _get_fix_strategy(self, error_category: str, is_final: bool) -> str:
        """Get targeted fix strategy based on error category."""
        strategies = {
            "always_updater_error": """
CRITICAL FIX NEEDED: Always() and updater functions DO NOT EXIST in current Manim!

REMOVE ALL:
- Always() - DOES NOT EXIST
- lambda functions with Always()
- Any continuous animation attempts

REPLACE WITH:
- Simple static animations: Write(), Create(), FadeIn()
- Use self.wait() for timing
- NO continuous or updater animations

EXAMPLE FIX:
❌ BAD: waving_animation = Always(lambda: character.rotate(0.1))
✅ GOOD: self.play(Create(character))

Generate simple, static scene with basic animations only.
""",
            
            "missing_import_error": """
CRITICAL FIX: Add comprehensive imports at the top of the file.

ALWAYS include this complete import block:
```python
from manim import *
import numpy as np
import random
from math import cos, sin, sqrt, atan2, pi as PI
```

Common missing items:
- random (for random.choice, random.uniform, etc.)
- numpy as np (for np.random, np.array, etc.)
- math functions (cos, sin for circular arrangements)
- PI constant for angle calculations

The imports MUST be the very first lines after the class definition.
""",
            
            "color_error": """
CRITICAL FIX: Replace string colors with Manim color constants.

❌ WRONG: color="cyan", color="white", color="yellow"
✅ CORRECT: color=CYAN, color=WHITE, color=YELLOW

FIND AND REPLACE ALL STRING COLORS:
- "red" → RED
- "green" → GREEN  
- "blue" → BLUE
- "yellow" → YELLOW
- "orange" → ORANGE
- "purple" → PURPLE
- "pink" → PINK
- "white" → WHITE
- "black" → BLACK
- "cyan" → CYAN
- "magenta" → MAGENTA

For text visibility on dark background, prefer: WHITE, YELLOW, CYAN, ORANGE
""",
            
            "scene_naming_error": """
CRITICAL: Scene class name MUST EXACTLY match scene_info.scene_name

If looking for scene 'Worksheets' but code has 'WorksheetsScene':
❌ BAD: class WorksheetsScene(Scene):
✅ GOOD: class Worksheets(Scene):

The class name must be EXACTLY what's in scene_info.scene_name with NO variations.
""",
            
            "latex_error": """
REPLACE ALL Tex() and MathTex() with Text():
❌ BAD: Tex("x + y = z")
✅ GOOD: Text("x + y = z")

Use simple Text() objects only - no LaTeX processing.
""",
            
            "deprecated_animation": """
UPDATE DEPRECATED ANIMATIONS:
- ShowCreation() → Create()
- ShowIncreasingSubsets() → succession animations
- GrowFromCenter() → Create()
""",
            
            "missing_asset": """
REMOVE all external file references:
- No SVGMobject()
- No ImageMobject()
- Use built-in shapes only: Circle(), Square(), Rectangle()
""",
            
            "external_svg_error": """
CRITICAL SVG FIX: Remove ALL external SVG file references!

❌ FORBIDDEN: SVGMobject('plant.svg'), SVGMobject("molecule.svg"), SVGMobject('any_file.svg')
✅ REQUIRED: Always embed SVG content as strings using self.create_svg_element()

CORRECT APPROACH:
```python
# Embed SVG content directly
molecule_svg = '''<svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg">
    <circle cx="100" cy="100" r="20" fill="#FF0000"/>
    <circle cx="150" cy="100" r="15" fill="#0000FF"/>
</svg>'''

# Use the helper function
molecule = self.create_svg_element(molecule_svg)
molecule.scale(0.8).move_to(ORIGIN)
```

NEVER reference external files - this causes fatal "file not found" errors!
""",
            
            "positioning_error": """
CRITICAL POSITIONING FIX: Fix positioning and array issues!

COMMON POSITIONING PROBLEMS:
1. ❌ get_zone_position() returns wrong data type
2. ❌ Array shape mismatches in move_to()  
3. ❌ Type concatenation errors with positions

✅ SAFE POSITIONING SOLUTIONS:
1. Use numpy arrays for positions:
   position = np.array(self.get_zone_position("main_content"))
   
2. Convert lists to arrays explicitly:
   zone_pos = np.array([0, 0, 0])  # Always use numpy arrays
   
3. Use standard Manim positions:
   - ORIGIN (center)
   - UP, DOWN, LEFT, RIGHT  
   - UP + LEFT, DOWN + RIGHT (combinations)
   
4. Safe positioning pattern:
   ```python
   def get_zone_position(self, zone_name):
       zones = {
           "title": np.array([0, 3, 0]),
           "main_content": np.array([0, 0, 0]),
           "bottom": np.array([0, -2.5, 0])
       }
       return zones.get(zone_name, np.array([0, 0, 0]))
   ```

FRAME BOUNDARIES: Keep x ∈ [-7, 7], y ∈ [-4, 4] for safety!
""",
            
            "complex_animation_error": """
SIMPLIFY ANIMATIONS:
- Remove complex transformations
- Use basic: Write(), Create(), FadeIn(), FadeOut()
- Add wait() between animations
- Keep scene simple and reliable
""",
            
            "camera_animation_error": """
CRITICAL CAMERA FIX: Remove ALL camera animation methods!

❌ FORBIDDEN CAMERA ANIMATIONS:
- self.camera.animate.move_to(...)
- self.camera.animate.scale(...)  
- self.camera.frame.animate.move_to(...)
- camera.animate (any camera animation)

✅ SOLUTIONS:
1. Remove camera animations entirely - they're not necessary for most scenes
2. Use object animations instead: object.animate.move_to(...)
3. Use simple scene transitions: FadeIn(), FadeOut()

EXAMPLE FIXES:
❌ BAD: self.play(self.camera.animate.move_to(diagram))
✅ GOOD: self.play(diagram.animate.move_to(ORIGIN))

❌ BAD: self.play(self.camera.animate.scale(1.2))  
✅ GOOD: self.play(FadeOut(background), FadeIn(zoomed_content))

Camera animations are deprecated - use object animations instead!
"""
        }
        
        if is_final:
            return """
FINAL ATTEMPT - ULTRA SIMPLE FALLBACK:

Create the simplest possible scene:
```python
from manim import *

class {scene_name}(Scene):
    def construct(self):
        self.camera.background_color = "#1e1e1e"
        
        title = Text("{title}", font_size=36, color=WHITE)
        title.to_edge(UP)
        
        content = Text("Educational Content", font_size=24, color=BLUE)
        content.move_to(ORIGIN)
        
        self.play(Write(title))
        self.wait(1)
        self.play(FadeIn(content))
        self.wait(2)
```

NO complex animations, NO external references, NO advanced features.
"""
        
        return strategies.get(error_category, """
GENERIC ERROR FIX:
1. Simplify the scene - remove complex elements
2. Use only basic shapes and Text()
3. Use simple animations: Write(), Create(), FadeIn()
4. Add required imports if missing
5. Check scene class name matches exactly
6. Remove any Always() or updater functions
""")


class LayoutManager:
    """
    Advanced layout management system for precise Manim positioning.
    Provides systematic, collision-aware, and mathematically precise positioning
    with enhanced text visibility and bounds checking.
    """
    
    def __init__(self):
        # Frame boundaries (Manim default: 14.22 x 8 units)
        self.frame_width = 14.22
        self.frame_height = 8
        self.safe_margin = 0.5  # Safety margin from edges
        
        # Define layout zones with precise coordinates
        self.zones = {
            # Primary zones
            "title": [0, 3.2, 0],
            "subtitle": [0, 2.4, 0], 
            "main_content": [0, 0, 0],
            "bottom_info": [0, -3.2, 0],
            
            # Horizontal zones
            "left_panel": [-4.5, 0, 0],
            "right_panel": [4.5, 0, 0],
            "far_left": [-6, 0, 0],
            "far_right": [6, 0, 0],
            
            # Grid positions (3x3)
            "top_left": [-3, 2, 0],
            "top_center": [0, 2, 0],
            "top_right": [3, 2, 0],
            "center_left": [-3, 0, 0],
            "center_right": [3, 0, 0],
            "bottom_left": [-3, -2, 0],
            "bottom_center": [0, -2, 0],
            "bottom_right": [3, -2, 0],
            
            # Mathematical positions
            "golden_ratio_left": [-2.618, 0, 0],  # φ ratio
            "golden_ratio_right": [2.618, 0, 0],
            "fibonacci_top": [0, 1.618, 0],
            "fibonacci_bottom": [0, -1.618, 0],
        }
        
        # Alternative positions for each zone when primary is occupied
        self.zone_alternatives = {
            "title": ["top_center", "fibonacci_top", "top_left", "top_right"],
            "subtitle": ["top_center", "center_left", "center_right", "fibonacci_top"],
            "main_content": ["center_left", "center_right", "top_center", "bottom_center"],
            "bottom_info": ["bottom_center", "fibonacci_bottom", "bottom_left", "bottom_right"],
            "left_panel": ["center_left", "top_left", "bottom_left", "far_left"],
            "right_panel": ["center_right", "top_right", "bottom_right", "far_right"],
        }
        
        self.occupied_positions = []  # Track used positions for collision detection
        self.zone_usage_count = {}  # Track how many times each zone has been used
        
        # Color contrast management
        self.background_color = "#1e1e1e"  # Dark background
        self.light_colors = ["#FFFFFF", "#F0F0F0", "#FFFF00", "#00FFFF", "#FF69B4", "#98FB98"]
        self.dark_colors = ["#000000", "#333333", "#8B0000", "#000080", "#006400", "#4B0082"]
        
    def get_contrasting_color(self, background_is_dark: bool = True) -> str:
        """Get a color that contrasts well with the background."""
        if background_is_dark:
            # Use light colors on dark background
            return self.light_colors[len(self.occupied_positions) % len(self.light_colors)]
        else:
            # Use dark colors on light background
            return self.dark_colors[len(self.occupied_positions) % len(self.dark_colors)]
    
    def get_safe_position(self, zone_name: str, object_width: float = 1, object_height: float = 1):
        """
        Get a position that's guaranteed to be within frame boundaries and avoids collisions.
        If the primary zone is occupied, automatically suggests an alternative.
        """
        # Check if primary zone is available
        if zone_name in self.zones:
            primary_pos = self.zones[zone_name].copy()
            
            # Check for collisions
            if not self._has_collision(primary_pos, object_width, object_height):
                # Zone is free, use it
                self._increment_zone_usage(zone_name)
                return self._ensure_within_bounds(primary_pos, object_width, object_height)
        
        # Primary zone is occupied or invalid, find alternative
        alternative_pos = self._find_alternative_position(zone_name, object_width, object_height)
        return self._ensure_within_bounds(alternative_pos, object_width, object_height)
    
    def _has_collision(self, position, width: float, height: float, min_distance: float = 1.2) -> bool:
        """Check if a position would collide with existing elements."""
        for occupied in self.occupied_positions:
            distance = sqrt((position[0] - occupied['position'][0])**2 + (position[1] - occupied['position'][1])**2)
            if distance < min_distance:
                return True
        return False
    
    def _find_alternative_position(self, zone_name: str, width: float, height: float):
        """Find an alternative position when the primary zone is occupied."""
        # Try predefined alternatives for this zone
        if zone_name in self.zone_alternatives:
            for alt_zone in self.zone_alternatives[zone_name]:
                if alt_zone in self.zones:
                    alt_pos = self.zones[alt_zone].copy()
                    if not self._has_collision(alt_pos, width, height):
                        self._increment_zone_usage(alt_zone)
                        return alt_pos
        
        # If no alternatives work, create a dynamic offset position
        base_pos = self.zones.get(zone_name, [0, 0, 0]).copy()
        return self._create_offset_position(base_pos, width, height)
    
    def _create_offset_position(self, base_pos, width: float, height: float):
        """Create a new position offset from the base to avoid collisions."""
        # Try different offset directions
        offsets = [
            [1.5, 0, 0],    # Right
            [-1.5, 0, 0],   # Left
            [0, 1.2, 0],    # Up
            [0, -1.2, 0],   # Down
            [1.2, 1.2, 0],  # Upper right
            [-1.2, 1.2, 0], # Upper left
            [1.2, -1.2, 0], # Lower right
            [-1.2, -1.2, 0] # Lower left
        ]
        
        for offset in offsets:
            new_pos = [base_pos[0] + offset[0], base_pos[1] + offset[1], base_pos[2]]
            if not self._has_collision(new_pos, width, height):
                return new_pos
        
        # If all else fails, use a random safe position
        return [0, 0, 0]  # Fallback to center
    
    def _ensure_within_bounds(self, position, width: float, height: float):
        """Ensure position keeps object within frame boundaries."""
        max_x = (self.frame_width / 2) - self.safe_margin - (width / 2)
        max_y = (self.frame_height / 2) - self.safe_margin - (height / 2)
        
        position[0] = max(-max_x, min(max_x, position[0]))
        position[1] = max(-max_y, min(max_y, position[1]))
        
        return position
    
    def _increment_zone_usage(self, zone_name: str):
        """Track zone usage for analytics and positioning decisions."""
        self.zone_usage_count[zone_name] = self.zone_usage_count.get(zone_name, 0) + 1
        
    def arrange_in_circle(self, num_objects: int, radius: float = 2.5, center=None):
        """Generate positions for objects arranged in a circle."""
        if center is None:
            center = [0, 0, 0]
            
        # Adjust radius to keep objects within bounds
        max_radius = min(
            (self.frame_width / 2) - self.safe_margin - 0.5,
            (self.frame_height / 2) - self.safe_margin - 0.5
        )
        radius = min(radius, max_radius)
            
        positions = []
        for i in range(num_objects):
            angle = 2 * PI * i / num_objects
            x = center[0] + radius * cos(angle)
            y = center[1] + radius * sin(angle)
            
            # Ensure each position is within bounds
            pos = self._ensure_within_bounds([x, y, 0], 1.0, 1.0)
            positions.append(pos)
        return positions
        
    def arrange_in_grid(self, num_objects: int, max_cols: int = 3, spacing: float = 1.5):
        """Generate grid positions for multiple objects with bounds checking."""
        rows = (num_objects + max_cols - 1) // max_cols
        cols = min(num_objects, max_cols)
        
        # Adjust spacing to keep grid within bounds
        max_width = self.frame_width - (2 * self.safe_margin)
        max_height = self.frame_height - (2 * self.safe_margin)
        
        if cols > 1:
            max_spacing_x = max_width / (cols - 1)
            spacing = min(spacing, max_spacing_x)
        
        if rows > 1:
            max_spacing_y = max_height / (rows - 1)
            spacing = min(spacing, max_spacing_y)
        
        positions = []
        start_x = -(cols - 1) * spacing / 2
        start_y = (rows - 1) * spacing / 2
        
        for i in range(num_objects):
            row = i // max_cols
            col = i % max_cols
            x = start_x + col * spacing
            y = start_y - row * spacing
            
            # Ensure position is within bounds
            pos = self._ensure_within_bounds([x, y, 0], 1.0, 1.0)
            positions.append(pos)
            
        return positions
        
    def get_relative_position(self, anchor_pos, direction: str, distance: float = 1.5):
        """Get position relative to an anchor point with bounds checking."""
        directions = {
            "above": [0, distance, 0],
            "below": [0, -distance, 0],
            "left": [-distance, 0, 0],
            "right": [distance, 0, 0],
            "upper_left": [-distance * 0.7, distance * 0.7, 0],
            "upper_right": [distance * 0.7, distance * 0.7, 0],
            "lower_left": [-distance * 0.7, -distance * 0.7, 0],
            "lower_right": [distance * 0.7, -distance * 0.7, 0],
        }
        
        offset = directions.get(direction, [0, 0, 0])
        new_pos = [anchor_pos[0] + offset[0], anchor_pos[1] + offset[1], anchor_pos[2] + offset[2]]
        
        # Ensure within bounds and no collisions
        new_pos = self._ensure_within_bounds(new_pos, 1.0, 1.0)
        if self._has_collision(new_pos, 1.0, 1.0):
            new_pos = self._create_offset_position(anchor_pos, 1.0, 1.0)
        
        return new_pos
        
    def avoid_collision(self, desired_pos, min_distance: float = 1.0):
        """Adjust position to avoid collision with existing objects."""
        if not self._has_collision(desired_pos, 1.0, 1.0, min_distance):
            return desired_pos
        
        return self._create_offset_position(desired_pos, 1.0, 1.0)
        
    def register_position(self, position, width: float = 1.0, height: float = 1.0):
        """Register a position as occupied with size information."""
        self.occupied_positions.append({
            'position': position.copy(),
            'width': width,
            'height': height
        })
        
    def clear_positions(self):
        """Clear all registered positions and reset usage tracking."""
        self.occupied_positions = []
        self.zone_usage_count = {}

    def extract_positions_from_code(self, code: str) -> List[ElementPosition]:
        """Extract element positions from generated code with enhanced parsing."""
        positions = []
        lines = code.split('\n')
        
        current_element = None
        current_position = None
        
        for line in lines:
            line = line.strip()
            
            # Detect element creation
            if '=' in line and any(obj in line for obj in ['Text(', 'Circle(', 'Rectangle(', 'Square(']):
                current_element = line.split('=')[0].strip()
            
            # Detect positioning calls
            elif current_element:
                if 'get_zone_position(' in line:
                    # Extract zone name from get_zone_position("zone_name")
                    start = line.find('"') + 1
                    end = line.find('"', start)
                    if start > 0 and end > start:
                        zone_name = line[start:end]
                        if zone_name in self.zones:
                            current_position = self.zones[zone_name]
                
                elif 'move_to(' in line or 'to_edge(' in line:
                    if current_position:
                        position = ElementPosition(
                            element_name=current_element,
                            x_position=current_position[0],
                            y_position=current_position[1],
                            width=1.0,
                            height=1.0
                        )
                        positions.append(position)
                        
                        # Register this position as occupied
                        self.register_position(current_position)
                        
                        current_element = None
                        current_position = None
        
        return positions
        
    def get_positioning_summary(self) -> str:
        """Get a summary of current positioning state for debugging."""
        summary = f"Positioning Summary:\n"
        summary += f"- Occupied positions: {len(self.occupied_positions)}\n"
        summary += f"- Zone usage: {self.zone_usage_count}\n"
        summary += f"- Available zones: {list(self.zones.keys())}\n"
        return summary


# Factory function for easy agent creation
def create_agents(config: AgentConfig) -> Dict[str, BaseAgent]:
    """
    Create all agents with the given configuration.
    
    Args:
        config: Agent configuration
        
    Returns:
        Dictionary of agent instances
    """
    return {
        "research": ResearchAgent(config),
        "planning": PlanningAgent(config),
        "coding": CodingAgent(config)
    }