export interface PipelineStatus {
  query: string;
  query_hash: string;
  status: 'pending' | 'researching' | 'planning' | 'coding' | 'rendering' | 'composing' | 'completed' | 'failed' | 'partial_success';
  progress: number;
  stage: string;
  last_update: string;
  thread_alive: boolean;
  started_at: string;
  updated_at: string;
  error?: string;
}

export interface CodeIteration {
  iteration_number: number;
  success: boolean;
  generated_code: string;
  error_message?: string;
  render_time_seconds?: number;
}

export interface Scene {
  scene_number: number;
  scene_name: string;
  scene_description: string;
  scene_voiceover: string;
  status: 'pending' | 'generating_code' | 'fixing_code' | 'rendering' | 'completed' | 'failed' | 'skipped';
  rendered_video_path?: string;
  code_iterations: CodeIteration[];
}

export interface ResearchResult {
  title: string;
  url: string;
  content: string;
  relevance_score: number;
}

export interface VideoPlan {
  theme_color: string;
  visual_style: string;
  total_duration: number;
  scene_count: number;
  quality?: string;
  file_size_mb?: number;
}

export interface Metrics {
  total_execution_time?: number;
  scenes_attempted: number;
  scenes_completed: number;
  scenes_failed: number;
  success_rate: number;
  research_time?: number;
  planning_time?: number;
  coding_time?: number;
  rendering_time?: number;
  composition_time?: number;
}

export interface ExecutionResults {
  query: string;
  query_hash: string;
  overall_status: string;
  final_video_path?: string;
  output_directory?: string;
  research_results: ResearchResult[];
  research_summary: string;
  video_plan: VideoPlan;
  scenes: Scene[];
  metrics: Metrics;
  error_logs: string[];
  has_partial_success: boolean;
}

export interface RecentExecution {
  query: string;
  query_hash: string;
  status: string;
  started_at: string;
  completed_at?: string;
  success_rate: number;
  final_video_path?: string;
}

export interface SystemStatus {
  system_healthy: boolean;
  active_executions: number;
  total_executions_today: number;
  database_status: string;
  storage_space_mb: number;
  cache_hit_rate: number;
  average_execution_time: number;
  manim_available: boolean;
  openai_api_available: boolean;
}

export interface HealthCheck {
  status: 'healthy' | 'degraded' | 'unhealthy';
  timestamp: string;
  components: {
    database: boolean;
    storage: boolean;
    agents: boolean;
    renderer: boolean;
    api_keys: boolean;
  };
  version: string;
}

export interface GenerationRequest {
  query: string;
}

export interface GenerationResponse {
  success: boolean;
  query_hash?: string;
  message: string;
  estimated_duration?: string;
  progress_polling_interval?: number;
  error?: string;
}