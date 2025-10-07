import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAnimation } from '../hooks/useAnimation';
import { api } from '../services/api';
import { Header } from '../components/Header';
import { GenerationForm } from '../components/GenerationForm';
import { ProgressTracker } from '../components/ProgressTracker';
import { RecentHistory } from '../components/RecentHistory';
import { SystemStatus } from '../components/SystemStatus';
import { HealthCheck } from '../types/api';

export function HomePage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { 
    generateAnimation, 
    status, 
    isGenerating, 
    error, 
    cancelGeneration 
  } = useAnimation();
  
  const [selectedTab, setSelectedTab] = useState<'generate' | 'history' | 'system'>('generate');
  const [systemHealth, setSystemHealth] = useState<HealthCheck | null>(null);
  const [prefilledQuery, setPrefilledQuery] = useState<string>('');

  useEffect(() => {
    console.log('🏠 [HomePage] Component mounted');
    
    // Check for prefilled query from navigation state
    if (location.state?.prefilledQuery) {
      setPrefilledQuery(location.state.prefilledQuery);
      // Clear the state to prevent it from persisting
      window.history.replaceState({}, document.title);
    }
    
    // Check system health on startup
    const checkHealth = async () => {
      const health = await api.healthCheck();
      setSystemHealth(health);
    };
    
    checkHealth();
    const interval = setInterval(checkHealth, 60000); // Check every minute
    return () => clearInterval(interval);
  }, [location.state]);

  const handleSelectExecution = (queryHash: string) => {
    console.log('📋 [HomePage] Selecting execution with hash:', queryHash);
    // Navigate to preview page
    navigate(`/preview/${queryHash}`);
  };

  const handleGenerationComplete = React.useCallback((queryHash: string) => {
    console.log('🎉 [HomePage] Generation completed! Hash:', queryHash);
    console.log('🎉 [HomePage] Navigating to preview page...');
    
    // Navigate to preview page when generation completes
    try {
      navigate(`/preview/${queryHash}`);
      console.log('✅ [HomePage] Navigation successful');
    } catch (err) {
      console.error('❌ [HomePage] Navigation failed:', err);
    }
  }, [navigate]);

  const handleGenerate = React.useCallback((query: string) => {
    console.log('🎬 [HomePage] Starting generation for query:', query);
    console.log('🎬 [HomePage] Passing completion callback to generateAnimation');
    
    // Pass the completion callback to the generateAnimation function
    generateAnimation(query, handleGenerationComplete);
  }, [generateAnimation, handleGenerationComplete]);

  // Debug status changes
  useEffect(() => {
    if (status) {
      console.log('📊 [HomePage] Status updated:', {
        status: status.status,
        progress: status.progress,
        query_hash: status.query_hash,
        thread_alive: status.thread_alive
      });
    }
  }, [status]);

  // Debug generation state changes
  useEffect(() => {
    console.log('🔄 [HomePage] Generation state changed:', { isGenerating });
  }, [isGenerating]);

  return (
    <>
      <Header systemHealth={systemHealth?.status === 'healthy'} />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Tab Navigation */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="flex space-x-1 bg-white/50 dark:bg-gray-900/50 backdrop-blur-sm rounded-2xl p-1 mb-8 w-fit mx-auto"
        >
          {[
            { id: 'generate', label: 'Generate' },
            { id: 'history', label: 'History' },
            { id: 'system', label: 'System' },
          ].map(({ id, label }) => (
            <motion.button
              key={id}
              onClick={() => setSelectedTab(id as any)}
              className={`px-6 py-3 rounded-xl font-medium text-sm transition-all duration-200 ${
                selectedTab === id
                  ? 'bg-white dark:bg-gray-800 text-primary-600 dark:text-primary-400 shadow-lg'
                  : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'
              }`}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              {label}
            </motion.button>
          ))}
        </motion.div>

        {/* Tab Content */}
        <AnimatePresence mode="wait">
          {selectedTab === 'generate' && (
            <motion.div
              key="generate"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.5 }}
              className="space-y-8"
            >
              {/* Generation Form */}
              <div className="max-w-4xl mx-auto">
                <GenerationForm
                  onGenerate={handleGenerate}
                  isGenerating={isGenerating}
                  onCancel={cancelGeneration}
                  prefilledQuery={prefilledQuery}
                />
              </div>

              {/* Progress Tracker */}
              {status && (
                <div className="max-w-4xl mx-auto">
                  <ProgressTracker 
                    status={status} 
                    onComplete={handleGenerationComplete}
                  />
                </div>
              )}

              {/* Error Display */}
              {error && (
                <motion.div
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className="max-w-4xl mx-auto bg-error-50 dark:bg-error-950/30 border border-error-200 dark:border-error-800 rounded-2xl p-6"
                >
                  <h3 className="text-lg font-semibold text-error-700 dark:text-error-300 mb-2">
                    Generation Error
                  </h3>
                  <p className="text-error-600 dark:text-error-400 mb-4">
                    {error}
                  </p>
                  <motion.button
                    onClick={() => window.location.reload()}
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    className="px-4 py-2 bg-error-500 hover:bg-error-600 text-white rounded-lg font-medium transition-colors"
                  >
                    Try Again
                  </motion.button>
                </motion.div>
              )}
            </motion.div>
          )}

          {selectedTab === 'history' && (
            <motion.div
              key="history"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.5 }}
              className="max-w-4xl mx-auto"
            >
              <RecentHistory onSelectExecution={handleSelectExecution} />
            </motion.div>
          )}

          {selectedTab === 'system' && (
            <motion.div
              key="system"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.5 }}
              className="max-w-4xl mx-auto"
            >
              <SystemStatus />
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </>
  );
}