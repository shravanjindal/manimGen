import { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../services/api';
import { PipelineStatus } from '../types/api';
import toast from 'react-hot-toast';

interface UseAnimationResult {
  generateAnimation: (query: string, onComplete?: (hash: string) => void) => Promise<void>;
  status: PipelineStatus | null;
  isGenerating: boolean;
  error: string | null;
  cancelGeneration: () => Promise<void>;
}

export function useAnimation(): UseAnimationResult {
  const [status, setStatus] = useState<PipelineStatus | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [currentQueryHash, setCurrentQueryHash] = useState<string | null>(null);
  
  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const onCompleteRef = useRef<((hash: string) => void) | null>(null);
  const hasCompletedRef = useRef<boolean>(false);

  const clearPolling = useCallback(() => {
    console.log('🧹 [useAnimation] Clearing polling interval');
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
  }, []);

  const clearWebSocket = useCallback(() => {
    console.log('🧹 [useAnimation] Clearing WebSocket connection');
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  }, []);

  const handleCompletion = useCallback((queryHash: string, source: string) => {
    console.log(`✅ [useAnimation] Generation completed via ${source}!`);
    console.log('✅ [useAnimation] hasCompletedRef.current:', hasCompletedRef.current);
    console.log('✅ [useAnimation] onCompleteRef.current exists:', !!onCompleteRef.current);
    
    // Prevent multiple completion calls
    if (hasCompletedRef.current) {
      console.log('⚠️ [useAnimation] Already completed, ignoring duplicate completion');
      return;
    }
    
    hasCompletedRef.current = true;
    setIsGenerating(false);
    clearPolling();
    clearWebSocket();
    toast.success('Animation generated successfully!');
    
    // Call completion callback if provided
    if (onCompleteRef.current) {
      console.log('🚀 [useAnimation] Calling completion callback with hash:', queryHash);
      const callback = onCompleteRef.current;
      
      // Call immediately without delay for better responsiveness
      try {
        callback(queryHash);
        console.log('✅ [useAnimation] Completion callback executed successfully');
      } catch (err) {
        console.error('❌ [useAnimation] Error executing completion callback:', err);
      }
    } else {
      console.warn('⚠️ [useAnimation] No completion callback found!');
    }
  }, [clearPolling, clearWebSocket]);

  const pollStatus = useCallback(async (queryHash: string) => {
    console.log('📊 [useAnimation] Polling status for hash:', queryHash);
    try {
      const statusData = await api.getStatus(queryHash);
      if (statusData) {
        console.log('📊 [useAnimation] Status received:', {
          status: statusData.status,
          progress: statusData.progress,
          thread_alive: statusData.thread_alive
        });
        
        setStatus(statusData);
        
        if (statusData.status === 'completed' && !hasCompletedRef.current) {
          handleCompletion(queryHash, 'polling');
        } else if (statusData.status === 'failed') {
          console.error('❌ [useAnimation] Generation failed:', statusData.error);
          setError(statusData.error || 'Generation failed');
          setIsGenerating(false);
          clearPolling();
          clearWebSocket();
          toast.error('Animation generation failed');
        }
      } else {
        console.warn('⚠️ [useAnimation] No status data received');
      }
    } catch (err) {
      console.error('❌ [useAnimation] Status polling error:', err);
    }
  }, [handleCompletion, clearPolling, clearWebSocket]);

  const generateAnimation = useCallback(async (query: string, onComplete?: (hash: string) => void) => {
    console.log('🎬 [useAnimation] Starting generation for query:', query);
    console.log('🎬 [useAnimation] onComplete callback provided:', !!onComplete);
    
    if (isGenerating) {
      console.warn('⚠️ [useAnimation] Generation already in progress, ignoring request');
      return;
    }
    
    // Reset completion state
    hasCompletedRef.current = false;
    
    // Store the completion callback
    onCompleteRef.current = onComplete || null;
    console.log('💾 [useAnimation] Stored completion callback:', !!onCompleteRef.current);
    
    setIsGenerating(true);
    setStatus(null);
    setError(null);
    clearPolling();
    clearWebSocket();

    try {
      console.log('📡 [useAnimation] Calling API generateAnimation...');
      const response = await api.generateAnimation({ query });
      console.log('📡 [useAnimation] API response:', response);
      
      if (response.success && response.query_hash) {
        console.log('✅ [useAnimation] Generation started successfully with hash:', response.query_hash);
        setCurrentQueryHash(response.query_hash);
        toast.success('Animation generation started!');
        
        // Try WebSocket first, fallback to polling
        console.log('🔌 [useAnimation] Attempting WebSocket connection...');
        const ws = api.connectWebSocket(response.query_hash, (data) => {
          console.log('🔌 [useAnimation] WebSocket data received:', {
            status: data.status,
            progress: data.progress,
            thread_alive: data.thread_alive
          });
          
          setStatus(data);
          
          if (data.status === 'completed' && !hasCompletedRef.current) {
            handleCompletion(response.query_hash!, 'WebSocket');
          } else if (data.status === 'failed') {
            console.error('❌ [useAnimation] Generation failed via WebSocket:', data.error);
            setError(data.error || 'Generation failed');
            setIsGenerating(false);
            clearWebSocket();
            toast.error('Animation generation failed');
          }
        });

        if (ws) {
          console.log('✅ [useAnimation] WebSocket connection established');
          wsRef.current = ws;
        } else {
          console.log('📊 [useAnimation] WebSocket failed, falling back to polling');
          // Fallback to polling
          pollIntervalRef.current = setInterval(() => {
            pollStatus(response.query_hash!);
          }, response.progress_polling_interval ? response.progress_polling_interval * 1000 : 2000);
        }
      } else {
        throw new Error(response.message || 'Failed to start generation');
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unknown error occurred';
      console.error('❌ [useAnimation] Generation error:', message);
      setError(message);
      setIsGenerating(false);
      toast.error(message);
    }
  }, [isGenerating, clearPolling, clearWebSocket, pollStatus, handleCompletion]);

  const cancelGeneration = useCallback(async () => {
    console.log('🛑 [useAnimation] Cancelling generation for hash:', currentQueryHash);
    
    if (!currentQueryHash || !isGenerating) {
      console.warn('⚠️ [useAnimation] No active generation to cancel');
      return;
    }

    try {
      await api.cancelExecution(currentQueryHash);
      setIsGenerating(false);
      clearPolling();
      clearWebSocket();
      onCompleteRef.current = null; // Clear completion callback
      hasCompletedRef.current = false; // Reset completion state
      console.log('✅ [useAnimation] Generation cancelled successfully');
      toast.success('Generation cancelled');
    } catch (err) {
      console.error('❌ [useAnimation] Failed to cancel generation:', err);
      toast.error('Failed to cancel generation');
    }
  }, [currentQueryHash, isGenerating, clearPolling, clearWebSocket]);

  useEffect(() => {
    console.log('🔧 [useAnimation] Hook cleanup effect registered');
    return () => {
      console.log('🧹 [useAnimation] Hook cleanup running');
      clearPolling();
      clearWebSocket();
      onCompleteRef.current = null;
      hasCompletedRef.current = false;
    };
  }, [clearPolling, clearWebSocket]);

  return {
    generateAnimation,
    status,
    isGenerating,
    error,
    cancelGeneration,
  };
}