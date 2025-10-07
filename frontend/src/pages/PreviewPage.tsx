import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { ExecutionResults, HealthCheck } from '../types/api';
import { Header } from '../components/Header';
import { ResultsViewer } from '../components/ResultsViewer';
import { Button } from '../components/ui/Button';
import toast from 'react-hot-toast';

export function PreviewPage() {
  const { hash } = useParams<{ hash: string }>();
  const navigate = useNavigate();
  const [results, setResults] = useState<ExecutionResults | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [systemHealth, setSystemHealth] = useState<HealthCheck | null>(null);

  useEffect(() => {
    console.log('🔍 [PreviewPage] Component mounted with hash:', hash);
    
    if (!hash) {
      console.log('❌ [PreviewPage] No hash provided, redirecting to home');
      navigate('/');
      return;
    }

    loadResults();
    checkSystemHealth();
  }, [hash, navigate]);

  const loadResults = async () => {
    if (!hash) return;

    try {
      console.log('🔄 [PreviewPage] Loading results for hash:', hash);
      setLoading(true);
      setError(null);
      
      const resultsData = await api.getResults(hash);
      console.log('✅ [PreviewPage] Received results for hash', hash.substring(0, 8) + ':', {
        query: resultsData?.query?.substring(0, 50) + '...',
        status: resultsData?.overall_status,
        videoPath: resultsData?.final_video_path,
        videoPlan: resultsData?.video_plan,
        sceneCount: resultsData?.scenes?.length || 0
      });
      
      if (resultsData) {
        setResults(resultsData);
        toast.success('Results loaded successfully!');
      } else {
        console.log('❌ [PreviewPage] No results data received for hash:', hash);
        setError('Animation results not found');
        toast.error('Animation results not found');
      }
    } catch (err) {
      console.error('❌ [PreviewPage] Error loading results for hash', hash + ':', err);
      const message = err instanceof Error ? err.message : 'Failed to load results';
      setError(message);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  const checkSystemHealth = async () => {
    const health = await api.healthCheck();
    setSystemHealth(health);
  };

  const handleBackToHome = () => {
    navigate('/');
  };

  if (loading) {
    return (
      <>
        <Header systemHealth={systemHealth?.status === 'healthy'} />
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="max-w-4xl mx-auto">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white/80 dark:bg-gray-900/80 backdrop-blur-xl border border-gray-200/50 dark:border-gray-700/50 rounded-2xl p-8"
            >
              <div className="flex items-center justify-center space-x-4">
                <Loader2 className="w-8 h-8 animate-spin text-primary-500" />
                <div>
                  <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                    Loading Animation Results
                  </h2>
                  <p className="text-gray-600 dark:text-gray-400">
                    Please wait while we fetch your animation...
                  </p>
                </div>
              </div>
            </motion.div>
          </div>
        </main>
      </>
    );
  }

  if (error || !results) {
    return (
      <>
        <Header systemHealth={systemHealth?.status === 'healthy'} />
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="max-w-4xl mx-auto">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-error-50 dark:bg-error-950/30 border border-error-200 dark:border-error-800 rounded-2xl p-8 text-center"
            >
              <h2 className="text-xl font-semibold text-error-700 dark:text-error-300 mb-4">
                Animation Not Found
              </h2>
              <p className="text-error-600 dark:text-error-400 mb-6">
                {error || 'The requested animation could not be found or may have expired.'}
              </p>
              <div className="flex justify-center space-x-4">
                <Button onClick={handleBackToHome} variant="outline">
                  <ArrowLeft className="w-4 h-4 mr-2" />
                  Back to Home
                </Button>
                <Button onClick={loadResults}>
                  Try Again
                </Button>
              </div>
            </motion.div>
          </div>
        </main>
      </>
    );
  }

  return (
    <>
      <Header systemHealth={systemHealth?.status === 'healthy'} />
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Navigation */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-6"
        >
          <Button
            onClick={handleBackToHome}
            variant="ghost"
            className="mb-4"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Home
          </Button>
        </motion.div>

        {/* Results */}
        <div className="max-w-6xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <ResultsViewer results={results} />
          </motion.div>
        </div>
      </main>
    </>
  );
}