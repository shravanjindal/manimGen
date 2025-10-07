import React from 'react';
import { motion } from 'framer-motion';
import { 
  Clock, 
  Search, 
  Lightbulb, 
  Code, 
  Video, 
  Layers, 
  CheckCircle, 
  XCircle, 
  AlertTriangle 
} from 'lucide-react';

interface StatusBadgeProps {
  status: string;
  className?: string;
}

const statusConfig = {
  pending: {
    icon: Clock,
    label: 'Pending',
    color: 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300',
    iconColor: 'text-gray-500',
  },
  researching: {
    icon: Search,
    label: 'Researching',
    color: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
    iconColor: 'text-blue-500',
  },
  planning: {
    icon: Lightbulb,
    label: 'Planning',
    color: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-300',
    iconColor: 'text-yellow-500',
  },
  coding: {
    icon: Code,
    label: 'Coding',
    color: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
    iconColor: 'text-purple-500',
  },
  rendering: {
    icon: Video,
    label: 'Rendering',
    color: 'bg-primary-100 text-primary-700 dark:bg-primary-900/30 dark:text-primary-300',
    iconColor: 'text-primary-500',
  },
  composing: {
    icon: Layers,
    label: 'Composing',
    color: 'bg-accent-100 text-accent-700 dark:bg-accent-900/30 dark:text-accent-300',
    iconColor: 'text-accent-500',
  },
  completed: {
    icon: CheckCircle,
    label: 'Completed',
    color: 'bg-success-100 text-success-700 dark:bg-success-900/30 dark:text-success-300',
    iconColor: 'text-success-500',
  },
  failed: {
    icon: XCircle,
    label: 'Failed',
    color: 'bg-error-100 text-error-700 dark:bg-error-900/30 dark:text-error-300',
    iconColor: 'text-error-500',
  },
  partial_success: {
    icon: AlertTriangle,
    label: 'Partial Success',
    color: 'bg-warning-100 text-warning-700 dark:bg-warning-900/30 dark:text-warning-300',
    iconColor: 'text-warning-500',
  },
};

export function StatusBadge({ status, className = '' }: StatusBadgeProps) {
  const config = statusConfig[status as keyof typeof statusConfig] || statusConfig.pending;
  const Icon = config.icon;

  return (
    <motion.div
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={{ duration: 0.2 }}
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium ${config.color} ${className}`}
    >
      <Icon className={`w-3.5 h-3.5 ${config.iconColor}`} />
      {config.label}
    </motion.div>
  );
}