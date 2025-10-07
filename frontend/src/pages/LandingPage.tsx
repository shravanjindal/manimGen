import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { 
  Sparkles, 
  Play, 
  ArrowRight, 
  Zap, 
  Brain, 
  Atom, 
  Dna, 
  Calculator,
  Globe,
  Microscope,
  ChevronRight,
  Star,
  Users,
  Clock,
  Award
} from 'lucide-react';
import { Header } from '../components/Header';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';

interface EducationalExample {
  id: string;
  title: string;
  description: string;
  query: string;
  category: string;
  icon: React.ComponentType<any>;
  color: string;
  duration: string;
  complexity: 'Beginner' | 'Intermediate' | 'Advanced';
  thumbnail: string;
  tags: string[];
}

const educationalExamples: EducationalExample[] = [
  {
    id: 'photosynthesis',
    title: 'Photosynthesis Process',
    description: 'Explore how plants convert sunlight into energy through detailed molecular visualization',
    query: 'Explain how photosynthesis works in plants with detailed molecular processes',
    category: 'Biology',
    icon: Microscope,
    color: 'from-green-500 to-emerald-600',
    duration: '4 min',
    complexity: 'Intermediate',
    thumbnail: 'https://images.pexels.com/photos/1072179/pexels-photo-1072179.jpeg?auto=compress&cs=tinysrgb&w=400',
    tags: ['Biology', 'Chemistry', 'Energy']
  },
  {
    id: 'pythagorean',
    title: 'Pythagorean Theorem',
    description: 'Visual proof and applications of the famous mathematical theorem',
    query: 'Demonstrate the Pythagorean theorem with geometric visualization and real-world applications',
    category: 'Mathematics',
    icon: Calculator,
    color: 'from-blue-500 to-indigo-600',
    duration: '3 min',
    complexity: 'Beginner',
    thumbnail: 'https://images.pexels.com/photos/6256065/pexels-photo-6256065.jpeg?auto=compress&cs=tinysrgb&w=400',
    tags: ['Geometry', 'Proof', 'Applications']
  },
  {
    id: 'quantum',
    title: 'Quantum Superposition',
    description: 'Understand quantum mechanics through intuitive analogies and visualizations',
    query: 'Explain quantum superposition with simple analogies and visual demonstrations',
    category: 'Physics',
    icon: Atom,
    color: 'from-purple-500 to-violet-600',
    duration: '5 min',
    complexity: 'Advanced',
    thumbnail: 'https://images.pexels.com/photos/2280549/pexels-photo-2280549.jpeg?auto=compress&cs=tinysrgb&w=400',
    tags: ['Quantum', 'Physics', 'Theory']
  },
  {
    id: 'dna-replication',
    title: 'DNA Replication',
    description: 'Step-by-step breakdown of how DNA copies itself during cell division',
    query: 'Illustrate the process of DNA replication step by step with molecular detail',
    category: 'Biology',
    icon: Dna,
    color: 'from-red-500 to-pink-600',
    duration: '4 min',
    complexity: 'Intermediate',
    thumbnail: 'https://images.pexels.com/photos/3825527/pexels-photo-3825527.jpeg?auto=compress&cs=tinysrgb&w=400',
    tags: ['Genetics', 'Molecular', 'Biology']
  },
  {
    id: 'gravity-orbits',
    title: 'Planetary Orbits',
    description: 'How gravity shapes the motion of planets in our solar system',
    query: 'Show how gravity affects planetary orbits in our solar system with physics simulation',
    category: 'Astronomy',
    icon: Globe,
    color: 'from-orange-500 to-amber-600',
    duration: '6 min',
    complexity: 'Intermediate',
    thumbnail: 'https://images.pexels.com/photos/87009/earth-soil-creep-moon-lunar-87009.jpeg?auto=compress&cs=tinysrgb&w=400',
    tags: ['Space', 'Physics', 'Gravity']
  }
];

const features = [
  {
    icon: Brain,
    title: 'AI-Powered Research',
    description: 'Our AI researches your topic comprehensively, gathering the latest scientific information and educational content.'
  },
  {
    icon: Zap,
    title: 'Automated Generation',
    description: 'From research to final video, everything is automated. Just describe what you want to learn or teach.'
  },
  {
    icon: Star,
    title: 'Professional Quality',
    description: 'Generate publication-ready animations with smooth transitions, clear narration, and accurate visualizations.'
  }
];

