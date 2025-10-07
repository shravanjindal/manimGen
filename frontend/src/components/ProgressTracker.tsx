import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Search, 
  Lightbulb, 
  Code, 
  Video, 
  Layers, 
  CheckCircle,
  Clock,
  Zap,
  Loader2
} from 'lucide-react';
import { PipelineStatus } from '../types/api';
import { Card } from './ui/Card';
import { ProgressRing } from './ui/ProgressRing';
import { StatusBadge } from './ui/StatusBadge';

interface ProgressTrackerProps {
  status: PipelineStatus;
  onComplete?: (hash: string) => void;
}

const stageIcons = {
  pending: Clock,
  researching: Search,
  planning: Lightbulb,
  coding: Code,
  rendering: Video,
  composing: Layers,
  completed: CheckCircle,
  failed: CheckCircle,
};

const stageDescriptions = {
  pending: "Preparing to start animation generation...",
  researching: "Gathering information and research about your topic...",
  planning: "Creating a structured plan for your animation...",
  coding: "Generating Manim code for each scene...",
  rendering: "Rendering individual scenes into video files...",
  composing: "Combining scenes into the final animation...",
  completed: "Your animation is ready!",
  failed: "Animation generation encountered an error.",
};

export function ProgressTracker({ status, onComplete }: ProgressTrackerProps) {
  const stages = ['researching', 'planning', 'coding', 'rendering', 'composing'];
  const currentStageIndex = stages.indexOf(status.status);
  const Icon = stageIcons[status.status as keyof typeof stageIcons] || Clock;

  // Show completion state when status is completed OR progress is 100% and thread is not alive
  const isCompleting = status.status === 'completed' || (status.progress >= 100 && !status.thread_alive);
  
  // Track if we've already called onComplete to prevent duplicates
  const hasCalledCompleteRef = React.useRef(false);

  // Handle completion redirect - only call once when truly completed
  React.useEffect(() => {
    console.log('📊 [ProgressTracker] Status effect triggered:', {
      status: status.status,
      progress: status.progress,
      thread_alive: status.thread_alive,
      query_hash: status.query_hash,
      onComplete: !!onComplete,
      hasCalledComplete: hasCalledCompleteRef.current,
      isCompleting
    });
    
    // Only trigger completion if:
    // 1. Status is explicitly 'completed' OR (progress is 100% AND thread is not alive)
    // 2. We have an onComplete callback
    // 3. We haven't already called it
    if (isCompleting && onComplete && !hasCalledCompleteRef.current) {
      console.log('🎉 [ProgressTracker] Completion detected! Setting timer...');
      hasCalledCompleteRef.current = true;
      
      const timer = setTimeout(() => {
        console.log('🚀 [ProgressTracker] Timer fired, calling onComplete with hash:', status.query_hash);
        try {
          onComplete(status.query_hash);
          console.log('✅ [ProgressTracker] onComplete called successfully');
        } catch (err) {
          console.error('❌ [ProgressTracker] Error calling onComplete:', err);
        }
      }, 1500); // 1.5 second delay for better UX
      
      return () => {
        console.log('🧹 [ProgressTracker] Cleaning up timer');
        clearTimeout(timer);
      };
    }
  }, [status.status, status.progress, status.thread_alive, status.query_hash, onComplete, isCompleting]);

  // Reset the completion flag when starting a new generation
  React.useEffect(() => {
    if (status.progress < 100 || status.thread_alive) {
      hasCalledCompleteRef.current = false;
    }
  }, [status.progress, status.thread_alive]);

  // Debug progress changes
  React.useEffect(() => {
    console.log('📊 [ProgressTracker] Progress updated:', {
      progress: status.progress,
      isCompleting,
      status: status.status,
      thread_alive: status.thread_alive
    });
  }, [status.progress, isCompleting, status.status, status.thread_alive]);

  return (
    <Card className="p-6" glowing>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="space-y-6"
      >
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Generation Progress
            </h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              {status.query}
            </p>
          </div>
          <StatusBadge status={isCompleting ? 'completed' : status.status} />
        </div>

        {/* Progress Ring and Current Stage */}
        <div className="flex items-center space-x-6">
          <ProgressRing
            progress={status.progress}
            size={100}
            strokeWidth={6}
            color={isCompleting ? "#22c55e" : "#06B6D4"}
          />
          
          <div className="flex-1 space-y-2">
            <div className="flex items-center space-x-3">
              <motion.div
                animate={{ 
                  rotate: !isCompleting && status.thread_alive ? 360 : 0,
                  scale: isCompleting ? [1, 1.1, 1] : 1
                }}
                transition={{ 
                  rotate: {
                    duration: !isCompleting && status.thread_alive ? 2 : 0, 
                    repeat: !isCompleting && status.thread_alive ? Infinity : 0,
                    ease: 'linear'
                  },
                  scale: {
                    duration: 0.8,
                    repeat: isCompleting ? Infinity : 0,
                    repeatType: 'reverse'
                  }
                }}
                className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                  isCompleting 
                    ? 'bg-success-100 dark:bg-success-900/30' 
                    : 'bg-primary-100 dark:bg-primary-900/30'
                }`}
              >
                {isCompleting ? (
                  <CheckCircle className="w-5 h-5 text-success-600 dark:text-success-400" />
                ) : (
                  <Icon className="w-5 h-5 text-primary-600 dark:text-primary-400" />
                )}
              </motion.div>
              <div>
                <h4 className="font-medium text-gray-900 dark:text-white capitalize">
                  {isCompleting ? 'Completed' : status.stage.replace('_', ' ')}
                </h4>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  {isCompleting 
                    ? 'Preparing results for viewing...' 
                    : stageDescriptions[status.status as keyof typeof stageDescriptions]
                  }
                </p>
              </div>
            </div>
            
            <div className="bg-gray-100 dark:bg-gray-800 rounded-lg p-3">
              <p className="text-sm text-gray-700 dark:text-gray-300">
                {isCompleting ? 'Animation generation completed! Redirecting to preview...' : status.last_update}
              </p>
            </div>
          </div>
        </div>

        {/* Completion Banner */}
        {isCompleting && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-gradient-to-r from-success-50 to-primary-50 dark:from-success-950/30 dark:to-primary-950/30 border border-success-200 dark:border-success-800 rounded-xl p-6"
          >
            <div className="flex items-center space-x-4">
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}
                className="w-12 h-12 bg-success-100 dark:bg-success-900/30 rounded-full flex items-center justify-center"
              >
                <Loader2 className="w-6 h-6 text-success-600 dark:text-success-400" />
              </motion.div>
              <div className="flex-1">
                <h4 className="text-lg font-semibold text-success-700 dark:text-success-300 mb-1">
                  Generation Complete!
                </h4>
                <p className="text-success-600 dark:text-success-400">
                  Your animation has been successfully generated. Redirecting to preview...
                </p>
              </div>
              <div className="text-right">
                <div className="text-2xl font-bold text-success-600 dark:text-success-400">
                  100%
                </div>
                <div className="text-xs text-success-500 dark:text-success-500">
                  Complete
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* Stage Timeline */}
        <div className="space-y-4">
          <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Pipeline Stages
          </h4>
          
          <div className="relative">
            {/* Timeline line */}
            <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gray-200 dark:bg-gray-700" />
            
            <div className="space-y-4">
              {stages.map((stage, index) => {
                const StageIcon = stageIcons[stage as keyof typeof stageIcons];
                const isCompleted = index < currentStageIndex || isCompleting;
                const isCurrent = index === currentStageIndex && !isCompleting;
                
                return (
                  <motion.div
                    key={stage}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="relative flex items-center space-x-4"
                  >
                    {/* Stage indicator */}
                    <motion.div
                      className={`relative z-10 w-8 h-8 rounded-full flex items-center justify-center ${
                        isCompleted
                          ? 'bg-success-500 text-white'
                          : isCurrent
                          ? 'bg-primary-500 text-white'
                          : 'bg-gray-200 dark:bg-gray-700 text-gray-400 dark:text-gray-500'
                      }`}
                      animate={isCurrent ? { scale: [1, 1.1, 1] } : {}}
                      transition={{ duration: 2, repeat: Infinity }}
                    >
                      {isCompleted ? (
                        <CheckCircle className="w-4 h-4" />
                      ) : (
                        <StageIcon className="w-4 h-4" />
                      )}
                    </motion.div>
                    
                    {/* Stage info */}
                    <div className="flex-1">
                      <h5 className={`text-sm font-medium capitalize ${
                        isCompleted || isCurrent
                          ? 'text-gray-900 dark:text-white'
                          : 'text-gray-500 dark:text-gray-500'
                      }`}>
                        {stage.replace('_', ' ')}
                      </h5>
                      <p className={`text-xs ${
                        isCompleted || isCurrent
                          ? 'text-gray-600 dark:text-gray-400'
                          : 'text-gray-400 dark:text-gray-600'
                      }`}>
                        {stageDescriptions[stage as keyof typeof stageDescriptions]}
                      </p>
                    </div>
                    
                    {/* Progress indicator for current stage */}
                    <AnimatePresence>
                      {isCurrent && (
                        <motion.div
                          initial={{ opacity: 0, scale: 0 }}
                          animate={{ opacity: 1, scale: 1 }}
                          exit={{ opacity: 0, scale: 0 }}
                          className="flex items-center space-x-2"
                        >
                          <motion.div
                            animate={{ rotate: 360 }}
                            transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}
                          >
                            <Zap className="w-4 h-4 text-primary-500" />
                          </motion.div>
                          <span className="text-xs text-primary-600 dark:text-primary-400 font-medium">
                            In Progress
                          </span>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </motion.div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Timing Info */}
        <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 pt-4 border-t border-gray-200 dark:border-gray-700">
          <span>Started: {new Date(status.started_at).toLocaleTimeString()}</span>
          <span>Last update: {new Date(status.updated_at).toLocaleTimeString()}</span>
        </div>

        {/* Debug Info */}
        <div className="mt-4 p-3 bg-gray-100 dark:bg-gray-800 rounded-lg text-xs font-mono">
          <div className="text-gray-600 dark:text-gray-400 space-y-1">
            <div>🔍 Debug Info:</div>
            <div>Status: {status.status}</div>
            <div>Progress: {status.progress}%</div>
            <div>Hash: {status.query_hash}</div>
            <div>Thread Alive: {status.thread_alive ? 'Yes' : 'No'}</div>
            <div>Is Completing: {isCompleting ? 'Yes' : 'No'}</div>
            <div>OnComplete Callback: {onComplete ? 'Present' : 'Missing'}</div>
            <div>Has Called Complete: {hasCalledCompleteRef.current ? 'Yes' : 'No'}</div>
          </div>
        </div>
      </motion.div>
    </Card>
  );
}