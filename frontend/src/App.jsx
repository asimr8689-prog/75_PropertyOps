import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth/AuthContext.jsx";
import Layout from "./components/Layout.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import PropertiesPage from "./pages/PropertiesPage.jsx";
import UnitsPage from "./pages/UnitsPage.jsx";
import TenantsPage from "./pages/TenantsPage.jsx";
import LeasesPage from "./pages/LeasesPage.jsx";
import PaymentsPage from "./pages/PaymentsPage.jsx";
import MaintenancePage from "./pages/MaintenancePage.jsx";
import InspectionsPage from "./pages/InspectionsPage.jsx";

function RequireAuth({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="muted centered">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function RequireManagement({ children }) {
  const { isManagement } = useAuth();
  return isManagement ? children : <Navigate to="/" replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          element={
            <RequireAuth>
              <Layout />
            </RequireAuth>
          }
        >
          <Route index element={<DashboardPage />} />
          <Route path="leases" element={<LeasesPage />} />
          <Route path="payments" element={<PaymentsPage />} />
          <Route path="maintenance" element={<MaintenancePage />} />
          <Route
            path="properties"
            element={
              <RequireManagement>
                <PropertiesPage />
              </RequireManagement>
            }
          />
          <Route
            path="units"
            element={
              <RequireManagement>
                <UnitsPage />
              </RequireManagement>
            }
          />
          <Route
            path="tenants"
            element={
              <RequireManagement>
                <TenantsPage />
              </RequireManagement>
            }
          />
          <Route
            path="inspections"
            element={
              <RequireManagement>
                <InspectionsPage />
              </RequireManagement>
            }
          />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
