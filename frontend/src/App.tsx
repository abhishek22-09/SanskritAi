import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Sidebar from "./components/Sidebar";
import Dashboard from "./pages/Dashboard";
import PronunciationAnalyzer from "./pages/PronunciationAnalyzer";
import Results from "./pages/Results";
import ShlokaLibrary from "./pages/ShlokaLibrary";

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen flex flex-col md:flex-row bg-[#f4f6f5]">
        <Sidebar />
        <main className="flex-1 p-5 sm:p-8 max-w-6xl w-full mx-auto">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/library" element={<ShlokaLibrary />} />
            <Route path="/analyzer" element={<PronunciationAnalyzer />} />
            <Route path="/results" element={<Results />} />
            <Route path="/results/:attemptId" element={<Results />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
