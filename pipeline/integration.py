"""
Integration helpers for seamless connection with frontend systems.

Provides simplified interfaces and common integration patterns for
web applications, REST APIs, and real-time communication.
"""

import json
import time
from datetime import datetime
from typing import Dict, Any, Optional, List, Generator
from dataclasses import dataclass

from .api import PipelineAPI, create_pipeline_api
from .models import ProgressCallback


@dataclass
class WebSocketMessage:
    """Standardized WebSocket message format."""
    type: str
    data: Dict[str, Any]
    timestamp: str
    query_hash: Optional[str] = None


class ProgressStreamer:
    """Streams progress updates in various formats for frontend consumption."""
    
    def __init__(self, api: PipelineAPI):
        self.api = api
        self.active_streams: Dict[str, Dict[str, Any]] = {}
    
    def create_sse_stream(self, query_hash: str) -> Generator[str, None, None]:
        """
        Create Server-Sent Events stream for progress updates.
        
        Args:
            query_hash: Query identifier to stream
            
        Yields:
            SSE-formatted messages
        """
        while True:
            status = self.api.get_execution_status(query_hash)
            if not status:
                yield f"data: {json.dumps({'error': 'Query not found'})}\n\n"
                break
            
            # Format as SSE
            sse_data = {
                "query_hash": query_hash,
                "progress": status.get("progress", 0),
                "stage": status.get("stage", "unknown"),
                "status": status.get("status", "unknown"),
                "details": status.get("last_update", ""),
                "timestamp": datetime.now().isoformat()
            }
            
            yield f"data: {json.dumps(sse_data)}\n\n"
            
            # Stop streaming if completed
            if status.get("status") in ["completed", "failed", "cancelled"]:
                break
            
            time.sleep(2)  # Update interval
    
    def create_websocket_messages(self, query_hash: str) -> Generator[WebSocketMessage, None, None]:
        """
        Create WebSocket messages for progress updates.
        
        Args:
            query_hash: Query identifier to stream
            
        Yields:
            WebSocketMessage objects
        """
        while True:
            status = self.api.get_execution_status(query_hash)
            if not status:
                yield WebSocketMessage(
                    type="error",
                    data={"message": "Query not found"},
                    timestamp=datetime.now().isoformat(),
                    query_hash=query_hash
                )
                break
            
            # Create progress message
            yield WebSocketMessage(
                type="progress",
                data={
                    "progress": status.get("progress", 0),
                    "stage": status.get("stage", "unknown"),
                    "status": status.get("status", "unknown"),
                    "details": status.get("last_update", ""),
                    "scene_info": status.get("scene_info", {})
                },
                timestamp=datetime.now().isoformat(),
                query_hash=query_hash
            )
            
            # Send completion message
            if status.get("status") in ["completed", "failed"]:
                completion_data = {"final_status": status.get("status")}
                if status.get("status") == "completed":
                    results = self.api.get_execution_results(query_hash)
                    if results:
                        completion_data.update({
                            "final_video": results.get("final_video", {}),
                            "metrics": results.get("metrics", {}),
                            "scenes_completed": results.get("execution_summary", {}).get("scenes_completed", 0)
                        })
                
                yield WebSocketMessage(
                    type="completion",
                    data=completion_data,
                    timestamp=datetime.now().isoformat(),
                    query_hash=query_hash
                )
                break
            
            time.sleep(2)


class RESTAPIHelper:
    """Helper class for REST API integration patterns."""
    
    def __init__(self, api: PipelineAPI):
        self.api = api
    
    def create_flask_routes(self, app):
        """
        Add Flask routes for pipeline API.
        
        Args:
            app: Flask application instance
        """
        @app.route('/api/pipeline/generate', methods=['POST'])
        def generate_animation():
            try:
                from flask import request, jsonify
                data = request.get_json()
                query = data.get('query')
                config_override = data.get('config', {})
                
                if not query:
                    return jsonify({'error': 'Query is required'}), 400
                
                result = self.api.start_animation_generation(
                    query=query,
                    config_override=config_override
                )
                
                return jsonify(result)
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/pipeline/status/<query_hash>')
        def get_animation_status(query_hash):
            try:
                from flask import jsonify
                status = self.api.get_execution_status(query_hash)
                if status:
                    return jsonify(status)
                else:
                    return jsonify({'error': 'Query not found'}), 404
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/pipeline/results/<query_hash>')
        def get_animation_results(query_hash):
            try:
                from flask import jsonify
                results = self.api.get_execution_results(query_hash)
                if results:
                    return jsonify(results)
                else:
                    return jsonify({'error': 'Results not found'}), 404
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/pipeline/recent')
        def get_recent_animations():
            try:
                from flask import request, jsonify
                limit = request.args.get('limit', 20, type=int)
                recent = self.api.list_recent_executions(limit)
                return jsonify(recent)
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/pipeline/cancel/<query_hash>', methods=['POST'])
        def cancel_animation(query_hash):
            try:
                from flask import jsonify
                result = self.api.cancel_execution(query_hash)
                return jsonify(result)
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/pipeline/health')
        def health_check():
            try:
                from flask import jsonify
                health = self.api.health_check()
                status_code = 200 if health['healthy'] else 503
                return jsonify(health), status_code
            except Exception as e:
                return jsonify({'error': str(e), 'healthy': False}), 503
    
    def create_fastapi_routes(self, app):
        """
        Add FastAPI routes for pipeline API.
        
        Args:
            app: FastAPI application instance
        """
        from fastapi import HTTPException
        from pydantic import BaseModel
        
        class GenerateRequest(BaseModel):
            query: str
            config: Optional[Dict[str, Any]] = None
        
        @app.post('/api/pipeline/generate')
        async def generate_animation(request: GenerateRequest):
            try:
                result = self.api.start_animation_generation(
                    query=request.query,
                    config_override=request.config or {}
                )
                return result
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get('/api/pipeline/status/{query_hash}')
        async def get_animation_status(query_hash: str):
            status = self.api.get_execution_status(query_hash)
            if status:
                return status
            else:
                raise HTTPException(status_code=404, detail="Query not found")
        
        @app.get('/api/pipeline/results/{query_hash}')
        async def get_animation_results(query_hash: str):
            results = self.api.get_execution_results(query_hash)
            if results:
                return results
            else:
                raise HTTPException(status_code=404, detail="Results not found")


