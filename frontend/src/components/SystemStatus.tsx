import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { 
  Activity, 
  Database, 
  HardDrive, 
  Zap, 
  Clock, 
  Users,
  CheckCircle,
  AlertTriangle,
  XCircle,
  RefreshCw
} from 'lucide-react';
import { api } from '../services/api';
import { SystemStatus as SystemStatusType, HealthCheck } from '../types/api';
import { Card } from './ui/Card';
import { Button } from './ui/Button';

export function SystemStatus() {
  const [systemStatus, setSystemStatus] = useState<SystemStatusType | null>(null);
  const [healthCheck, setHealthCheck] = useState<HealthCheck | null>(null);
  const [loading, setLoading] = useState(true);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  useEffect(() => {
    loadSystemData();
    const interval = setInterval(loadSystemData, 30000); // Update every 30 seconds
    return () => clearInterval(interval);
  }, []);

  const loadSystemData = async () => {
    try {
      const [statusData, healthData] = await Promise.all([
        api.getSystemStatus(),
        api.healthCheck(),
      ]);
      
      setSystemStatus(statusData);
      setHealthCheck(healthData);
      setLastUpdate(new Date());
    } catch (error) {
      console.error('Failed to load system data:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy':
        return <CheckCircle className="w-5 h-5 text-success-500" />;
      case 'degraded':
        return <AlertTriangle className="w-5 h-5 text-warning-500" />;
      case 'unhealthy':
        return <XCircle className="w-5 h-5 text-error-500" />;
      default:
        return <Activity className="w-5 h-5 text-gray-500" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'healthy':
        return 'text-success-600 dark:text-success-400';
      case 'degraded':
        return 'text-warning-600 dark:text-warning-400';
      case 'unhealthy':
        return 'text-error-600 dark:text-error-400';
      default:
        return 'text-gray-600 dark:text-gray-400';
    }
  };

  const formatBytes = (bytes: number) => {
    const sizes = ['B', 'KB', 'MB', 'GB'];
    if (bytes === 0) return '0 B';
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return `${Math.round(bytes / Math.pow(1024, i) * 100) / 100} ${sizes[i]}`;
  };

  if (loading) {
    return (
      <Card className="p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-1/3"></div>
          <div className="grid grid-cols-2 gap-4">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-16 bg-gray-200 dark:bg-gray-700 rounded"></div>
            ))}
          </div>
        </div>
      </Card>
    );
  }

  return (
    <Card>
      <div className="p-6 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <Activity className="w-5 h-5 text-primary-500" />
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              System Status
            </h3>
          </div>
          <div className="flex items-center space-x-3">
            <span className="text-xs text-gray-500 dark:text-gray-400">
              Updated {lastUpdate.toLocaleTimeString()}
            </span>
            <Button
              onClick={loadSystemData}
              variant="ghost"
              size="sm"
              icon={<RefreshCw className="w-4 h-4" />}
            />
          </div>
        </div>
      </div>

      <div className="p-6 space-y-6">
        {/* Overall Health */}
        {healthCheck && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 rounded-lg"
          >
            <div className="flex items-center space-x-3">
              {getStatusIcon(healthCheck.status)}
              <div>
                <h4 className={`font-medium ${getStatusColor(healthCheck.status)}`}>
                  System {healthCheck.status.charAt(0).toUpperCase() + healthCheck.status.slice(1)}
                </h4>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  Version {healthCheck.version}
                </p>
              </div>
            </div>
            <div className="text-xs text-gray-500 dark:text-gray-400">
              {new Date(healthCheck.timestamp).toLocaleTimeString()}
            </div>
          </motion.div>
        )}

        {/* System Metrics */}
        {systemStatus && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.1 }}
              className="bg-primary-50 dark:bg-primary-950/30 border border-primary-200 dark:border-primary-800 rounded-lg p-4"
            >
              <div className="flex items-center space-x-2 mb-2">
                <Activity className="w-4 h-4 text-primary-500" />
                <h5 className="text-sm font-medium text-primary-700 dark:text-primary-300">
                  Active Jobs
                </h5>
              </div>
              <p className="text-2xl font-bold text-primary-600 dark:text-primary-400">
                {systemStatus.active_executions}
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.2 }}
              className="bg-success-50 dark:bg-success-950/30 border border-success-200 dark:border-success-800 rounded-lg p-4"
            >
              <div className="flex items-center space-x-2 mb-2">
                <Users className="w-4 h-4 text-success-500" />
                <h5 className="text-sm font-medium text-success-700 dark:text-success-300">
                  Today's Jobs
                </h5>
              </div>
              <p className="text-2xl font-bold text-success-600 dark:text-success-400">
                {systemStatus.total_executions_today}
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.3 }}
              className="bg-accent-50 dark:bg-accent-950/30 border border-accent-200 dark:border-accent-800 rounded-lg p-4"
            >
              <div className="flex items-center space-x-2 mb-2">
                <Clock className="w-4 h-4 text-accent-500" />
                <h5 className="text-sm font-medium text-accent-700 dark:text-accent-300">
                  Avg Time
                </h5>
              </div>
              <p className="text-2xl font-bold text-accent-600 dark:text-accent-400">
                {Math.round(systemStatus.average_execution_time)}s
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.4 }}
              className="bg-warning-50 dark:bg-warning-950/30 border border-warning-200 dark:border-warning-800 rounded-lg p-4"
            >
              <div className="flex items-center space-x-2 mb-2">
                <HardDrive className="w-4 h-4 text-warning-500" />
                <h5 className="text-sm font-medium text-warning-700 dark:text-warning-300">
                  Storage
                </h5>
              </div>
              <p className="text-2xl font-bold text-warning-600 dark:text-warning-400">
                {formatBytes(systemStatus.storage_space_mb * 1024 * 1024)}
              </p>
            </motion.div>
          </div>
        )}

        {/* Component Status */}
        {healthCheck && (
          <div>
            <h4 className="font-medium text-gray-900 dark:text-white mb-3">
              Component Health
            </h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {Object.entries(healthCheck.components).map(([component, status], index) => (
                <motion.div
                  key={component}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.1 }}
                  className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg"
                >
                  <div className="flex items-center space-x-3">
                    <div className={`w-2 h-2 rounded-full ${
                      status ? 'bg-success-500' : 'bg-error-500'
                    }`} />
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300 capitalize">
                      {component.replace('_', ' ')}
                    </span>
                  </div>
                  <span className={`text-xs ${
                    status ? 'text-success-600 dark:text-success-400' : 'text-error-600 dark:text-error-400'
                  }`}>
                    {status ? 'Healthy' : 'Error'}
                  </span>
                </motion.div>
              ))}
            </div>
          </div>
        )}

        {/* Additional Metrics */}
        {systemStatus && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
              <h5 className="font-medium text-gray-900 dark:text-white mb-2">
                Cache Performance
              </h5>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600 dark:text-gray-400">Hit Rate</span>
                <span className="font-medium text-gray-900 dark:text-white">
                  {(systemStatus.cache_hit_rate * 100).toFixed(1)}%
                </span>
              </div>
            </div>

            <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
              <h5 className="font-medium text-gray-900 dark:text-white mb-2">
                Database Status
              </h5>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600 dark:text-gray-400">Status</span>
                <span className={`font-medium capitalize ${
                  systemStatus.database_status === 'healthy' 
                    ? 'text-success-600 dark:text-success-400'
                    : 'text-error-600 dark:text-error-400'
                }`}>
                  {systemStatus.database_status}
                </span>
              </div>
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}