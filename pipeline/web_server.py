"""
FastAPI Web Server for Animation Pipeline Frontend Integration.

This server provides REST API endpoints and WebSocket connections
to bridge the React frontend with our Python pipeline backend.
"""

import os
import asyncio
import json
import traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import uvicorn

from .api import PipelineAPI, create_pipeline_api
from .models import PipelineConfig


# Pydantic models for request/response
class GenerationRequest(BaseModel):
    query: str

class GenerationResponse(BaseModel):
    success: bool
    query_hash: Optional[str] = None
    message: str
    estimated_duration: Optional[str] = None
    progress_polling_interval: Optional[float] = None
    error: Optional[str] = None


class WebSocketManager:
    """Manages WebSocket connections for real-time progress updates."""
    
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, query_hash: str):
        await websocket.accept()
        if query_hash not in self.active_connections:
            self.active_connections[query_hash] = []
        self.active_connections[query_hash].append(websocket)
    
    def disconnect(self, websocket: WebSocket, query_hash: str):
        if query_hash in self.active_connections:
            self.active_connections[query_hash].remove(websocket)
            if not self.active_connections[query_hash]:
                del self.active_connections[query_hash]
    
    async def broadcast_status(self, query_hash: str, status_data: Dict[str, Any]):
        if query_hash in self.active_connections:
            connection_count = len(self.active_connections[query_hash])
            print(f"📡 [WebSocket] Broadcasting to {connection_count} connection(s) for {query_hash[:8]}")
            
            disconnected = []
            for websocket in self.active_connections[query_hash]:
                try:
                    message = json.dumps(status_data)
                    await websocket.send_text(message)
                    print(f"✅ [WebSocket] Sent update: {status_data.get('stage', 'unknown')} - {status_data.get('progress', 0):.1f}%")
                except Exception as e:
                    print(f"❌ [WebSocket] Failed to send to connection: {e}")
                    disconnected.append(websocket)
            
            # Clean up disconnected websockets
            for ws in disconnected:
                self.disconnect(ws, query_hash)
        else:
            print(f"⚠️  [WebSocket] No active connections for {query_hash[:8]}")


# Create FastAPI app
app = FastAPI(
    title="Manim Animation Pipeline API",
    description="Backend API for the Manim Animation Generator Frontend",
    version="1.0.0"
)

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
pipeline_api: Optional[PipelineAPI] = None
websocket_manager = WebSocketManager()

# Store progress updates in memory for WebSocket broadcasting
progress_store: Dict[str, Dict[str, Any]] = {}

def initialize_pipeline_api():
    """Initialize the pipeline API with environment variables."""
    global pipeline_api
    if pipeline_api is None:
        try:
            # Check environment variables first
            print("🔧 [Init] Checking environment variables...")
            openai_key = os.getenv('OPENAI_API_KEY')
            tavily_key = os.getenv('TAVILY_API_KEY')
            
            if not openai_key:
                print("⚠️ [Init] OPENAI_API_KEY not found in environment")
            else:
                print(f"✅ [Init] OPENAI_API_KEY found: ...{openai_key[-8:]}")
                
            if not tavily_key:
                print("⚠️ [Init] TAVILY_API_KEY not found in environment") 
            else:
                print(f"✅ [Init] TAVILY_API_KEY found: ...{tavily_key[-8:]}")
            
            print("🔧 [Init] Creating pipeline API...")
            pipeline_api = create_pipeline_api(
                openai_api_key=openai_key,
                tavily_api_key=tavily_key,
                storage_path="./pipeline_data",
                output_path="./outputs"
            )
            print("✅ [Init] Pipeline API created successfully")
            
        except Exception as e:
            print(f"❌ [Init] Failed to initialize pipeline API: {e}")
            print(f"❌ [Init] Traceback: {traceback.format_exc()}")
            raise

