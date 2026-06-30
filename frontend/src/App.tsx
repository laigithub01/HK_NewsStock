import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Home from './pages/Home';
import AnalysisPage from './pages/AnalysisPage';
import InsightsPage from './pages/InsightsPage';
import HistoryPage from './pages/HistoryPage';

export default function App() {
  return (
    <BrowserRouter basename="/HK_NewsStock">
      <Layout>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/analysis/:id" element={<AnalysisPage />} />
          <Route path="/insights" element={<InsightsPage />} />
          <Route path="/history" element={<HistoryPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}