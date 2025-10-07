import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { ThemeProvider } from './contexts/ThemeContext';
import { LandingPage } from './pages/LandingPage';
import { HomePage } from './pages/HomePage';
import { PreviewPage } from './pages/PreviewPage';

function App() {
  return (
    <ThemeProvider>
      <Router>
        <div className="min-h-screen bg-gradient-to-br from-gray-50 via-white to-gray-100 dark:from-gray-950 dark:via-gray-900 dark:to-gray-800">
          {/* Background Pattern */}
          <div className="fixed inset-0 bg-hero-pattern opacity-50 pointer-events-none" />
          
          {/* Floating Elements */}
          <div className="fixed inset-0 overflow-hidden pointer-events-none">
            <div className="absolute top-1/4 left-1/4 w-32 h-32 bg-gradient-to-br from-primary-500/10 to-accent-500/10 rounded-full blur-xl animate-float" />
            <div className="absolute top-3/4 right-1/3 w-48 h-48 bg-gradient-to-br from-accent-500/10 to-primary-500/10 rounded-full blur-xl animate-float" style={{ animationDelay: '2s' }} />
          </div>

          <div className="relative z-10">
            <Routes>
              <Route path="/app" element={<HomePage />} />
              <Route path="/preview/:hash" element={<PreviewPage />} />
              <Route path="/" element={<LandingPage />} />
            </Routes>
          </div>

          {/* Toast Notifications */}
          <Toaster
            position="top-right"
            toastOptions={{
              duration: 4000,
              style: {
                background: 'var(--toast-bg)',
                color: 'var(--toast-color)',
                border: '1px solid var(--toast-border)',
                borderRadius: '12px',
                fontSize: '14px',
              },
            }}
          />
        </div>
      </Router>
    </ThemeProvider>
  );
}

export default App;