def transform_status_to_frontend(status_data: Dict[str, Any]) -> Dict[str, Any]:
    """Transform our pipeline status to match frontend expectations."""
    if not status_data:
        return {}
    
    # Map our status values to frontend expected values
    status_mapping = {
        "starting": "pending",
        "running": "researching",  # Will be updated based on stage
        "completed": "completed",
        "failed": "failed",
        "cancelled": "failed"
    }
    
    # Map stage to more specific status
    stage = status_data.get("stage", "")
    if status_data.get("status") == "running":
        if "research" in stage.lower():
            mapped_status = "researching"
        elif "plan" in stage.lower():
            mapped_status = "planning"  
        elif "cod" in stage.lower():
            mapped_status = "coding"
        elif "render" in stage.lower():
            mapped_status = "rendering"
        elif "compos" in stage.lower():
            mapped_status = "composing"
        else:
            mapped_status = "researching"
    else:
        mapped_status = status_mapping.get(status_data.get("status", "pending"), "pending")
    
    return {
        "query": status_data.get("query", ""),
        "query_hash": status_data.get("query_hash", ""),
        "status": mapped_status,
        "progress": float(status_data.get("progress", 0)),
        "stage": status_data.get("stage", ""),
        "last_update": status_data.get("last_update", ""),
        "thread_alive": status_data.get("thread_alive", False),
        "started_at": status_data.get("started_at", ""),
        "updated_at": status_data.get("updated_at", datetime.now().isoformat()),
        "error": status_data.get("error")
    }

def transform_results_to_frontend(results_data: Dict[str, Any]) -> Dict[str, Any]:
    """Transform our pipeline results to match frontend expectations."""
    print(f"🔄 [DEBUG] transform_results_to_frontend called")
    print(f"  - Input keys: {list(results_data.keys()) if results_data else 'None'}")
    
    if not results_data:
        return {}
    
    # Extract scenes from pipeline results - check both old and new format
    scenes = []
    
    # New format: check for 'scenes' key
    if "scenes" in results_data and results_data["scenes"]:
        print(f"  - Found {len(results_data['scenes'])} scenes in new format")
        for scene_data in results_data["scenes"]:
            scene = {
                "scene_number": scene_data.get("scene_number", 1),
                "scene_name": scene_data.get("scene_name", "Unknown Scene"),
                "scene_description": scene_data.get("description", scene_data.get("scene_description", "")),
                "scene_voiceover": scene_data.get("voiceover", ""),
                "status": scene_data.get("status", "unknown"),
                "rendered_video_path": scene_data.get("output_file") or scene_data.get("rendered_video_path"),
                "code_iterations": scene_data.get("code_iterations", [
                    {
                        "iteration_number": 1,
                        "success": True,
                        "generated_code": "# Generated code",
                        "error_message": None,
                        "render_time_seconds": 0
                    }
                ])
            }
            scenes.append(scene)
    
    # Legacy format: check for 'render_results'  
    elif "render_results" in results_data:
        print(f"  - Found {len(results_data['render_results'])} scenes in legacy format")
        for i, render_result in enumerate(results_data["render_results"]):
            scene = {
                "scene_number": i + 1,
                "scene_name": render_result.get("scene_name", f"Scene {i + 1}"),
                "scene_description": f"Generated scene {i + 1}",
                "scene_voiceover": "",
                "status": "completed" if render_result.get("success") else "failed",
                "rendered_video_path": render_result.get("output_path"),
                "code_iterations": [
                    {
                        "iteration_number": 1,
                        "success": render_result.get("success", False),
                        "generated_code": render_result.get("generated_code", ""),
                        "error_message": render_result.get("error_message"),
                        "render_time_seconds": render_result.get("render_time", 0)
                    }
                ]
            }
            scenes.append(scene)
    
    # Get actual video plan data instead of hardcoded values
    video_plan_data = results_data.get("plan", {}).get("video_structure") or results_data.get("video_plan", {})
    
    # Calculate actual duration from final video if available
    actual_duration = 180  # Default fallback
    final_video_path = results_data.get("final_video", {}).get("path") or results_data.get("final_video_path")
    
    if final_video_path and os.path.exists(final_video_path):
        try:
            import moviepy.editor as mp
            with mp.VideoFileClip(final_video_path) as clip:
                actual_duration = int(clip.duration)
            print(f"  - Actual video duration: {actual_duration}s")
        except Exception as e:
            print(f"  - Could not read video duration: {e}")
    
    final_video_size = 0
    if final_video_path and os.path.exists(final_video_path):
        final_video_size = os.path.getsize(final_video_path)
        print(f"  - Final video size: {final_video_size/1024/1024:.1f}MB")
    
    result = {
        "query": results_data.get("query", ""),
        "query_hash": results_data.get("query_hash", ""),
        "overall_status": results_data.get("status", "completed"),
        "final_video_path": final_video_path,
        "output_directory": results_data.get("output_directory"),
        "research_results": results_data.get("research_results", []) or results_data.get("research", {}).get("search_results", []),
        "research_summary": results_data.get("research_summary", "") or results_data.get("research", {}).get("summary", ""),
        "video_plan": {
            "theme_color": video_plan_data.get("theme_color", "BLUE"),
            "visual_style": video_plan_data.get("visual_style", "educational"), 
            "total_duration": video_plan_data.get("total_duration", actual_duration),
            "scene_count": len(scenes),
            "quality": "1080p",  # Standard quality
            "file_size_mb": round(final_video_size / (1024 * 1024), 1) if final_video_size > 0 else 0
        },
        "scenes": scenes,
        "metrics": {
            "total_execution_time": results_data.get("metrics", {}).get("total_execution_time", 0),
            "scenes_attempted": len(scenes),
            "scenes_completed": len([s for s in scenes if s["status"] == "completed"]),
            "scenes_failed": len([s for s in scenes if s["status"] == "failed"]),
            "success_rate": results_data.get("metrics", {}).get("success_rate", 0),
            "research_time": results_data.get("metrics", {}).get("research_time", 0),
            "planning_time": results_data.get("metrics", {}).get("planning_time", 0),
            "coding_time": results_data.get("metrics", {}).get("coding_time", 0),
            "rendering_time": results_data.get("metrics", {}).get("rendering_time", 0),
            "composition_time": results_data.get("metrics", {}).get("composition_time", 0)
        },
        "error_logs": results_data.get("errors", []),
        "has_partial_success": results_data.get("has_partial_success", False)
    }
    
    print(f"  - Final transform result:")
    print(f"    - Query: {result['query'][:50]}...")
    print(f"    - Video plan duration: {result['video_plan']['total_duration']}s")
    print(f"    - Video plan size: {result['video_plan']['file_size_mb']}MB")
    print(f"    - Final video path: {result['final_video_path']}")
    
    return result