class FrontendIntegration:
    """Complete frontend integration package."""
    
    def __init__(self, config_override: Optional[Dict[str, Any]] = None):
        """Initialize with optional configuration override."""
        self.api = create_pipeline_api()
        if config_override:
            # Apply config overrides
            for key, value in config_override.items():
                if hasattr(self.api.config, key):
                    setattr(self.api.config, key, value)
        
        self.progress_streamer = ProgressStreamer(self.api)
        self.rest_helper = RESTAPIHelper(self.api)
    
    def start_generation_with_callback(
        self, 
        query: str, 
        callback_url: Optional[str] = None,
        webhook_secret: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Start generation with optional webhook callback.
        
        Args:
            query: Animation query
            callback_url: URL to POST updates to
            webhook_secret: Secret for webhook authentication
            
        Returns:
            Generation start result
        """
        # Create callback function for webhooks
        def webhook_callback(stage: str, progress: float, details: str):
            if callback_url:
                try:
                    import requests
                    import hmac
                    import hashlib
                    
                    payload = {
                        "stage": stage,
                        "progress": progress,
                        "details": details,
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    headers = {'Content-Type': 'application/json'}
                    
                    # Add HMAC signature if secret provided
                    if webhook_secret:
                        signature = hmac.new(
                            webhook_secret.encode(),
                            json.dumps(payload).encode(),
                            hashlib.sha256
                        ).hexdigest()
                        headers['X-Webhook-Signature'] = f"sha256={signature}"
                    
                    requests.post(callback_url, json=payload, headers=headers, timeout=5)
                except Exception as e:
                    print(f"Webhook callback failed: {e}")
        
        return self.api.start_animation_generation(
            query=query,
            progress_callback=webhook_callback if callback_url else None
        )
    
    def get_javascript_client(self) -> str:
        """
        Generate JavaScript client code for frontend integration.
        
        Returns:
            JavaScript code as string
        """
        js_client = '''
class AnimationPipelineClient {
    constructor(baseUrl = '/api/pipeline') {
        this.baseUrl = baseUrl;
        this.eventSource = null;
        this.websocket = null;
    }
    
    async startGeneration(query, config = {}) {
        const response = await fetch(`${this.baseUrl}/generate`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({query, config})
        });
        return response.json();
    }
    
    async getStatus(queryHash) {
        const response = await fetch(`${this.baseUrl}/status/${queryHash}`);
        return response.json();
    }
    
    async getResults(queryHash) {
        const response = await fetch(`${this.baseUrl}/results/${queryHash}`);
        return response.json();
    }
    
    async getRecentGenerations(limit = 20) {
        const response = await fetch(`${this.baseUrl}/recent?limit=${limit}`);
        return response.json();
    }
    
    async cancelGeneration(queryHash) {
        const response = await fetch(`${this.baseUrl}/cancel/${queryHash}`, {
            method: 'POST'
        });
        return response.json();
    }
    
    // Server-Sent Events for progress streaming
    streamProgress(queryHash, onProgress, onComplete, onError) {
        this.eventSource = new EventSource(`${this.baseUrl}/stream/${queryHash}`);
        
        this.eventSource.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.error) {
                onError(data.error);
                return;
            }
            
            onProgress(data);
            
            if (data.status === 'completed' || data.status === 'failed') {
                this.eventSource.close();
                onComplete(data);
            }
        };
        
        this.eventSource.onerror = (error) => {
            onError(error);
            this.eventSource.close();
        };
        
        return this.eventSource;
    }
    
    // WebSocket for real-time updates
    connectWebSocket(queryHash, onMessage, onError) {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/pipeline/${queryHash}`;
        
        this.websocket = new WebSocket(wsUrl);
        
        this.websocket.onmessage = (event) => {
            const message = JSON.parse(event.data);
            onMessage(message);
        };
        
        this.websocket.onerror = (error) => {
            onError(error);
        };
        
        this.websocket.onclose = () => {
            console.log('WebSocket connection closed');
        };
        
        return this.websocket;
    }
    
    disconnect() {
        if (this.eventSource) {
            this.eventSource.close();
        }
        if (this.websocket) {
            this.websocket.close();
        }
    }
}

// Usage example:
// const client = new AnimationPipelineClient();
// const result = await client.startGeneration("Explain photosynthesis");
// client.streamProgress(result.query_hash, 
//     (progress) => console.log(progress),
//     (final) => console.log('Complete:', final),
//     (error) => console.error('Error:', error)
// );
'''
        return js_client
    
    def get_react_hooks(self) -> str:
        """
        Generate React hooks for frontend integration.
        
        Returns:
            React hooks code as string
        """
        react_hooks = '''
import { useState, useEffect, useCallback } from 'react';

// Hook for managing animation generation
export const useAnimationGeneration = () => {
    const [isGenerating, setIsGenerating] = useState(false);
    const [progress, setProgress] = useState(0);
    const [stage, setStage] = useState('');
    const [error, setError] = useState(null);
    const [result, setResult] = useState(null);
    
    const startGeneration = useCallback(async (query, config = {}) => {
        setIsGenerating(true);
        setError(null);
        setProgress(0);
        setStage('Starting...');
        
        try {
            const response = await fetch('/api/pipeline/generate', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({query, config})
            });
            
            const data = await response.json();
            
            if (data.success) {
                return data.query_hash;
            } else {
                throw new Error(data.error);
            }
        } catch (err) {
            setError(err.message);
            setIsGenerating(false);
            return null;
        }
    }, []);
    
    const pollProgress = useCallback(async (queryHash) => {
        const interval = setInterval(async () => {
            try {
                const response = await fetch(`/api/pipeline/status/${queryHash}`);
                const status = await response.json();
                
                setProgress(status.progress || 0);
                setStage(status.stage || '');
                
                if (status.status === 'completed') {
                    const resultsResponse = await fetch(`/api/pipeline/results/${queryHash}`);
                    const results = await resultsResponse.json();
                    setResult(results);
                    setIsGenerating(false);
                    clearInterval(interval);
                } else if (status.status === 'failed') {
                    setError(status.error || 'Generation failed');
                    setIsGenerating(false);
                    clearInterval(interval);
                }
            } catch (err) {
                setError(err.message);
                setIsGenerating(false);
                clearInterval(interval);
            }
        }, 2000);
        
        return () => clearInterval(interval);
    }, []);
    
    return {
        isGenerating,
        progress,
        stage,
        error,
        result,
        startGeneration,
        pollProgress
    };
};

// Hook for listing recent generations
export const useRecentGenerations = (limit = 20) => {
    const [generations, setGenerations] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    
    useEffect(() => {
        const fetchRecent = async () => {
            try {
                const response = await fetch(`/api/pipeline/recent?limit=${limit}`);
                const data = await response.json();
                setGenerations(data);
            } catch (err) {
                setError(err.message);
            } finally {
                setLoading(false);
            }
        };
        
        fetchRecent();
    }, [limit]);
    
    return { generations, loading, error };
};

// Example component usage:
/*
function AnimationGenerator() {
    const { 
        isGenerating, 
        progress, 
        stage, 
        error, 
        result, 
        startGeneration, 
        pollProgress 
    } = useAnimationGeneration();
    
    const handleSubmit = async (query) => {
        const queryHash = await startGeneration(query);
        if (queryHash) {
            pollProgress(queryHash);
        }
    };
    
    return (
        <div>
            {isGenerating && (
                <div>
                    <div>Progress: {progress.toFixed(1)}%</div>
                    <div>Stage: {stage}</div>
                </div>
            )}
            {error && <div>Error: {error}</div>}
            {result && <div>Video: {result.final_video.path}</div>}
        </div>
    );
}
*/
'''
        return react_hooks


# Convenience function for quick setup
def setup_web_integration(
    app_type: str = "flask",
    config_override: Optional[Dict[str, Any]] = None
):
    """
    Quick setup for web application integration.
    
    Args:
        app_type: "flask" or "fastapi"
        config_override: Configuration overrides
        
    Returns:
        Configured integration instance
    """
    integration = FrontendIntegration(config_override)
    
    if app_type.lower() == "flask":
        try:
            from flask import Flask
            app = Flask(__name__)
            integration.rest_helper.create_flask_routes(app)
            return integration, app
        except ImportError:
            raise ImportError("Flask not installed. Run: pip install flask")
    
    elif app_type.lower() == "fastapi":
        try:
            from fastapi import FastAPI
            app = FastAPI()
            integration.rest_helper.create_fastapi_routes(app)
            return integration, app
        except ImportError:
            raise ImportError("FastAPI not installed. Run: pip install fastapi")
    
    else:
        raise ValueError("app_type must be 'flask' or 'fastapi'")