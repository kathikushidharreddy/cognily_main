import { useEffect } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes, Navigate, useNavigate } from "react-router-dom";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { AuthProvider, useAuth } from "@/lib/authContext";
import { AppLayout } from "@/components/AppLayout";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterCollegePage from "./pages/RegisterCollegePage";
import RegisterUserPage from "./pages/RegisterUserPage";
import DashboardPage from "./pages/DashboardPage";
import UploadPage from "./pages/UploadPage";
import BulkUploadPage from "./pages/BulkUploadPage";
import ExtractionPage from "./pages/ExtractionPage";
import ImportCsvPage from "./pages/ImportCsvPage";
import QuestionBankPage from "./pages/QuestionBankPage";
import SearchPage from "./pages/SearchPage";
import BlueprintPage from "./pages/BlueprintPage";
import GeneratePage from "./pages/GeneratePage";
import BlueprintGeneratePage from "./pages/BlueprintGeneratePage";
import SavedBlueprintsPage from "./pages/SavedBlueprintsPage";
import SavedPapersPage from "./pages/SavedPapersPage";
import AnalyticsPage from "./pages/AnalyticsPage";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AuthExpiryRedirect() {
  const navigate = useNavigate();
  useEffect(() => {
    const goLogin = () => navigate("/login", { replace: true });
    window.addEventListener("cognily:auth-expired", goLogin);
    return () => window.removeEventListener("cognily:auth-expired", goLogin);
  }, [navigate]);
  return null;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register/college" element={<RegisterCollegePage />} />
      <Route path="/register/user" element={<RegisterUserPage />} />
      <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/upload" element={<UploadPage />} />
        <Route path="/bulk-upload" element={<BulkUploadPage />} />
        <Route path="/import-csv" element={<ImportCsvPage />} />
        <Route path="/question-bank" element={<QuestionBankPage />} />
        <Route path="/search" element={<SearchPage />} />
        <Route path="/blueprint" element={<BlueprintPage />} />
        <Route path="/generate" element={<GeneratePage />} />
        <Route path="/generate-blueprint" element={<BlueprintGeneratePage />} />
        <Route path="/saved-blueprints" element={<SavedBlueprintsPage />} />
        <Route path="/saved-papers" element={<SavedPapersPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

const App = () => (
  <AuthProvider>
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <Sonner />
        <BrowserRouter>
          <AuthExpiryRedirect />
          <AppRoutes />
        </BrowserRouter>
      </TooltipProvider>
    </QueryClientProvider>
  </AuthProvider>
);

export default App;