# API Routes
@app.post("/api/generate")
async def generate_animation(request: GenerationRequest) -> GenerationResponse:
    """Start animation generation."""
    initialize_pipeline_api()
    
    try:
        # Generate query hash first so we can set up progress callback properly
        from pipeline.models import PipelineState
        query_hash = PipelineState.generate_query_hash(request.query)
        
        # Create progress callback that stores updates for WebSocket broadcasting
        def progress_callback(stage: str, progress: float, details: str):
            try:
                # Determine status based on progress and stage
                status = "running"
                if progress >= 100.0 and "complet" in stage.lower():
                    status = "completed"
                elif "fail" in stage.lower() or "error" in stage.lower():
                    status = "failed"
                
                progress_store[query_hash] = {
                    "query": request.query,
                    "query_hash": query_hash,
                    "stage": stage,
                    "progress": progress,
                    "last_update": details,
                    "updated_at": datetime.now().isoformat(),
                    "status": status
                }
                print(f"📡 [Progress] {query_hash[:8]}: {stage}: {progress:.1f}% - {details} [Status: {status}]")
            except Exception as e:
                print(f"❌ [Progress] Callback error: {e}")
        
        # Store initial status
        progress_store[query_hash] = {
            "query": request.query,
            "query_hash": query_hash,
            "stage": "Starting",
            "progress": 0,
            "last_update": "Animation generation starting...",
            "updated_at": datetime.now().isoformat(),
            "status": "running"
        }
        
        result = pipeline_api.start_animation_generation(
            query=request.query,
            progress_callback=progress_callback
        )
        
        print(f"🎬 [Generation] Started for query: {request.query[:50]}...")
        
        if result["success"]:
            return GenerationResponse(
                success=True,
                query_hash=result["query_hash"],
                message=result["message"],
                estimated_duration=result.get("estimated_duration"),
                progress_polling_interval=result.get("progress_polling_interval")
            )
        else:
            return GenerationResponse(
                success=False,
                message=result.get("error", "Unknown error"),
                error=result.get("error")
            )
    
    except Exception as e:
        print(f"❌ [Generation] Error: {e}")
        return GenerationResponse(
            success=False,
            message=f"Failed to start generation: {str(e)}",
            error=str(e)
        )

