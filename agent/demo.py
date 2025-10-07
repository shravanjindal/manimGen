"""
Demo script for the Manim Animation Generator Agentic Pipeline.

This script demonstrates how to use the complete agentic workflow to generate
Manim animations from natural language queries.
"""

import os
import sys
import json
from typing import Optional

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Load from .env in current directory
    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))  # Load from agent/.env
    print("✅ Environment variables loaded from .env file")
except ImportError:
    print("⚠️  python-dotenv not installed. Install with: pip install python-dotenv")

# Add the parent directory to Python path to enable imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from agent.models import AgentConfig
    from agent.workflow import ManimAnimationWorkflow
except ImportError:
    # Fallback for direct execution
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    from models import AgentConfig
    from workflow import ManimAnimationWorkflow


def setup_environment():
    """Setup environment variables and check dependencies."""
    print("🔧 Setting up environment...")
    
    # Check for API keys
    openai_key = os.getenv("OPENAI_API_KEY")
    tavily_key = os.getenv("TAVILY_API_KEY")
    
    if not openai_key:
        print("❌ OPENAI_API_KEY environment variable not found")
        return False
    
    if not tavily_key:
        print("⚠️  TAVILY_API_KEY not found, will use DuckDuckGo for search")
    
    print("✅ Environment setup complete")
    return True


def create_demo_workflow(model_name: str = "gpt-4o-mini") -> Optional[ManimAnimationWorkflow]:
    """Create and configure the workflow for demo."""
    try:
        config = AgentConfig(
            model_name=model_name,
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            tavily_api_key=os.getenv("TAVILY_API_KEY"),
            temperature=0.7,
            max_tokens=2000
        )
        
        workflow = ManimAnimationWorkflow(config)
        workflow.compile()
        
        print(f"✅ Workflow created with model: {model_name}")
        return workflow
        
    except Exception as e:
        print(f"❌ Failed to create workflow: {e}")
        return None


def run_demo_query(workflow: ManimAnimationWorkflow, query: str):
    """Run a demo query through the complete pipeline."""
    print("\n" + "="*80)
    print(f"🎬 DEMO: {query}")
    print("="*80)
    
    try:
        # Run the workflow
        result = workflow.run(query)
        
        # Display results
        print("\n📊 RESULTS SUMMARY:")
        print("-" * 50)
        
        if result.workflow_completed:
            print("✅ Workflow Status: COMPLETED")
            print(f"⏱️  Processing Time: {result.processing_time:.1f} seconds")
            
            if result.research_state:
                print(f"🔍 Research: Found {len(result.research_state.search_results)} sources")
                print(f"📚 Complexity Level: {result.research_state.complexity_level}")
                print(f"⏰ Recommended Duration: {result.research_state.recommended_duration}")
            
            if result.planning_state:
                print(f"📋 Planning: Created {len(result.planning_state.scenes)} scenes")
                print(f"🎨 Theme: {result.planning_state.video_structure.theme_color}")
                
                # Show scene breakdown
                print("\n📝 Scene Breakdown:")
                for i, scene in enumerate(result.planning_state.scenes, 1):
                    print(f"  {i}. {scene.title} ({scene.duration_seconds}s)")
                    print(f"     {scene.description}")
            
            if result.coding_results:
                print(f"💻 Coding: Generated code for {len(result.coding_results)} scenes")
                
                # Show code statistics
                total_lines = sum(len(cr.manim_code.splitlines()) for cr in result.coding_results)
                print(f"📄 Total Code Lines: {total_lines}")
            
            if result.render_results:
                successful = sum(1 for r in result.render_results if r.success)
                print(f"🎥 Rendering: {successful}/{len(result.render_results)} scenes successful")
                
                if result.final_video_path:
                    print(f"🎬 Final Video: {result.final_video_path}")
        
        else:
            print("❌ Workflow Status: FAILED")
            print("Errors:")
            for error in result.errors:
                print(f"  • {error}")
        
        return result
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        return None


