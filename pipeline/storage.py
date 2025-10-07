"""
Storage system for the Animation Pipeline using SQLite.

Provides persistent storage for pipeline states, scene progress, and caching
with automatic database setup and migration capabilities.
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path

try:
    from .models import PipelineState, SceneProgress, PipelineStatus
except ImportError:
    # Handle direct execution
    import sys
    import os
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    from pipeline.models import PipelineState, SceneProgress, PipelineStatus


class PipelineStorage:
    """SQLite-based storage for pipeline data."""
    
    def __init__(self, db_path: str = "./pipeline_data/pipeline.db"):
        """Initialize storage with database path."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()
    
    def _initialize_database(self):
        """Create database tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Main pipeline states table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pipeline_states (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query_hash TEXT UNIQUE NOT NULL,
                    query TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    status TEXT NOT NULL,
                    progress_percentage REAL DEFAULT 0.0,
                    current_stage TEXT DEFAULT 'Initializing',
                    agent_config TEXT NOT NULL,
                    search_results TEXT,
                    research_summary TEXT,
                    plan TEXT,
                    final_rendered_location TEXT,
                    output_directory TEXT,
                    error_logs TEXT,
                    metrics TEXT,
                    metadata TEXT,
                    has_partial_success BOOLEAN DEFAULT FALSE,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            
            # Scene progress table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scene_progress (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pipeline_id INTEGER NOT NULL,
                    scene_number INTEGER NOT NULL,
                    scene_name TEXT NOT NULL,
                    scene_plan TEXT,
                    scene_description TEXT,
                    scene_voiceover TEXT,
                    current_code TEXT,
                    rendered_scene_location TEXT,
                    status TEXT NOT NULL,
                    render_attempts INTEGER DEFAULT 0,
                    skip_reason TEXT,
                    started_at TEXT,
                    completed_at TEXT,
                    error_logs TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (pipeline_id) REFERENCES pipeline_states (id)
                )
            """)
            
            # Code iterations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS code_iterations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scene_id INTEGER NOT NULL,
                    iteration_number INTEGER NOT NULL,
                    generated_code TEXT NOT NULL,
                    error_message TEXT,
                    fix_attempt BOOLEAN DEFAULT FALSE,
                    success BOOLEAN NOT NULL,
                    render_time_seconds REAL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (scene_id) REFERENCES scene_progress (id)
                )
            """)
            
            # Query cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS query_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query_key TEXT UNIQUE NOT NULL,
                    cache_type TEXT NOT NULL,
                    cached_data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT
                )
            """)
            
            # Indexes for better performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_query_hash ON pipeline_states (query_hash)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_status ON pipeline_states (status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_scene_pipeline ON scene_progress (pipeline_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_cache_key ON query_cache (query_key)")
            
            conn.commit()
    
    def save_pipeline_state(self, state: PipelineState) -> int:
        """Save or update a pipeline state. Returns the database ID."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            now = datetime.now().isoformat()
            
            # Check if pipeline already exists
            cursor.execute("SELECT id FROM pipeline_states WHERE query_hash = ?", (state.query_hash,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing
                pipeline_id = existing[0]
                cursor.execute("""
                    UPDATE pipeline_states SET
                        query = ?, status = ?, progress_percentage = ?, current_stage = ?,
                        search_results = ?, research_summary = ?, plan = ?,
                        final_rendered_location = ?, output_directory = ?,
                        error_logs = ?, metrics = ?, metadata = ?,
                        has_partial_success = ?, updated_at = ?
                    WHERE id = ?
                """, (
                    state.query, state.overall_status.value, state.progress_percentage, state.current_stage,
                    json.dumps([result.dict() for result in state.search_results]),
                    state.research_summary,
                    state.plan.json() if state.plan else None,
                    state.final_rendered_location, state.output_directory,
                    json.dumps(state.error_logs),
                    state.metrics.json(),
                    json.dumps(state.metadata),
                    state.has_partial_success, now, pipeline_id
                ))
            else:
                # Insert new
                cursor.execute("""
                    INSERT INTO pipeline_states (
                        query_hash, query, timestamp, status, progress_percentage, current_stage,
                        agent_config, search_results, research_summary, plan,
                        final_rendered_location, output_directory, error_logs, metrics, metadata,
                        has_partial_success, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    state.query_hash, state.query, state.timestamp.isoformat(),
                    state.overall_status.value, state.progress_percentage, state.current_stage,
                    state.agent_config.json(),
                    json.dumps([result.dict() for result in state.search_results]),
                    state.research_summary,
                    state.plan.json() if state.plan else None,
                    state.final_rendered_location, state.output_directory,
                    json.dumps(state.error_logs),
                    state.metrics.json(),
                    json.dumps(state.metadata),
                    state.has_partial_success, now, now
                ))
                pipeline_id = cursor.lastrowid
            
            # Save scene progress
            self._save_scenes(cursor, pipeline_id, state.scenes)
            
            conn.commit()
            return pipeline_id
    
    def _save_scenes(self, cursor: sqlite3.Cursor, pipeline_id: int, scenes: List[SceneProgress]):
        """Save scene progress data."""
        for scene in scenes:
            now = datetime.now().isoformat()
            
            # Check if scene already exists
            cursor.execute("""
                SELECT id FROM scene_progress 
                WHERE pipeline_id = ? AND scene_number = ?
            """, (pipeline_id, scene.scene_number))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing scene
                scene_id = existing[0]
                cursor.execute("""
                    UPDATE scene_progress SET
                        scene_name = ?, scene_plan = ?, scene_description = ?, scene_voiceover = ?,
                        current_code = ?, rendered_scene_location = ?, status = ?,
                        render_attempts = ?, skip_reason = ?, started_at = ?, completed_at = ?,
                        error_logs = ?, updated_at = ?
                    WHERE id = ?
                """, (
                    scene.scene_name, scene.scene_plan, scene.scene_description, scene.scene_voiceover,
                    scene.current_code, scene.rendered_scene_location, scene.status.value,
                    scene.render_attempts, scene.skip_reason,
                    scene.started_at.isoformat() if scene.started_at else None,
                    scene.completed_at.isoformat() if scene.completed_at else None,
                    json.dumps(scene.error_logs), now, scene_id
                ))
            else:
                # Insert new scene
                cursor.execute("""
                    INSERT INTO scene_progress (
                        pipeline_id, scene_number, scene_name, scene_plan, scene_description, scene_voiceover,
                        current_code, rendered_scene_location, status, render_attempts, skip_reason,
                        started_at, completed_at, error_logs, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    pipeline_id, scene.scene_number, scene.scene_name, scene.scene_plan,
                    scene.scene_description, scene.scene_voiceover, scene.current_code,
                    scene.rendered_scene_location, scene.status.value, scene.render_attempts,
                    scene.skip_reason,
                    scene.started_at.isoformat() if scene.started_at else None,
                    scene.completed_at.isoformat() if scene.completed_at else None,
                    json.dumps(scene.error_logs), now, now
                ))
                scene_id = cursor.lastrowid
            
            # Save code iterations
            self._save_code_iterations(cursor, scene_id, scene.code_iterations)
    
    def _save_code_iterations(self, cursor: sqlite3.Cursor, scene_id: int, iterations: List):
        """Save code iterations for a scene."""
        # Clear existing iterations for this scene
        cursor.execute("DELETE FROM code_iterations WHERE scene_id = ?", (scene_id,))
        
        # Insert all iterations
        for iteration in iterations:
            cursor.execute("""
                INSERT INTO code_iterations (
                    scene_id, iteration_number, generated_code, error_message,
                    fix_attempt, success, render_time_seconds, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                scene_id, iteration.iteration_number, iteration.generated_code,
                iteration.error_message, iteration.fix_attempt, iteration.success,
                iteration.render_time_seconds, iteration.timestamp.isoformat()
            ))
    
    def load_pipeline_state(self, query_hash: str) -> Optional[PipelineState]:
        """Load a pipeline state by query hash."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Load main pipeline data
            cursor.execute("""
                SELECT * FROM pipeline_states WHERE query_hash = ?
            """, (query_hash,))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            # Convert row to dictionary
            columns = [desc[0] for desc in cursor.description]
            pipeline_data = dict(zip(columns, row))
            
            # Load scenes
            scenes = self._load_scenes(cursor, pipeline_data['id'])
            
            # Reconstruct pipeline state
            state = self._reconstruct_pipeline_state(pipeline_data, scenes)
            return state
    
    def _load_scenes(self, cursor: sqlite3.Cursor, pipeline_id: int) -> List[Dict[str, Any]]:
        """Load scenes for a pipeline."""
        cursor.execute("""
            SELECT * FROM scene_progress WHERE pipeline_id = ? ORDER BY scene_number
        """, (pipeline_id,))
        
        scenes_data = []
        for row in cursor.fetchall():
            columns = [desc[0] for desc in cursor.description]
            scene_data = dict(zip(columns, row))
            
            # Load code iterations for this scene
            iterations = self._load_code_iterations(cursor, scene_data['id'])
            scene_data['code_iterations'] = iterations
            
            scenes_data.append(scene_data)
        
        return scenes_data
    
    def _load_code_iterations(self, cursor: sqlite3.Cursor, scene_id: int) -> List[Dict[str, Any]]:
        """Load code iterations for a scene."""
        cursor.execute("""
            SELECT * FROM code_iterations WHERE scene_id = ? ORDER BY iteration_number
        """, (scene_id,))
        
        iterations = []
        for row in cursor.fetchall():
            columns = [desc[0] for desc in cursor.description]
            iteration_data = dict(zip(columns, row))
            iterations.append(iteration_data)
        
        return iterations
    
    def _reconstruct_pipeline_state(self, pipeline_data: Dict, scenes_data: List[Dict]) -> PipelineState:
        """Reconstruct PipelineState object from database data."""
        try:
            from .models import PipelineState, PipelineStatus
            from agent.models import AgentConfig
        except ImportError:
            # Handle direct execution
            import sys
            import os
            current_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(current_dir)
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)
            from pipeline.models import PipelineState, PipelineStatus
            from agent.models import AgentConfig
        
        # Deserialize agent_config from JSON
        agent_config_data = pipeline_data.get('agent_config')
        if agent_config_data:
            if isinstance(agent_config_data, str):
                agent_config_dict = json.loads(agent_config_data)
            else:
                agent_config_dict = agent_config_data
            agent_config = AgentConfig(**agent_config_dict)
        else:
            # Create default agent config if missing
            agent_config = AgentConfig(
                model_name="gpt-4o-mini",
                temperature=0.7,
                max_tokens=4000
            )
        
        # Create basic state object
        state = PipelineState(
            query=pipeline_data['query'],
            query_hash=pipeline_data['query_hash'],
            timestamp=datetime.fromisoformat(pipeline_data['timestamp']),
            agent_config=agent_config,
            overall_status=PipelineStatus(pipeline_data['status']),
            progress_percentage=pipeline_data['progress_percentage'],
            current_stage=pipeline_data['current_stage']
        )
        
        # Add other fields from database
        state.final_rendered_location = pipeline_data.get('final_rendered_location')
        state.output_directory = pipeline_data.get('output_directory')
        
        # Add scenes data - convert from database format to SceneProgress objects
        try:
            from .models import SceneProgress, SceneStatus, CodeIteration
        except ImportError:
            # Handle direct execution for imports
            import sys
            import os
            current_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(current_dir)
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)
            from pipeline.models import SceneProgress, SceneStatus, CodeIteration
        
        print(f"DEBUG: Processing {len(scenes_data)} scenes")
        for i, scene_data in enumerate(scenes_data):
            print(f"DEBUG: Scene {i+1} keys: {list(scene_data.keys())}")
            
            try:
                scene_progress = SceneProgress(
                    scene_number=scene_data['scene_number'],
                    scene_name=scene_data['scene_name'],
                    scene_plan=scene_data.get('scene_plan', ''),
                    scene_description=scene_data.get('scene_description', ''),
                    scene_voiceover=scene_data.get('scene_voiceover', ''),
                    status=SceneStatus(scene_data['status']),
                    rendered_scene_location=scene_data.get('rendered_scene_location'),
                    render_attempts=scene_data.get('render_attempts', 0),
                    started_at=datetime.fromisoformat(scene_data['started_at']) if scene_data.get('started_at') else None,
                    completed_at=datetime.fromisoformat(scene_data['completed_at']) if scene_data.get('completed_at') else None
                )
                
                # Add code iterations
                for iteration_data in scene_data.get('code_iterations', []):
                    iteration = CodeIteration(
                        iteration_number=iteration_data['iteration_number'],
                        generated_code=iteration_data['generated_code'],
                        error_message=iteration_data.get('error_message'),
                        fix_attempt=iteration_data.get('fix_attempt', False),
                        success=iteration_data.get('success', False),
                        render_time_seconds=iteration_data.get('render_time_seconds', 0.0),
                        timestamp=datetime.fromisoformat(iteration_data['timestamp'])
                    )
                    scene_progress.code_iterations.append(iteration)
                
                # Set current_code to the last successful iteration
                if scene_progress.code_iterations:
                    scene_progress.current_code = scene_progress.code_iterations[-1].generated_code
                
                state.scenes.append(scene_progress)
                print(f"DEBUG: Successfully added scene {i+1}")
                
            except Exception as e:
                print(f"DEBUG: Error processing scene {i+1}: {e}")
                print(f"DEBUG: Scene data: {scene_data}")
                raise
        
        print(f"DEBUG: Final state has {len(state.scenes)} scenes")
        return state
    
    def get_recent_pipelines(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent pipeline executions."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT query_hash, query, status, progress_percentage, created_at, updated_at
                FROM pipeline_states 
                ORDER BY updated_at DESC 
                LIMIT ?
            """, (limit,))
            
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def cache_data(self, key: str, data: Any, cache_type: str = "general", expires_hours: int = 24):
        """Cache data with expiration."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            now = datetime.now()
            expires_at = datetime.fromtimestamp(now.timestamp() + expires_hours * 3600).isoformat()
            
            cursor.execute("""
                INSERT OR REPLACE INTO query_cache (query_key, cache_type, cached_data, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?)
            """, (key, cache_type, json.dumps(data), now.isoformat(), expires_at))
            
            conn.commit()
    
    def get_cached_data(self, key: str, cache_type: str = "general") -> Optional[Any]:
        """Retrieve cached data if not expired."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            now = datetime.now().isoformat()
            cursor.execute("""
                SELECT cached_data FROM query_cache 
                WHERE query_key = ? AND cache_type = ? AND (expires_at IS NULL OR expires_at > ?)
            """, (key, cache_type, now))
            
            row = cursor.fetchone()
            if row:
                return json.loads(row[0])
            return None
    
    def cleanup_expired_cache(self):
        """Remove expired cache entries."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute("DELETE FROM query_cache WHERE expires_at IS NOT NULL AND expires_at <= ?", (now,))
            conn.commit()
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Count pipelines by status
            cursor.execute("SELECT status, COUNT(*) FROM pipeline_states GROUP BY status")
            status_counts = dict(cursor.fetchall())
            
            # Count total scenes
            cursor.execute("SELECT COUNT(*) FROM scene_progress")
            total_scenes = cursor.fetchone()[0]
            
            # Count cache entries
            cursor.execute("SELECT COUNT(*) FROM query_cache")
            cache_entries = cursor.fetchone()[0]
            
            # Database size
            db_size = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
            
            return {
                "pipelines_by_status": status_counts,
                "total_scenes": total_scenes,
                "cache_entries": cache_entries,
                "database_size_bytes": db_size,
                "database_path": str(self.db_path)
            }


def setup_database(db_path: str = "./pipeline_data/pipeline.db") -> bool:
    """Setup database - can be called from setup script."""
    try:
        storage = PipelineStorage(db_path)
        return True
    except Exception as e:
        print(f"Failed to setup database: {e}")
        return False 