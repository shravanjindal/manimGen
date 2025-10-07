"""
FastAPI Web Server for Animation Pipeline Frontend Integration.

This server provides REST API endpoints and WebSocket connections
to bridge the React frontend with our Python pipeline backend.
"""

import os
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import uvicorn

from pipeline.api import PipelineAPI, create_pipeline_api
from pipeline.models import PipelineConfig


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
            disconnected = []
            for websocket in self.active_connections[query_hash]:
                try:
                    await websocket.send_text(json.dumps(status_data))
                except Exception:
                    disconnected.append(websocket)
            
            # Clean up disconnected websockets
            for ws in disconnected:
                self.disconnect(ws, query_hash)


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

def initialize_pipeline_api():
    """Initialize the pipeline API with environment variables."""
    global pipeline_api
    if pipeline_api is None:
        pipeline_api = create_pipeline_api(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            tavily_api_key=os.getenv("TAVILY_API_KEY"),
            storage_path="./pipeline_data",
            output_path="./outputs"
        )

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
    if not results_data:
        return {}
    
    # Extract scenes from pipeline results
    scenes = []
    if "render_results" in results_data:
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
    
    return {
        "query": results_data.get("query", ""),
        "query_hash": results_data.get("query_hash", ""),
        "overall_status": results_data.get("status", "completed"),
        "final_video_path": results_data.get("final_video_path"),
        "output_directory": results_data.get("output_directory"),
        "research_results": results_data.get("research_results", []),
        "research_summary": results_data.get("research_summary", ""),
        "video_plan": {
            "theme_color": "BLUE",
            "visual_style": "educational", 
            "total_duration": 180,
            "scene_count": len(scenes)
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


# API Routes
@app.post("/api/generate")
async def generate_animation(request: GenerationRequest) -> GenerationResponse:
    """Start animation generation."""
    initialize_pipeline_api()
    
    try:
        # Create progress callback that broadcasts via WebSocket
        def progress_callback(stage: str, progress: float, details: str):
            status_data = {
                "stage": stage,
                "progress": progress,
                "last_update": details,
                "updated_at": datetime.now().isoformat()
            }
            # Note: We can't use async in the callback, so we'll handle WebSocket updates in the status endpoint
        
        result = pipeline_api.start_animation_generation(
            query=request.query,
            progress_callback=progress_callback
        )
        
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
        results = pipeline_api.get_execution_results(query_hash)
        if results is None:
            raise HTTPException(status_code=404, detail="Results not found")
        
        return transform_results_to_frontend(results)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/recent")
async def get_recent_executions(limit: int = 20):
    """Get recent executions."""
    initialize_pipeline_api()
    
    try:
        executions = pipeline_api.list_recent_executions(limit)
        
        # Transform to frontend format
        frontend_executions = []
        for execution in executions:
            frontend_execution = {
                "query": execution["query"],
                "query_hash": execution["query_hash"],
                "status": execution["status"],
                "started_at": execution["started_at"],
                "completed_at": execution.get("completed_at"),
                "success_rate": execution.get("progress", 0),
                "final_video_path": execution.get("final_video_path")
            }
            frontend_executions.append(frontend_execution)
        
        return frontend_executions
    
    except Exception as e:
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
        results = pipeline_api.get_execution_results(query_hash)
        if not results or not results.get("final_video_path"):
            raise HTTPException(status_code=404, detail="Video not found")
        
        video_path = Path(results["final_video_path"])
        if not video_path.exists():
            raise HTTPException(status_code=404, detail="Video file not found")
        
        return FileResponse(
            path=video_path,
            media_type="video/mp4",
            filename=f"animation_{query_hash}.mp4"
        )
    
    except HTTPException:
        raise
    except Exception as e:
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
                    status = pipeline_api.get_execution_status(query_hash)
                    if status:
                        frontend_status = transform_status_to_frontend(status)
                        await websocket_manager.broadcast_status(query_hash, frontend_status)
                except Exception as e:
                    print(f"Error broadcasting status for {query_hash}: {e}")
        
        await asyncio.sleep(2)  # Update every 2 seconds

@app.on_event("startup")
async def startup_event():
    """Start background tasks."""
    asyncio.create_task(status_broadcast_task())

# Serve static files (for production)
if Path("frontend/dist").exists():
    app.mount("/static", StaticFiles(directory="frontend/dist"), name="static")
    
    @app.get("/")
    async def serve_frontend():
        return FileResponse("frontend/dist/index.html")


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Run the FastAPI server."""
    uvicorn.run(
        "web_server:app",
        host=host,
        port=port,
        reload=reload,
        access_log=True
    )


if __name__ == "__main__":
    run_server(reload=True)