@app.get("/api/status/{query_hash}")
async def get_status(query_hash: str):
    """Get execution status."""
    initialize_pipeline_api()
    
    try:
        status = pipeline_api.get_execution_status(query_hash)
        if status is None:
            raise HTTPException(status_code=404, detail="Execution not found")
        
        frontend_status = transform_status_to_frontend(status)
        
        # Broadcast to WebSocket clients
        await websocket_manager.broadcast_status(query_hash, frontend_status)
        
        return frontend_status
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/results/{query_hash}")
async def get_results(query_hash: str):
    """Get execution results."""
    initialize_pipeline_api()
    
    try:
        print(f"🔍 [DEBUG] API request for results: {query_hash}")
        results = pipeline_api.get_execution_results(query_hash)
        
        if results is None:
            print(f"❌ [DEBUG] No results found for: {query_hash}")
            raise HTTPException(status_code=404, detail="Results not found")
        
        print(f"✅ [DEBUG] Raw API results for {query_hash[:8]}:")
        print(f"  - Query: {results.get('query', 'N/A')[:50]}...")
        print(f"  - Status: {results.get('status', 'N/A')}")
        print(f"  - Scenes count: {len(results.get('scenes', []))}")
        print(f"  - Final video: {results.get('final_video', {}).get('path', 'N/A')}")
        
        # Check if final video file exists
        final_video_path = results.get('final_video', {}).get('path') or results.get('final_video_path')
        if final_video_path:
            exists = os.path.exists(final_video_path)
            file_size = os.path.getsize(final_video_path) if exists else 0
            print(f"  - Video file exists: {exists}, Size: {file_size/1024/1024:.1f}MB")
        
        transformed = transform_results_to_frontend(results)
        
        print(f"🔄 [DEBUG] Transformed results for {query_hash[:8]}:")
        print(f"  - Query: {transformed.get('query', 'N/A')[:50]}...")
        print(f"  - Status: {transformed.get('overall_status', 'N/A')}")
        print(f"  - Final video path: {transformed.get('final_video_path', 'N/A')}")
        print(f"  - Video plan: {transformed.get('video_plan', {})}")
        print(f"  - Scenes: {len(transformed.get('scenes', []))}")
        
        return transformed
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ [DEBUG] Error in get_results: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/recent")
async def get_recent_executions(limit: int = 20):
    """Get recent execution history."""
    initialize_pipeline_api()
    
    try:
        print(f"🔍 [DEBUG] Recent executions requested (limit: {limit})")
        recent = pipeline_api.list_recent_executions(limit)
        
        print(f"✅ [DEBUG] Found {len(recent)} recent executions:")
        for i, execution in enumerate(recent[:3]):  # Show first 3 for debugging
            print(f"  {i+1}. Query: {execution.get('query', 'N/A')[:50]}...")
            print(f"      Hash: {execution.get('query_hash', 'N/A')}")
            print(f"      Status: {execution.get('status', 'N/A')}")
            print(f"      Started: {execution.get('started_at', 'N/A')}")
        
        # Transform each execution to frontend format
        frontend_executions = []
        for execution in recent:
            # Use the same transformation logic
            frontend_execution = {
                "query": execution.get("query", ""),
                "query_hash": execution.get("query_hash", ""),
                "status": execution.get("status", "unknown"),
                "started_at": execution.get("started_at"),
                "completed_at": execution.get("completed_at"),
                "final_video_path": execution.get("final_video_path"),
                "scene_count": execution.get("scene_count", 0),
                "success_rate": execution.get("success_rate", 0),
                "total_duration": execution.get("total_duration", 0)
            }
            frontend_executions.append(frontend_execution)
        
        print(f"🔄 [DEBUG] Transformed {len(frontend_executions)} executions for frontend")
        
        # Also fix the final_video_path for each execution by getting full results
        for execution in frontend_executions:
            try:
                if not execution.get("final_video_path"):
                    # Try to get the actual final video path from full results
                    full_results = pipeline_api.get_execution_results(execution["query_hash"])
                    if full_results and full_results.get("final_video_path"):
                        execution["final_video_path"] = full_results["final_video_path"]
                        print(f"  - Updated final_video_path for {execution['query_hash'][:8]}: {execution['final_video_path']}")
            except Exception as e:
                print(f"  - Could not update final_video_path for {execution['query_hash'][:8]}: {e}")
        
        return {"executions": frontend_executions}
    
    except Exception as e:
        print(f"❌ [DEBUG] Error in get_recent_executions: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/system/status")
