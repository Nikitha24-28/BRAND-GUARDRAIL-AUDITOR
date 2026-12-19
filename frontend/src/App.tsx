import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AdvertiserProvider } from "./context/AdvertiserContext";
import { ComparePage } from "./pages/ComparePage";
import { ConfigPage } from "./pages/ConfigPage";
import { DashboardPage } from "./pages/DashboardPage";
import { GlossaryPage } from "./pages/GlossaryPage";
import { RulesPage } from "./pages/RulesPage";
import { RunDetailPage } from "./pages/RunDetailPage";
import { RunsPage } from "./pages/RunsPage";

export function App() {
  return (
    <AdvertiserProvider>
      <BrowserRouter>
        <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/runs" element={<RunsPage />} />
          <Route path="/runs/:id" element={<RunDetailPage />} />
          <Route path="/compare" element={<ComparePage />} />
          <Route path="/config" element={<ConfigPage />} />
          <Route path="/rules" element={<RulesPage />} />
          <Route path="/glossary" element={<GlossaryPage />} />
        </Route>
      </Routes>
      </BrowserRouter>
    </AdvertiserProvider>
  );
}
