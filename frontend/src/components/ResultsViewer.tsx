import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Play, 
  Download, 
  Clock, 
  CheckCircle2, 
  XCircle, 
  BarChart3,
  Eye,
  Code,
  FileText,
  ChevronDown,
  ChevronRight,
  ExternalLink
} from 'lucide-react';
import { ExecutionResults } from '../types/api';
import { Card } from './ui/Card';
import { Button } from './ui/Button';
import { StatusBadge } from './ui/StatusBadge';

interface ResultsViewerProps {
  results: ExecutionResults;
}

export function ResultsViewer({ results }: ResultsViewerProps) {
  const [activeTab, setActiveTab] = useState<'video' | 'scenes' | 'research' | 'metrics'>('video');
  const [expandedScenes, setExpandedScenes] = useState<Set<number>>(new Set());
  const [isVideoPlaying, setIsVideoPlaying] = useState(false);
  const [showVideoOverlay, setShowVideoOverlay] = useState(true);

  // Debug logging for ResultsViewer
  console.log('🎬 [ResultsViewer] Rendering with results:', {
    query: results.query?.substring(0, 50) + '...',
    hash: results.query_hash?.substring(0, 8),
    status: results.overall_status,
    videoPath: results.final_video_path,
    videoPlan: results.video_plan,
    sceneCount: results.scenes?.length || 0
  });

  const toggleSceneExpansion = (sceneNumber: number) => {
    setExpandedScenes(prev => {
      const newSet = new Set(prev);
      if (newSet.has(sceneNumber)) {
        newSet.delete(sceneNumber);
      } else {
        newSet.add(sceneNumber);
      }
      return newSet;
    });
  };

  const handleDownload = () => {
    if (results.final_video_path) {
      // Simulate download
      const link = document.createElement('a');
      link.href = '#';
      link.download = `animation_${results.query_hash}.mp4`;
      link.click();
      
      // Show toast notification
      import('react-hot-toast').then(({ default: toast }) => {
        toast.success('Download started! (Demo mode)');
      });
    }
  };

  const tabs = [
    { id: 'video', label: 'Final Video', icon: Play },
    { id: 'scenes', label: 'Scenes', icon: Eye },
    { id: 'research', label: 'Research', icon: FileText },
    { id: 'metrics', label: 'Analytics', icon: BarChart3 },
  ];

  return (
    <Card className="overflow-hidden">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        {/* Header */}
        <div className="p-6 border-b border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                Animation Complete!
              </h3>
              <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                {results.query}
              </p>
            </div>
            <div className="flex items-center space-x-3">
              <StatusBadge status={results.overall_status} />
              {results.final_video_path && (
                <Button
                  onClick={handleDownload}
                  icon={<Download className="w-4 h-4" />}
                  size="sm"
                >
                  Download
                </Button>
              )}
            </div>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="border-b border-gray-200 dark:border-gray-700">
          <div className="flex space-x-8 px-6">
            {tabs.map(({ id, label, icon: Icon }) => (
              <motion.button
                key={id}
                onClick={() => setActiveTab(id as any)}
                className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                  activeTab === id
                    ? 'border-primary-500 text-primary-600 dark:text-primary-400'
                    : 'border-transparent text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-300'
                }`}
                whileHover={{ y: -1 }}
              >
                <div className="flex items-center space-x-2">
                  <Icon className="w-4 h-4" />
                  <span>{label}</span>
                </div>
              </motion.button>
            ))}
          </div>
        </div>

        {/* Tab Content */}
        <div className="p-6">
          <AnimatePresence mode="wait">
            {activeTab === 'video' && (
              <motion.div
                key="video"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.3 }}
                className="space-y-4"
              >
                {results.final_video_path ? (
                  <div className="relative bg-black rounded-xl overflow-hidden group">
                    {/* Actual Video Player */}
                    <div className="aspect-video">
                      <video
                        className="w-full h-full"
                        controls
                        poster="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTYiIGhlaWdodD0iOSIgdmlld0JveD0iMCAwIDE2IDkiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSIxNiIgaGVpZ2h0PSI5IiBmaWxsPSIjMUYyOTM3Ii8+Cjxwb2x5Z29uIHBvaW50cz0iNiwzIDEwLDUuNSA2LDgiIGZpbGw9IiM2MzY2ZjEiLz4KPHN2Zz4="
                        preload="metadata"
                        onPlay={() => {
                          setIsVideoPlaying(true);
                          setShowVideoOverlay(false);
                        }}
                        onPause={() => {
                          setIsVideoPlaying(true); // Keep true after first play
                        }}
                        onEnded={() => {
                          setShowVideoOverlay(true);
                        }}
                      >
                        <source src={`/api/video/${results.query_hash}`} type="video/mp4" />
                        <div className="text-center text-white p-8">
                          <Play className="w-16 h-16 mx-auto mb-4 opacity-60" />
                          <p>Your browser doesn't support video playback.</p>
                          <a 
                            href={`/api/video/${results.query_hash}`}
                            className="text-primary-400 hover:underline"
                            download={`animation_${results.query_hash}.mp4`}
                          >
                            Download video instead
                          </a>
                        </div>
                      </video>
                    </div>
                    
                    {/* Video overlay info - only show on hover when playing */}
                    <div 
                      className={`absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/60 to-transparent p-4 transition-opacity duration-300 ${
                        showVideoOverlay || !isVideoPlaying 
                          ? 'opacity-100' 
                          : 'opacity-0 group-hover:opacity-100'
                      }`}
                    >
                      <h3 className="text-white font-semibold">{results.query}</h3>
                      <div className="flex items-center space-x-4 text-sm text-gray-300 mt-1">
                        <span>{results.scenes?.length || 0} scenes</span>
                        <span>•</span>
                        <span>{results.video_plan?.total_duration || 0}s</span>
                        <span>•</span>
                        <span>{results.video_plan?.file_size_mb || 0}MB</span>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-12 text-gray-500 dark:text-gray-400">
                    <Play className="w-12 h-12 mx-auto mb-4" />
                    <p>Video not available</p>
                  </div>
                )}

                {/* Video Info */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                    <h4 className="font-medium text-gray-900 dark:text-white">Duration</h4>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      {results.video_plan?.total_duration || 240} seconds
                    </p>
                  </div>
                  <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                    <h4 className="font-medium text-gray-900 dark:text-white">Scenes</h4>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      {results.scenes?.length || 0} scenes
                    </p>
                  </div>
                  <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                    <h4 className="font-medium text-gray-900 dark:text-white">Style</h4>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      {results.video_plan?.visual_style || 'Educational'}
                    </p>
                  </div>
                </div>
              </motion.div>
            )}

            {activeTab === 'scenes' && (
              <motion.div
                key="scenes"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.3 }}
                className="space-y-4"
              >
                {results.scenes?.map((scene) => (
                  <div
                    key={scene.scene_number}
                    className="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden"
                  >
                    <button
                      onClick={() => toggleSceneExpansion(scene.scene_number)}
                      className="w-full p-4 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-750 transition-colors flex items-center justify-between"
                    >
                      <div className="flex items-center space-x-3">
                        <span className="font-medium text-gray-900 dark:text-white">
                          Scene {scene.scene_number}: {scene.scene_name}
                        </span>
                        <StatusBadge status={scene.status} />
                      </div>
                      {expandedScenes.has(scene.scene_number) ? (
                        <ChevronDown className="w-5 h-5 text-gray-400" />
                      ) : (
                        <ChevronRight className="w-5 h-5 text-gray-400" />
                      )}
                    </button>

                    <AnimatePresence>
                      {expandedScenes.has(scene.scene_number) && (
                        <motion.div
                          initial={{ height: 0, opacity: 0 }}
                          animate={{ height: 'auto', opacity: 1 }}
                          exit={{ height: 0, opacity: 0 }}
                          transition={{ duration: 0.3 }}
                          className="border-t border-gray-200 dark:border-gray-700"
                        >
                          <div className="p-4 space-y-4">
                            <div>
                              <h5 className="font-medium text-gray-900 dark:text-white mb-2">
                                Description
                              </h5>
                              <p className="text-sm text-gray-600 dark:text-gray-400">
                                {scene.scene_description}
                              </p>
                            </div>

                            <div>
                              <h5 className="font-medium text-gray-900 dark:text-white mb-2">
                                Voiceover
                              </h5>
                              <p className="text-sm text-gray-600 dark:text-gray-400 italic">
                                "{scene.scene_voiceover}"
                              </p>
                            </div>

                            {scene.code_iterations && scene.code_iterations.length > 0 && (
                              <div>
                                <h5 className="font-medium text-gray-900 dark:text-white mb-2">
                                  Code Iterations ({scene.code_iterations.length})
                                </h5>
                                <div className="space-y-3">
                                  {scene.code_iterations.map((iteration, idx) => (
                                    <div
                                      key={idx}
                                      className={`rounded-lg border overflow-hidden ${
                                        iteration.success
                                          ? 'border-success-200 bg-success-50 dark:border-success-800 dark:bg-success-950/30'
                                          : 'border-error-200 bg-error-50 dark:border-error-800 dark:bg-error-950/30'
                                      }`}
                                    >
                                      {/* Iteration Header */}
                                      <div className="px-4 py-3 border-b border-inherit flex items-center justify-between">
                                        <div className="flex items-center space-x-2">
                                          <span className="text-sm font-medium">
                                            Iteration #{iteration.iteration_number}
                                          </span>
                                          {iteration.success ? (
                                            <CheckCircle2 className="w-4 h-4 text-success-500" />
                                          ) : (
                                            <XCircle className="w-4 h-4 text-error-500" />
                                          )}
                                        </div>
                                        <div className="flex items-center space-x-2">
                                          {iteration.render_time_seconds && (
                                            <span className="text-xs text-gray-500 bg-gray-200 dark:bg-gray-700 px-2 py-1 rounded">
                                              {iteration.render_time_seconds.toFixed(1)}s
                                            </span>
                                          )}
                                        </div>
                                      </div>

                                      {/* Generated Code Block */}
                                      {iteration.generated_code && iteration.generated_code.trim() && 
                                       iteration.generated_code !== "# No code available" && 
                                       iteration.generated_code !== "# Generated code" && (
                                        <div className="border-b border-inherit">
                                          <div className="px-4 py-2 bg-gray-800 dark:bg-gray-900 text-gray-300 text-xs font-medium">
                                            Generated Python Code
                                          </div>
                                          <pre className="bg-gray-900 dark:bg-gray-950 text-gray-300 p-4 text-xs overflow-x-auto">
                                            <code className="language-python">
                                              {iteration.generated_code}
                                            </code>
                                          </pre>
                                        </div>
                                      )}

                                      {/* Error Message */}
                                      {iteration.error_message && (
                                        <div className="p-4">
                                          <h6 className="text-sm font-medium text-error-700 dark:text-error-300 mb-2">
                                            Error Details:
                                          </h6>
                                          <pre className="text-xs text-error-600 dark:text-error-400 bg-error-100 dark:bg-error-950/50 p-3 rounded border overflow-x-auto whitespace-pre-wrap">
                                            {iteration.error_message}
                                          </pre>
                                        </div>
                                      )}
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                ))}
              </motion.div>
            )}

            {activeTab === 'research' && (
              <motion.div
                key="research"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.3 }}
                className="space-y-6"
              >
                {/* Research Summary */}
                {results.research_summary && results.research_summary.trim() ? (
                  <div>
                    <h4 className="font-medium text-gray-900 dark:text-white mb-3">
                      Research Summary
                    </h4>
                    <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                      <p className="text-sm text-gray-700 dark:text-gray-300">
                        {results.research_summary}
                      </p>
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <FileText className="w-12 h-12 mx-auto mb-4 text-gray-400" />
                    <h4 className="font-medium text-gray-900 dark:text-white mb-2">
                      Research Data Not Available
                    </h4>
                    <p className="text-sm text-gray-600 dark:text-gray-400 max-w-md mx-auto">
                      The research component is currently in development. In a full implementation, 
                      this would show the AI's research findings and sources used to create your animation.
                    </p>
                  </div>
                )}

                {/* Research Sources */}
                {results.research_results && results.research_results.length > 0 && (
                  <div>
                    <h4 className="font-medium text-gray-900 dark:text-white mb-3">
                      Research Sources ({results.research_results.length})
                    </h4>
                    <div className="space-y-3">
                      {results.research_results.map((source, idx) => (
                        <div
                          key={idx}
                          className="border border-gray-200 dark:border-gray-700 rounded-lg p-4"
                        >
                          <div className="flex items-start justify-between mb-2">
                            <h5 className="font-medium text-gray-900 dark:text-white">
                              <a
                                href={source.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="hover:text-primary-600 dark:hover:text-primary-400 transition-colors flex items-center space-x-1"
                              >
                                <span>{source.title}</span>
                                <ExternalLink className="w-3 h-3" />
                              </a>
                            </h5>
                            <span className="text-xs bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 px-2 py-1 rounded">
                              {Math.round(source.relevance_score * 100)}% relevance
                            </span>
                          </div>
                          <p className="text-sm text-gray-600 dark:text-gray-400 line-clamp-3">
                            {source.content}
                          </p>
                          <a
                            href={source.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs text-primary-600 dark:text-primary-400 hover:underline mt-2 inline-block"
                          >
                            Read more →
                          </a>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </motion.div>
            )}

            {activeTab === 'metrics' && (
              <motion.div
                key="metrics"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.3 }}
                className="space-y-6"
              >
                {/* Performance Metrics */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="bg-success-50 dark:bg-success-950/30 border border-success-200 dark:border-success-800 rounded-lg p-4">
                    <div className="flex items-center space-x-2 mb-2">
                      <CheckCircle2 className="w-5 h-5 text-success-500" />
                      <h4 className="font-medium text-success-700 dark:text-success-300">
                        Success Rate
                      </h4>
                    </div>
                    <p className="text-2xl font-bold text-success-600 dark:text-success-400">
                      {results.metrics.success_rate.toFixed(1)}%
                    </p>
                  </div>

                  <div className="bg-primary-50 dark:bg-primary-950/30 border border-primary-200 dark:border-primary-800 rounded-lg p-4">
                    <div className="flex items-center space-x-2 mb-2">
                      <Clock className="w-5 h-5 text-primary-500" />
                      <h4 className="font-medium text-primary-700 dark:text-primary-300">
                        Total Time
                      </h4>
                    </div>
                    <p className="text-2xl font-bold text-primary-600 dark:text-primary-400">
                      {(results.metrics.total_execution_time !== undefined && results.metrics.total_execution_time !== null) ? 
                        `${Math.round(results.metrics.total_execution_time)}s` : 'N/A'}
                    </p>
                  </div>

                  <div className="bg-accent-50 dark:bg-accent-950/30 border border-accent-200 dark:border-accent-800 rounded-lg p-4">
                    <div className="flex items-center space-x-2 mb-2">
                      <Eye className="w-5 h-5 text-accent-500" />
                      <h4 className="font-medium text-accent-700 dark:text-accent-300">
                        Scenes
                      </h4>
                    </div>
                    <p className="text-2xl font-bold text-accent-600 dark:text-accent-400">
                      {results.metrics.scenes_completed}/{results.metrics.scenes_attempted}
                    </p>
                  </div>

                  <div className="bg-warning-50 dark:bg-warning-950/30 border border-warning-200 dark:border-warning-800 rounded-lg p-4">
                    <div className="flex items-center space-x-2 mb-2">
                      <Code className="w-5 h-5 text-warning-500" />
                      <h4 className="font-medium text-warning-700 dark:text-warning-300">
                        Code Iterations
                      </h4>
                    </div>
                    <p className="text-2xl font-bold text-warning-600 dark:text-warning-400">
                      {results.scenes?.reduce((total, scene) => 
                        total + (scene.code_iterations?.length || 0), 0) || 0}
                    </p>
                  </div>
                </div>

                {/* Timing Breakdown */}
                {(results.metrics.total_execution_time !== undefined && 
                  results.metrics.total_execution_time !== null && 
                  results.metrics.total_execution_time > 0) && (
                  <div>
                    <h4 className="font-medium text-gray-900 dark:text-white mb-4">
                      Time Breakdown
                    </h4>
                    <div className="space-y-3">
                      {[
                        { label: 'Research', time: results.metrics.research_time, color: 'bg-blue-500' },
                        { label: 'Planning', time: results.metrics.planning_time, color: 'bg-yellow-500' },
                        { label: 'Coding', time: results.metrics.coding_time, color: 'bg-purple-500' },
                        { label: 'Rendering', time: results.metrics.rendering_time, color: 'bg-primary-500' },
                        { label: 'Composition', time: results.metrics.composition_time, color: 'bg-accent-500' },
                      ].filter(item => item.time && item.time > 0).map(({ label, time, color }) => {
                        const percentage = ((time! / results.metrics.total_execution_time!) * 100);
                        return (
                          <div key={label} className="flex items-center space-x-3">
                            <div className="w-24 text-sm text-gray-700 dark:text-gray-300">
                              {label}
                            </div>
                            <div className="flex-1 bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                              <motion.div
                                initial={{ width: 0 }}
                                animate={{ width: `${percentage}%` }}
                                transition={{ duration: 1, delay: 0.2 }}
                                className={`h-2 rounded-full ${color}`}
                              />
                            </div>
                            <div className="w-16 text-sm text-gray-600 dark:text-gray-400 text-right">
                              {time!.toFixed(1)}s
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </motion.div>
    </Card>
  );
}