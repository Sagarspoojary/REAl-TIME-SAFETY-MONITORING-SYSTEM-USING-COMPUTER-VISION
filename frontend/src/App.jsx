import React, { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { api } from "./api/client.js";
import IntroPage from "./pages/IntroPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";

function ProtectedRoute({ user, checking, children }) {
  if (checking) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-300 flex items-center justify-center">
        <div className="flex items-center space-x-3 text-sm">
          <span className="w-4 h-4 border-2 border-rose-500/30 border-t-rose-500 rounded-full animate-spin" />
          <span>Verifying operator session...</span>
        </div>
      </div>
    );
  }
  return user ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    let active = true;
    api
      .me()
      .then((data) => {
        if (active) setUser(data.user || null);
      })
      .catch(() => {
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setChecking(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <Routes>
      <Route path="/" element={<IntroPage user={user} />} />
      <Route
        path="/login"
        element={
          !checking && user ? (
            <Navigate to="/dashboard" replace />
          ) : (
            <LoginPage onLoginSuccess={setUser} />
          )
        }
      />
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute user={user} checking={checking}>
            <DashboardPage user={user} onLogout={() => setUser(null)} />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
