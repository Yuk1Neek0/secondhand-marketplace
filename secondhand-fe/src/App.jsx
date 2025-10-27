import { Routes, Route, Navigate, useLocation } from "react-router-dom";
import HomePage from "./pages/HomePage";
import MyNegotiationsPage from "./pages/MyNegotiationsPage";
import TestPage from "./pages/TestPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import UploadItemPage from './pages/UploadItemPage';
import ListingDetailPage from './pages/ListingDetailPage';
import MyItemsPage from './pages/MyItemsPage';
import MyProfilePage from './pages/MyProfilePage';
import { isAuthed } from "./api";

function RequireAuth({ children }) {
  const location = useLocation();
  if (!isAuthed()) {
    // Redirect to /login, keep the place we came from
    return <Navigate to="/login" replace state={{ from: location }} />;
  }
  return children;
}

export default function App() {
  return (
    <Routes>

      <Route path="/" element={<HomePage />} />

      {/* protected route */}
      <Route
        path="/my/negotiations"
        element={
          <RequireAuth>
            <MyNegotiationsPage />
          </RequireAuth>
        }
      />

      <Route path="/upload" element={<RequireAuth><UploadItemPage /></RequireAuth>} />

      {/* My Items (protected) */}
      <Route path="/my/items" element={<RequireAuth><MyItemsPage /></RequireAuth>} />

      {/* My Profile (protected) */}
      <Route path="/my/profile" element={<RequireAuth><MyProfilePage /></RequireAuth>} />

       {/* login (public) */}
      <Route path="/login" element={<LoginPage />} />

      {/* register (public) */}
      <Route path="/register" element={<RegisterPage />} />

      {/* Listing detail (public) */}
      <Route path="/listings/:id" element={<ListingDetailPage />} />

      {/* fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />


      <Route path="/test" element={<TestPage />} />
    </Routes>
  );
}

/// <reference types="vite/client" />
