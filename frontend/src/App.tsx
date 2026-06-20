import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Layout from './layouts/Layout';
import Welcome from './pages/Welcome';
import ChatSession from './pages/ChatSession';
import VoiceSession from './pages/VoiceSession';
import Journal from './pages/Journal';
import Insights from './pages/Insights';
import Breathing from './pages/Breathing';
import Settings from './pages/Settings';
import { AppProvider } from './context/AppContext';
import './App.css';

function App() {
  return (
    <AppProvider>
      <Router>
        <Routes>
          {/* Welcome screen has no sidebar, so it stands alone */}
          <Route path="/" element={<Welcome />} />
          
          {/* Everything else is inside the layout with the sidebar */}
          <Route element={<Layout />}>
            <Route path="/chat" element={<ChatSession />} />
            <Route path="/voice" element={<VoiceSession />} />
            <Route path="/journal" element={<Journal />} />
            <Route path="/insights" element={<Insights />} />
            <Route path="/breathing" element={<Breathing />} />
            <Route path="/settings" element={<Settings />} />
          </Route>
        </Routes>
      </Router>
    </AppProvider>
  );
}

export default App;