async def get_system_status():
    """Get system status."""
    initialize_pipeline_api()
    
    try:
        status = pipeline_api.get_system_status()
        
        # Transform to frontend format
        return {
            "system_healthy": True,
            "active_executions": status["active_executions"],
            "total_executions_today": status.get("storage_stats", {}).get("total_pipelines", 0),
            "database_status": "healthy",
            "storage_space_mb": 1024.0,  # Placeholder
            "cache_hit_rate": 0.85,  # Placeholder
            "average_execution_time": 180.0,  # Placeholder
            "manim_available": True,
            "openai_api_available": bool(os.getenv("OPENAI_API_KEY"))
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    initialize_pipeline_api()
    
    try:
        health = pipeline_api.health_check()
        
        return {
            "status": "healthy" if health["healthy"] else "unhealthy",
            "timestamp": health["timestamp"],
            "components": {
                "database": health["checks"]["database"],
                "storage": health["checks"]["storage_writable"],
                "agents": health["checks"]["agents"],
                "renderer": health["checks"]["manim"],
                "api_keys": bool(os.getenv("OPENAI_API_KEY"))
            },
            "version": "1.0.0"
        }
    
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "components": {
                "database": False,
                "storage": False,
                "agents": False,
                "renderer": False,
                "api_keys": False
            },
            "version": "1.0.0",
            "error": str(e)
        }