def save_results(result, output_file: str = "demo_results.json"):
    """Save demo results to a file."""
    try:
        # Convert result to dictionary for JSON serialization
        result_dict = {
            "user_query": result.user_query,
            "workflow_completed": result.workflow_completed,
            "processing_time": result.processing_time,
            "errors": result.errors,
            "final_video_path": result.final_video_path
        }
        
        # Add research data if available
        if result.research_state:
            result_dict["research"] = {
                "complexity_level": result.research_state.complexity_level,
                "recommended_duration": result.research_state.recommended_duration,
                "key_concepts": result.research_state.key_concepts,
                "summary": result.research_state.summary
            }
        
        # Add planning data if available
        if result.planning_state:
            result_dict["planning"] = {
                "total_scenes": len(result.planning_state.scenes),
                "theme_color": result.planning_state.video_structure.theme_color,
                "scenes": [
                    {
                        "title": scene.title,
                        "description": scene.description,
                        "duration": scene.duration_seconds
                    }
                    for scene in result.planning_state.scenes
                ]
            }
        
        # Save to file
        with open(output_file, 'w') as f:
            json.dump(result_dict, f, indent=2)
        
        print(f"💾 Results saved to: {output_file}")
        
    except Exception as e:
        print(f"❌ Failed to save results: {e}")


def interactive_demo():
    """Run an interactive demo where user can input queries."""
    print("\n🎯 INTERACTIVE DEMO MODE")
    print("Type your queries and see the magic happen!")
    print("Type 'quit' to exit.\n")
    
    # Setup
    if not setup_environment():
        return
    
    workflow = create_demo_workflow()
    if not workflow:
        return
    
    while True:
        try:
            query = input("\n💬 Enter your query: ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if not query:
                continue
            
            # Run the query
            result = run_demo_query(workflow, query)
            
            if result:
                save_choice = input("\n💾 Save results? (y/n): ").strip().lower()
                if save_choice in ['y', 'yes']:
                    filename = f"results_{query.replace(' ', '_')[:20]}.json"
                    save_results(result, filename)
        
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")


def run_predefined_demos():
    """Run several predefined demo queries."""
    print("\n🎯 PREDEFINED DEMOS")
    
    # Setup
    if not setup_environment():
        return
    
    workflow = create_demo_workflow()
    if not workflow:
        return
    
    # Demo queries
    demo_queries = [
        "Explain how neural networks work",
        "What is machine learning and how does it work?",
        "Explain the concept of photosynthesis",
        "How do quantum computers work?",
        "Explain the basics of cryptocurrency and blockchain"
    ]
    
    print(f"\n🚀 Running {len(demo_queries)} demo queries...")
    
    for i, query in enumerate(demo_queries, 1):
        print(f"\n{'='*60}")
        print(f"DEMO {i}/{len(demo_queries)}")
        print(f"{'='*60}")
        
        result = run_demo_query(workflow, query)
        
        if result:
            filename = f"demo_{i}_{query.replace(' ', '_')[:15]}.json"
            save_results(result, filename)
        
        # Pause between demos
        if i < len(demo_queries):
            input("\nPress Enter to continue to next demo...")


def main():
    """Main demo function."""
    print("🎬 MANIM ANIMATION GENERATOR - AGENTIC PIPELINE DEMO")
    print("="*60)
    print("This demo showcases the complete agentic workflow:")
    print("1. 🔍 Research Agent - Gathers information from the web")
    print("2. 📋 Planning Agent - Creates video structure and scenes")
    print("3. 💻 Coding Agent - Generates Manim code for each scene")
    print("4. 🎥 Rendering Engine - Renders the final animation")
    print("="*60)
    
    while True:
        print("\nChoose demo mode:")
        print("1. Interactive Demo (enter your own queries)")
        print("2. Predefined Demo Queries")
        print("3. Single Query Test")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == "1":
            interactive_demo()
        elif choice == "2":
            run_predefined_demos()
        elif choice == "3":
            single_query_test()
        elif choice == "4":
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice, please try again.")


def single_query_test():
    """Test a single query quickly."""
    if not setup_environment():
        return
    
    workflow = create_demo_workflow()
    if not workflow:
        return
    
    query = input("\n💬 Enter your query: ").strip()
    if query:
        result = run_demo_query(workflow, query)
        if result:
            save_results(result, "single_test_result.json")


if __name__ == "__main__":
    main() 