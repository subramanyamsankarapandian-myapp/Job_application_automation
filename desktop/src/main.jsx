import React, { StrictMode, Component } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error("ErrorBoundary caught an exception:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-gray-950 text-gray-200 flex flex-col items-center justify-center p-8 font-sans">
          <div className="max-w-2xl w-full bg-gray-900 border border-red-500/30 rounded-2xl p-8 space-y-6 shadow-2xl relative overflow-hidden">
            <div className="absolute top-0 left-0 w-full h-1.5 bg-red-600"></div>
            <div className="space-y-2">
              <h2 className="text-2xl font-bold text-red-500">React Runtime Error</h2>
              <p className="text-xs text-gray-400">The application encountered an unexpected runtime exception and crashed. Stack trace logged to dev console.</p>
            </div>
            
            <div className="p-4 bg-gray-950 border border-gray-800 rounded-lg text-xs font-mono text-red-400 max-h-96 overflow-y-auto whitespace-pre-wrap leading-relaxed">
              {this.state.error?.stack || this.state.error?.toString()}
            </div>
            
            <button 
              onClick={() => window.location.reload()}
              className="px-5 py-2.5 rounded-lg text-xs font-bold bg-gray-800 hover:bg-gray-700 text-gray-200 transition"
            >
              Restart Application
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </StrictMode>,
)
