import { useState } from 'react';
import Landing from './components/Landing';
import Dashboard from './components/Dashboard';

function App() {
  const [view, setView] = useState('landing'); // 'landing' or 'dashboard'

  return (
    <div className="min-h-screen bg-background text-white selection:bg-primary selection:text-white">
      {/* Navbar */}
      <nav className="fixed top-0 w-full z-50 glass-panel border-b border-white/10 px-6 py-4 flex justify-between items-center">
        <div className="flex items-center gap-2 cursor-pointer" onClick={() => setView('landing')}>
          <div className="w-8 h-8 bg-gradient-to-br from-primary to-purple-600 rounded-lg flex items-center justify-center font-bold text-lg shadow-lg shadow-primary/20">
            AL
          </div>
          <span className="text-xl font-bold tracking-tight">AL Authenticator</span>
        </div>
        <div className="flex gap-4">
          <button
            onClick={() => setView('dashboard')}
            className={`px-4 py-2 rounded-lg transition-all ${view === 'dashboard' ? 'bg-primary text-white shadow-lg shadow-primary/25' : 'hover:bg-white/5 text-gray-300'}`}
          >
            Dashboard
          </button>
        </div>
      </nav>

      {/* Main Content */}
      <main className="pt-20">
        {view === 'landing' ? (
          <Landing onStart={() => setView('dashboard')} />
        ) : (
          <Dashboard />
        )}
      </main>
    </div>
  );
}

export default App;