@app.delete("/api/cancel/{query_hash}")
async def cancel_execution(query_hash: str):
    """Cancel execution."""
    initialize_pipeline_api()
    
    try:
        result = pipeline_api.cancel_execution(query_hash)
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/video/{query_hash}")
async def get_video(query_hash: str):
    """Serve video file."""
    initialize_pipeline_api()
    
    try:
        # Get raw results and transform to frontend format (same as /api/results endpoint)
        raw_results = pipeline_api.get_execution_results(query_hash)
        if not raw_results:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Transform to frontend format to get the proper final_video_path
        results = transform_results_to_frontend(raw_results)
        
        # Get video path from transformed results
        video_path_str = results.get("final_video_path")
        if not video_path_str:
            # Fallback: try to get from raw results structure
            video_path_str = raw_results.get("final_video", {}).get("path")
            if not video_path_str:
                raise HTTPException(status_code=404, detail="Video path not found")
        
        video_path = Path(video_path_str)
        if not video_path.exists():
            print(f"❌ [Video] File not found at: {video_path}")
            raise HTTPException(status_code=404, detail="Video file not found")
        
        print(f"✅ [Video] Serving video: {video_path}")
        return FileResponse(
            path=video_path,
            media_type="video/mp4",
            filename=f"animation_{query_hash}.mp4"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ [Video] Error serving video for {query_hash}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket endpoint
@app.websocket("/ws/{query_hash}")
async def websocket_endpoint(websocket: WebSocket, query_hash: str):
    """WebSocket endpoint for real-time progress updates."""
    await websocket_manager.connect(websocket, query_hash)
    try:
        while True:
            # Keep connection alive and wait for client messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket, query_hash)


# Background task to periodically update WebSocket clients
async def status_broadcast_task():
    """Background task to broadcast status updates to WebSocket clients."""
    while True:
        if websocket_manager.active_connections:
            initialize_pipeline_api()
            for query_hash in list(websocket_manager.active_connections.keys()):
                try:
                    # Check pipeline API first for most accurate status
                    api_status = pipeline_api.get_execution_status(query_hash)
                    frontend_status = None
                    
                    if api_status:
                        # Use API status as source of truth
                        frontend_status = transform_status_to_frontend(api_status)
                        
                        # Update progress store with latest API status if it's more complete
                        if query_hash in progress_store:
                            stored = progress_store[query_hash]
                            if (api_status.get("status") in ["completed", "failed"] and 
                                stored.get("status") == "running"):
                                # Update stored status to match pipeline completion
                                progress_store[query_hash]["status"] = api_status.get("status", "completed")
                                progress_store[query_hash]["progress"] = 100.0
                                print(f"✅ [Status Update] {query_hash[:8]} updated to {api_status.get('status')}")
                        
                        print(f"📡 [WebSocket] Broadcasting API status: {query_hash[:8]} - {api_status.get('status', 'unknown')}: {frontend_status.get('progress', 0):.1f}%")
                    elif query_hash in progress_store:
                        # Fallback to stored progress data
                        stored_progress = progress_store[query_hash]
                        frontend_status = {
                            "query": stored_progress["query"],
                            "query_hash": stored_progress["query_hash"],
                            "status": stored_progress["status"],
                            "progress": stored_progress["progress"],
                            "stage": stored_progress["stage"],
                            "last_update": stored_progress["last_update"],
                            "thread_alive": True,
                            "started_at": stored_progress.get("started_at", ""),
                            "updated_at": stored_progress["updated_at"],
                            "error": None
                        }
                        print(f"📡 [WebSocket] Broadcasting stored progress: {query_hash[:8]} - {stored_progress['stage']}: {stored_progress['progress']:.1f}%")
                    
                    # Broadcast if we have status data
                    if frontend_status:
                        await websocket_manager.broadcast_status(query_hash, frontend_status)
                        
                        # Clean up completed executions from progress store
                        if frontend_status.get("status") in ["completed", "failed"]:
                            if query_hash in progress_store:
                                del progress_store[query_hash]
                                print(f"🧹 [Cleanup] Removed completed execution: {query_hash[:8]}")
                    
                except Exception as e:
                    print(f"❌ [WebSocket] Error broadcasting status for {query_hash[:8]}: {e}")
        
        await asyncio.sleep(1)  # Update every 1 second for better responsiveness

@app.on_event("startup")
async def startup_event():
    """Start background tasks."""
    print("🚀 [Startup] Starting WebSocket status broadcast background task...")
    asyncio.create_task(status_broadcast_task())
    print("✅ [Startup] Background task created successfully")

# Serve static files (for production) - must be after API routes
# This will be configured after all API routes are defined


# Configure static file serving after all API routes are defined
def setup_static_files():
    """Setup static file serving for production frontend."""
    frontend_dist = Path("frontend/dist")
    if frontend_dist.exists():
        print("✅ Frontend build found, enabling static file serving")
        
        # Serve assets (CSS, JS, etc.)
        app.mount("/assets", StaticFiles(directory="frontend/dist/assets"), name="assets")
        
        # Serve other static files (favicon, etc.)
        static_files = StaticFiles(directory="frontend/dist", html=True)
        
        # Catch-all route for React Router (SPA)
        @app.get("/{path:path}")
        async def serve_spa(path: str):
            """Serve the React SPA for all non-API routes."""
            if path.startswith("api/") or path.startswith("ws/"):
                # Let API routes handle these
                raise HTTPException(status_code=404, detail="Not found")
            
            # For all other routes, serve the React app
            index_file = frontend_dist / "index.html"
            if index_file.exists():
                return FileResponse(index_file)
            else:
                raise HTTPException(status_code=404, detail="Frontend not built")

# Setup static files when this module is imported
setup_static_files()

def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Run the FastAPI server."""
    print("🎬 MANIM ANIMATION GENERATOR - WEB SERVER")
    print("=" * 50)
    
    # Check if we're serving static files
    frontend_dist = Path("frontend/dist")
    if frontend_dist.exists():
        print("✅ Production mode: Serving built frontend")
        print("🌐 Frontend: http://localhost:8000")
    else:
        print("⚠️  Development mode: No built frontend found")
        print("   Run 'cd frontend && npm run build' for production mode")
    
    print("🌐 Server running at: http://localhost:8000")
    print("📊 API documentation: http://localhost:8000/docs")
    print("")
    
    uvicorn.run(
        "pipeline.web_server:app",
        host=host,
        port=port,
        reload=reload,
        access_log=True
    )


if __name__ == "__main__":
    run_server(reload=True)