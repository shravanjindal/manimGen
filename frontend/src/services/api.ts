import { 
  GenerationRequest, 
  GenerationResponse, 
  PipelineStatus, 
  ExecutionResults, 
  RecentExecution, 
  SystemStatus, 
  HealthCheck 
} from '../types/api';

export class PipelineAPI {
  private baseURL: string;

  constructor(baseURL: string = 'http://localhost:8000') {
    this.baseURL = baseURL;
  }

  private async makeRequest<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    try {
      const response = await fetch(`${this.baseURL}${endpoint}`, {
        headers: {
          'Content-Type': 'application/json',
          ...options.headers,
        },
        ...options,
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      return await response.json();
    } catch (error) {
      console.error(`🔥 [API] Request failed for ${endpoint}:`, error);
      throw error;
    }
  }

  async generateAnimation(request: GenerationRequest): Promise<GenerationResponse> {
    console.log('🔧 [API] generateAnimation called with:', request);
    
    try {
      const response = await this.makeRequest<GenerationResponse>('/api/generate', {
        method: 'POST',
        body: JSON.stringify(request),
      });
      
      console.log('🔧 [API] Generated hash:', response.query_hash);
      console.log('🔧 [API] Started simulation:', response);
      
      return response;
    } catch (error) {
      console.error('❌ [API] generateAnimation failed:', error);
      return {
        success: false,
        message: `Failed to start generation: ${error}`,
        error: String(error)
      };
    }
  }

  async getStatus(queryHash: string): Promise<PipelineStatus | null> {
    console.log('📊 [API] getStatus called for hash:', queryHash);
    
    try {
      const response = await this.makeRequest<PipelineStatus>(`/api/status/${queryHash}`);
      console.log('📊 [API] Returning status:', response);
      return response;
    } catch (error) {
      console.error('❌ [API] getStatus failed:', error);
      return null;
    }
  }

  async getResults(queryHash: string): Promise<ExecutionResults | null> {
    console.log('📋 [API] getResults called for hash:', queryHash);
    
    try {
      const response = await this.makeRequest<ExecutionResults>(`/api/results/${queryHash}`);
      console.log('✅ [API] getResults response for', queryHash.substring(0, 8) + ':', {
        query: response.query?.substring(0, 50) + '...',
        status: response.overall_status,
        videoPath: response.final_video_path,
        videoPlan: response.video_plan,
        sceneCount: response.scenes?.length || 0,
        scenesPreview: response.scenes?.map(s => s.scene_name).slice(0, 3)
      });
      return response;
    } catch (error) {
      console.error('❌ [API] getResults failed:', error);
      return null;
    }
  }

  async getRecentExecutions(limit: number = 20): Promise<RecentExecution[]> {
    console.log('📋 [API] getRecentExecutions called with limit:', limit);
    
    try {
      const response = await this.makeRequest<{executions: RecentExecution[]}>(`/api/recent?limit=${limit}`);
      console.log('✅ [API] getRecentExecutions response:', {
        count: response.executions?.length || 0,
        executions: response.executions?.map(exec => ({
          query: exec.query?.substring(0, 50) + '...',
          hash: exec.query_hash?.substring(0, 8),
          status: exec.status
        })).slice(0, 3)
      });
      return response.executions || [];
    } catch (error) {
      console.error('❌ [API] getRecentExecutions failed:', error);
      return [];
    }
  }

  async getSystemStatus(): Promise<SystemStatus | null> {
    console.log('🔧 [API] getSystemStatus called');
    
    try {
      const response = await this.makeRequest<SystemStatus>('/api/system/status');
      return response;
    } catch (error) {
      console.error('❌ [API] getSystemStatus failed:', error);
      return null;
    }
  }

  async healthCheck(): Promise<HealthCheck | null> {
    console.log('🔧 [API] healthCheck called');
    
    try {
      const response = await this.makeRequest<HealthCheck>('/api/health');
      return response;
    } catch (error) {
      console.error('❌ [API] healthCheck failed:', error);
      return null;
    }
  }

  async cancelExecution(queryHash: string): Promise<{ success: boolean; message: string }> {
    console.log('🛑 [API] cancelExecution called for hash:', queryHash);
    
    try {
      const response = await this.makeRequest<{ success: boolean; message: string }>(`/api/cancel/${queryHash}`, {
        method: 'DELETE'
      });
      return response;
    } catch (error) {
      console.error('❌ [API] cancelExecution failed:', error);
      return {
        success: false,
        message: `Failed to cancel execution: ${error}`
      };
    }
  }

  getVideoUrl(queryHash: string): string {
    return `${this.baseURL}/api/video/${queryHash}`;
  }

  // WebSocket connection for real-time updates
  connectWebSocket(queryHash: string, onUpdate: (data: PipelineStatus) => void): WebSocket | null {
    console.log('🔌 [API] connectWebSocket called for hash:', queryHash);
    
    try {
      const wsUrl = this.baseURL.replace('http', 'ws') + `/ws/${queryHash}`;
      const websocket = new WebSocket(wsUrl);
      
      websocket.onopen = () => {
        console.log('🔌 [API] WebSocket connected');
      };
      
      websocket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          console.log('🔌 [API] WebSocket received:', data);
          onUpdate(data);
        } catch (error) {
          console.error('🔌 [API] Error parsing WebSocket message:', error);
        }
      };
      
      websocket.onerror = (error) => {
        console.error('🔌 [API] WebSocket error:', error);
      };
      
      websocket.onclose = () => {
        console.log('🔌 [API] WebSocket closed');
      };
      
      return websocket;
    } catch (error) {
      console.error('🔌 [API] Error creating WebSocket:', error);
      
      // Fallback to polling if WebSocket fails
      const pollInterval = setInterval(async () => {
        const status = await this.getStatus(queryHash);
        if (status) {
          onUpdate(status);
          
          if (status.status === 'completed' || status.status === 'failed') {
            clearInterval(pollInterval);
          }
        }
      }, 2000);

      return {
        close: () => clearInterval(pollInterval)
      } as WebSocket;
    }
  }
}

// Create and export the API instance
export const api = new PipelineAPI();