const stats = [
  { icon: Users, value: '10K+', label: 'Educators Using' },
  { icon: Play, value: '50K+', label: 'Animations Created' },
  { icon: Clock, value: '2-5 min', label: 'Average Generation' },
  { icon: Award, value: '95%', label: 'Success Rate' }
];

export function LandingPage() {
  const navigate = useNavigate();
  const [hoveredCard, setHoveredCard] = useState<string | null>(null);
  const [hoverTimeout, setHoverTimeout] = useState<NodeJS.Timeout | null>(null);

  const handleGetStarted = () => {
    navigate('/app');
  };

  const handleStartCreating = () => {
    navigate('/app');
  };

  const handleStartFirstAnimation = () => {
    navigate('/app');
  };

  const handleExampleClick = (example: EducationalExample) => {
    navigate('/app', { state: { prefilledQuery: example.query } });
  };

  const handlePreviewExample = (exampleId: string) => {
    navigate(`/preview/${exampleId}`);
  };

  const handleCardHover = (cardId: string) => {
    // Clear any existing timeout
    if (hoverTimeout) {
      clearTimeout(hoverTimeout);
    }
    setHoveredCard(cardId);
  };

  const handleCardLeave = () => {
    // Set a 3-second delay before returning to normal
    const timeout = setTimeout(() => {
      setHoveredCard(null);
    }, 3000);
    setHoverTimeout(timeout);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 via-white to-gray-100 dark:from-gray-950 dark:via-gray-900 dark:to-gray-800">
      {/* Background Pattern */}
      <div className="fixed inset-0 bg-hero-pattern opacity-30 pointer-events-none" />
      
      {/* Floating Elements */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <motion.div
          animate={{ 
            x: [0, 100, 0],
            y: [0, -100, 0],
            rotate: [0, 180, 360]
          }}
          transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
          className="absolute top-1/4 left-1/4 w-32 h-32 bg-gradient-to-br from-primary-500/10 to-accent-500/10 rounded-full blur-xl"
        />
        <motion.div
          animate={{ 
            x: [0, -150, 0],
            y: [0, 100, 0],
            rotate: [360, 180, 0]
          }}
          transition={{ duration: 25, repeat: Infinity, ease: "linear" }}
          className="absolute top-3/4 right-1/3 w-48 h-48 bg-gradient-to-br from-accent-500/10 to-primary-500/10 rounded-full blur-xl"
        />
      </div>

      <div className="relative z-10">
        <Header />
        
        {/* Hero Section */}
        <section className="pt-20 pb-32">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8 }}
              className="text-center"
            >
              <motion.div
                initial={{ scale: 0.8 }}
                animate={{ scale: 1 }}
                transition={{ duration: 0.8, delay: 0.2 }}
                className="inline-flex items-center justify-center w-20 h-20 bg-gradient-to-br from-primary-500 to-accent-500 rounded-3xl mb-8"
              >
                <Sparkles className="w-10 h-10 text-white" />
              </motion.div>
              
              <h1 className="text-5xl md:text-7xl font-bold mb-6">
                <span className="bg-gradient-to-r from-primary-600 via-accent-600 to-primary-600 bg-clip-text text-transparent">
                  AI-Powered
                </span>
                <br />
                <span className="text-gray-900 dark:text-white">
                  Animation Studio
                </span>
              </h1>
              
              <p className="text-xl md:text-2xl text-gray-600 dark:text-gray-400 mb-12 max-w-4xl mx-auto leading-relaxed">
                Transform any concept into stunning educational animations. 
                Just describe what you want to teach, and our AI will research, plan, and create 
                professional-quality videos in minutes.
              </p>
              
              <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
                <Button
                  onClick={handleStartCreating}
                  size="lg"
                  className="text-lg px-8 py-4"
                  icon={<ArrowRight className="w-5 h-5" />}
                >
                  Start Creating
                </Button>
                <Button
                  onClick={() => document.getElementById('examples')?.scrollIntoView({ behavior: 'smooth' })}
                  variant="outline"
                  size="lg"
                  className="text-lg px-8 py-4"
                  icon={<Play className="w-5 h-5" />}
                >
                  View Examples
                </Button>
              </div>
            </motion.div>
          </div>
        </section>

        {/* Stats Section */}
        <section className="py-16 border-y border-gray-200/50 dark:border-gray-700/50 bg-white/30 dark:bg-gray-900/30 backdrop-blur-sm">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
              {stats.map((stat, index) => (
                <motion.div
                  key={stat.label}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.1 }}
                  className="text-center"
                >
                  <div className="inline-flex items-center justify-center w-12 h-12 bg-primary-100 dark:bg-primary-900/30 rounded-xl mb-4">
                    <stat.icon className="w-6 h-6 text-primary-600 dark:text-primary-400" />
                  </div>
                  <div className="text-3xl font-bold text-gray-900 dark:text-white mb-1">
                    {stat.value}
                  </div>
                  <div className="text-sm text-gray-600 dark:text-gray-400">
                    {stat.label}
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* Educational Examples Section - Fixed Container and Visibility */}
        <section id="examples" className="py-24">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.8 }}
              className="text-center mb-16"
            >
              <h2 className="text-4xl md:text-5xl font-bold text-gray-900 dark:text-white mb-6">
                Educational Examples
              </h2>
              <p className="text-xl text-gray-600 dark:text-gray-400 max-w-3xl mx-auto">
                Explore these curated examples to see what's possible. Each animation demonstrates 
                best practices for creating engaging educational content.
              </p>
            </motion.div>

            {/* Fixed Container with Proper Sizing */}
            <div className="w-full overflow-visible">
              {/* Container with enough space for all cards + hover effects */}
              <div className="relative mx-auto" style={{ width: '1200px', height: '580px' }}>
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="relative">
                    {educationalExamples.map((example, index) => {
                      const Icon = example.icon;
                      const isHovered = hoveredCard === example.id;
                      
                      // Calculate centered positioning with proper spacing
                      const totalCards = educationalExamples.length;
                      const cardWidth = 280; // Slightly reduced for better fit
                      const overlap = 80; // Reduced overlap
                      const spacing = cardWidth - overlap;
                      const totalWidth = (totalCards - 1) * spacing + cardWidth;
                      const startOffset = -totalWidth / 2 + cardWidth / 2;
                      const leftPosition = startOffset + (index * spacing);
                      
                      return (
                        <motion.div
                          key={example.id}
                          initial={{ opacity: 0, y: 100, scale: 0.8 }}
                          whileInView={{ opacity: 1, y: 0, scale: 1 }}
                          viewport={{ once: true }}
                          transition={{ 
                            delay: index * 0.1,
                            duration: 0.6,
                            ease: "easeOut"
                          }}
                          onHoverStart={() => handleCardHover(example.id)}
                          onHoverEnd={handleCardLeave}
                          className="absolute cursor-pointer"
                          style={{
                            left: `${leftPosition}px`,
                            top: '50%',
                            transform: 'translateY(-50%)',
                            zIndex: isHovered ? 100 : 10 + index,
                          }}
                          animate={{
                            y: isHovered ? -80 : -240, // Adjusted for centering
                            scale: isHovered ? 1.08 : 1,
                            rotateY: isHovered ? 5 : 0,
                          }}
                          transition={{
                            type: "spring",
                            stiffness: 400,
                            damping: 30,
                            mass: 0.8,
                          }}
                          whileTap={{ scale: 0.95 }}
                        >
                          <div className="w-72 h-[480px]"> {/* Fixed card dimensions */}
                            <Card className={`overflow-hidden h-full transition-all duration-300 ${
                              isHovered 
                                ? 'shadow-2xl shadow-primary-500/20 ring-2 ring-primary-500/30' 
                                : 'shadow-xl hover:shadow-2xl'
                            }`}>
                              {/* Background Image */}
                              <div className="relative h-48 overflow-hidden">
                                <motion.img
                                  src={example.thumbnail}
                                  alt={example.title}
                                  className="w-full h-full object-cover"
                                  animate={{
                                    scale: isHovered ? 1.15 : 1.05,
                                  }}
                                  transition={{ duration: 0.4 }}
                                />
                                <div className={`absolute inset-0 bg-gradient-to-t ${example.color} opacity-80`} />
                                
                                {/* Category Badge */}
                                <div className="absolute top-4 left-4">
                                  <span className="px-3 py-1 bg-white/90 dark:bg-gray-900/90 backdrop-blur-sm rounded-full text-xs font-medium text-gray-700 dark:text-gray-300">
                                    {example.category}
                                  </span>
                                </div>
                                
                                {/* Complexity Badge */}
                                <div className="absolute top-4 right-4">
                                  <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                                    example.complexity === 'Beginner' 
                                      ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300'
                                      : example.complexity === 'Intermediate'
                                      ? 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-300'
                                      : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300'
                                  }`}>
                                    {example.complexity}
                                  </span>
                                </div>
                                
                                {/* Icon */}
                                <div className="absolute bottom-4 left-4">
                                  <motion.div 
                                    className="w-12 h-12 bg-white/20 backdrop-blur-sm rounded-xl flex items-center justify-center"
                                    animate={{
                                      scale: isHovered ? 1.2 : 1,
                                      rotate: isHovered ? 10 : 0,
                                    }}
                                    transition={{ duration: 0.3 }}
                                  >
                                    <Icon className="w-6 h-6 text-white" />
                                  </motion.div>
                                </div>
                                
                                {/* Duration */}
                                <div className="absolute bottom-4 right-4">
                                  <span className="px-2 py-1 bg-black/50 backdrop-blur-sm rounded text-xs font-medium text-white">
                                    {example.duration}
                                  </span>
                                </div>
                              </div>
                              
                              {/* Content */}
                              <div className="p-6">
                                <h3 className="text-lg font-bold text-gray-900 dark:text-white mb-2">
                                  {example.title}
                                </h3>
                                <p className="text-gray-600 dark:text-gray-400 mb-4 text-sm line-clamp-2">
                                  {example.description}
                                </p>
                                
                                {/* Tags */}
                                <div className="flex flex-wrap gap-1 mb-4">
                                  {example.tags.slice(0, 3).map((tag) => (
                                    <span
                                      key={tag}
                                      className="px-2 py-1 bg-gray-100 dark:bg-gray-800 rounded text-xs text-gray-600 dark:text-gray-400"
                                    >
                                      {tag}
                                    </span>
                                  ))}
                                </div>
                                
                                {/* Actions */}
                                <div className="flex gap-2">
                                  <Button
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      handlePreviewExample(example.id);
                                    }}
                                    variant="outline"
                                    size="sm"
                                    className="flex-1 text-xs"
                                    icon={<Play className="w-3 h-3" />}
                                  >
                                    Preview
                                  </Button>
                                  <Button
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      handleExampleClick(example);
                                    }}
                                    size="sm"
                                    className="flex-1 text-xs"
                                    icon={<ChevronRight className="w-3 h-3" />}
                                  >
                                    Create Similar
                                  </Button>
                                </div>
                              </div>
                            </Card>
                          </div>
                        </motion.div>
                      );
                    })}
                  </div>
                </div>
              </div>
              
              {/* Instruction Text */}
              <motion.div
                initial={{ opacity: 0 }}
                whileInView={{ opacity: 1 }}
                viewport={{ once: true }}
                className="text-center mt-8"
              >
                <p className="text-gray-500 dark:text-gray-400 text-sm">
                  Hover over the cards to explore • Click to preview or create similar animations
                </p>
              </motion.div>
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section className="py-24 bg-white/50 dark:bg-gray-900/50 backdrop-blur-sm">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.8 }}
              className="text-center mb-16"
            >
              <h2 className="text-4xl md:text-5xl font-bold text-gray-900 dark:text-white mb-6">
                How It Works
              </h2>
              <p className="text-xl text-gray-600 dark:text-gray-400 max-w-3xl mx-auto">
                Our AI-powered pipeline handles everything from research to final video production, 
                so you can focus on teaching and learning.
              </p>
            </motion.div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
              {features.map((feature, index) => (
                <motion.div
                  key={feature.title}
                  initial={{ opacity: 0, y: 30 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: index * 0.2 }}
                  className="text-center"
                >
                  <Card className="p-8 h-full">
                    <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-primary-500 to-accent-500 rounded-2xl mb-6">
                      <feature.icon className="w-8 h-8 text-white" />
                    </div>
                    <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-4">
                      {feature.title}
                    </h3>
                    <p className="text-gray-600 dark:text-gray-400">
                      {feature.description}
                    </p>
                  </Card>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="py-24">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.8 }}
              className="text-center"
            >
              <Card className="p-12 bg-gradient-to-br from-primary-50 to-accent-50 dark:from-primary-950/30 dark:to-accent-950/30 border-primary-200 dark:border-primary-800">
                <h2 className="text-4xl md:text-5xl font-bold text-gray-900 dark:text-white mb-6">
                  Ready to Create?
                </h2>
                <p className="text-xl text-gray-600 dark:text-gray-400 mb-8 max-w-2xl mx-auto">
                  Join thousands of educators and content creators who are already using 
                  AI to bring their ideas to life.
                </p>
                <Button
                  onClick={handleStartFirstAnimation}
                  size="lg"
                  className="text-lg px-12 py-4"
                  icon={<Sparkles className="w-5 h-5" />}
                >
                  Start Your First Animation
                </Button>
              </Card>
            </motion.div>
          </div>
        </section>
      </div>
    </div>
  );
}