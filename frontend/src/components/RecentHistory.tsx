import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  History, 
  Play, 
  Download, 
  Trash2, 
  Search,
  Filter,
  Calendar,
  Clock
} from 'lucide-react';
import { api } from '../services/api';
import { RecentExecution } from '../types/api';
import { Card } from './ui/Card';
import { Button } from './ui/Button';
import { StatusBadge } from './ui/StatusBadge';
import toast from 'react-hot-toast';

interface RecentHistoryProps {
  onSelectExecution?: (queryHash: string) => void;
}

export function RecentHistory({ onSelectExecution }: RecentHistoryProps) {
  const [executions, setExecutions] = useState<RecentExecution[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  useEffect(() => {
    loadRecentExecutions();
  }, []);

  const loadRecentExecutions = async () => {
    try {
      console.log('📋 [RecentHistory] Loading recent executions...');
      const data = await api.getRecentExecutions(50);
      console.log('📋 [RecentHistory] Received data:', data);
      console.log('📋 [RecentHistory] Data type:', typeof data);
      console.log('📋 [RecentHistory] Is array:', Array.isArray(data));
      
      if (Array.isArray(data)) {
        setExecutions(data);
        console.log('✅ [RecentHistory] Set executions array with', data.length, 'items');
      } else {
        console.error('❌ [RecentHistory] Expected array but got:', data);
        setExecutions([]);
      }
    } catch (error) {
      console.error('❌ [RecentHistory] Failed to load recent executions:', error);
      setExecutions([]);
    } finally {
      setLoading(false);
    }
  };

  const filteredExecutions = executions.filter(execution => {
    const matchesSearch = execution.query.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || execution.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const formatDuration = (start: string, end?: string) => {
    if (!end) return 'In progress...';
    const duration = new Date(end).getTime() - new Date(start).getTime();
    return `${Math.round(duration / 1000)}s`;
  };

  const handleDownload = (queryHash: string, e: React.MouseEvent) => {
    e.stopPropagation();
    // Simulate download
    toast.success('Download started! (Demo mode)');
  };

  const handleExecutionClick = (queryHash: string) => {
    if (onSelectExecution) {
      onSelectExecution(queryHash);
    }
  };

  const handlePlayClick = (queryHash: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (onSelectExecution) {
      onSelectExecution(queryHash);
    }
  };

  if (loading) {
    return (
      <Card className="p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-1/4"></div>
          {[...Array(5)].map((_, i) => (
            <div key={i} className="space-y-2">
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4"></div>
              <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-1/2"></div>
            </div>
          ))}
        </div>
      </Card>
    );
  }

  return (
    <Card>
      <div className="p-6 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center space-x-3">
            <History className="w-5 h-5 text-primary-500" />
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Recent Generations
            </h3>
          </div>
          <Button
            onClick={loadRecentExecutions}
            variant="ghost"
            size="sm"
          >
            Refresh
          </Button>
        </div>

        {/* Search and Filter */}
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              placeholder="Search animations..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-10 w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          >
            <option value="all">All Status</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
            <option value="running">Running</option>
            <option value="pending">Pending</option>
          </select>
        </div>
      </div>

      <div className="max-h-96 overflow-y-auto">
        <AnimatePresence>
          {filteredExecutions.length === 0 ? (
            <div className="p-6 text-center text-gray-500 dark:text-gray-400">
              {searchTerm || statusFilter !== 'all' ? 
                'No animations match your filters' : 
                'No animations generated yet'}
            </div>
          ) : (
            filteredExecutions.map((execution, index) => (
              <motion.div
                key={execution.query_hash}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ delay: index * 0.05 }}
                onClick={() => handleExecutionClick(execution.query_hash)}
                className="p-4 border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50 cursor-pointer transition-colors group"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center space-x-2 mb-1">
                      <h4 className="text-sm font-medium text-gray-900 dark:text-white truncate">
                        {execution.query}
                      </h4>
                      <StatusBadge status={execution.status} />
                    </div>
                    
                    <div className="flex items-center space-x-4 text-xs text-gray-500 dark:text-gray-400">
                      <div className="flex items-center space-x-1">
                        <Calendar className="w-3 h-3" />
                        <span>{formatDate(execution.started_at)}</span>
                      </div>
                      <div className="flex items-center space-x-1">
                        <Clock className="w-3 h-3" />
                        <span>{formatDuration(execution.started_at, execution.completed_at)}</span>
                      </div>
                      {execution.success_rate > 0 && (
                        <span className="bg-success-100 dark:bg-success-900/30 text-success-700 dark:text-success-300 px-2 py-0.5 rounded">
                          {execution.success_rate.toFixed(0)}% success
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center space-x-2 opacity-0 group-hover:opacity-100 transition-opacity">
                    {execution.final_video_path && (
                      <Button
                        onClick={(e) => handleDownload(execution.query_hash, e)}
                        variant="ghost"
                        size="sm"
                        icon={<Download className="w-3 h-3" />}
                      />
                    )}
                    <Button
                      onClick={(e) => handlePlayClick(execution.query_hash, e)}
                      variant="ghost"
                      size="sm"
                      icon={<Play className="w-3 h-3" />}
                    />
                  </div>
                </div>
              </motion.div>
            ))
          )}
        </AnimatePresence>
      </div>
    </Card>
  );
}