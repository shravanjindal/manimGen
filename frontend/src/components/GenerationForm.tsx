import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Sparkles, Send, Loader2, X } from 'lucide-react';
import { Button } from './ui/Button';
import { Card } from './ui/Card';

interface GenerationFormProps {
  onGenerate: (query: string) => void;
  isGenerating: boolean;
  onCancel?: () => void;
  prefilledQuery?: string;
}

const exampleQueries = [
  "Explain how photosynthesis works in plants with detailed molecular processes",
  "Demonstrate the Pythagorean theorem with geometric visualization",
  "Show how gravity affects planetary orbits in our solar system",
  "Illustrate the process of DNA replication step by step",
  "Explain quantum superposition with simple analogies",
];

export function GenerationForm({ onGenerate, isGenerating, onCancel, prefilledQuery = '' }: GenerationFormProps) {
  const [query, setQuery] = useState('');
  const [selectedExample, setSelectedExample] = useState<number | null>(null);

  // Set prefilled query when provided
  useEffect(() => {
    if (prefilledQuery) {
      setQuery(prefilledQuery);
      setSelectedExample(null);
    }
  }, [prefilledQuery]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim() && !isGenerating) {
      onGenerate(query.trim());
    }
  };

  const handleExampleClick = (example: string, index: number) => {
    setQuery(example);
    setSelectedExample(index);
  };

  const clearQuery = () => {
    setQuery('');
    setSelectedExample(null);
  };

  return (
    <Card className="p-8">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="space-y-6"
      >
        {/* Header */}
        <div className="text-center">
          <motion.div
            initial={{ scale: 0.8 }}
            animate={{ scale: 1 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-primary-500 to-accent-500 rounded-2xl mb-4"
          >
            <Sparkles className="w-8 h-8 text-white" />
          </motion.div>
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
            Create Your Animation
          </h2>
          <p className="text-gray-600 dark:text-gray-400">
            Describe what you want to animate and our AI will research, plan, and generate it for you
          </p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="relative">
            <textarea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Describe your animation... (e.g., 'Explain how black holes form and affect spacetime')"
              className="w-full h-32 p-4 pr-10 text-gray-900 dark:text-white bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none transition-all duration-200"
              disabled={isGenerating}
            />
            {query && (
              <motion.button
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                type="button"
                onClick={clearQuery}
                className="absolute top-3 right-3 p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 transition-colors"
              >
                <X className="w-4 h-4" />
              </motion.button>
            )}
          </div>

          <div className="flex gap-3">
            <Button
              type="submit"
              disabled={!query.trim() || isGenerating}
              loading={isGenerating}
              icon={isGenerating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              className="flex-1"
            >
              {isGenerating ? 'Generating Animation...' : 'Generate Animation'}
            </Button>
            
            {isGenerating && onCancel && (
              <Button
                type="button"
                variant="outline"
                onClick={onCancel}
              >
                Cancel
              </Button>
            )}
          </div>
        </form>

        {/* Example Queries */}
        {!isGenerating && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.3 }}
            className="space-y-3"
          >
            <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300">
              Try these examples:
            </h3>
            <div className="grid gap-2">
              {exampleQueries.map((example, index) => (
                <motion.button
                  key={index}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => handleExampleClick(example, index)}
                  className={`text-left p-3 rounded-lg border transition-all duration-200 ${
                    selectedExample === index
                      ? 'border-primary-500 bg-primary-50 dark:bg-primary-950/30 text-primary-700 dark:text-primary-300'
                      : 'border-gray-200 dark:border-gray-700 hover:border-primary-300 dark:hover:border-primary-600 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-750'
                  }`}
                >
                  <span className="text-sm text-gray-700 dark:text-gray-300">
                    {example}
                  </span>
                </motion.button>
              ))}
            </div>
          </motion.div>
        )}
      </motion.div>
    </Card>
  );
}