import { useEffect, useState } from "react";
import { BrowserRouter, Routes, Route, NavLink, Navigate } from "react-router-dom";
import { HeartPulse, LogOut } from "lucide-react";
import api from "./api";
import LoginPage from "./pages/LoginPage";
import AdminDashboard from "./pages/AdminDashboard";
import AppointmentsPage from "./pages/AppointmentsPage";
import PrescriptionsPage from "./pages/PrescriptionsPage";
import AdmissionsPage from "./pages/AdmissionsPage";

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      setCheckingAuth(false);
      return;
    }
    api
      .get("/auth/me/")
      .then((res) => setUser(res.data))
      .catch(() => {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
      })
      .finally(() => setCheckingAuth(false));
  }, []);

  const handleLogout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    setUser(null);
  };

  if (checkingAuth) return <div className="container">Loading session...</div>;

  return (
    <BrowserRouter>
      {user && (
        <nav className="navbar">
          <div className="nav-brand">
            <HeartPulse size={22} /> MedPulse Jaipur
          </div>
          <div className="nav-links">
            {user.role !== "PATIENT" && <NavLink to="/dashboard">TPA Analytics</NavLink>}
            <NavLink to="/appointments">Appointments</NavLink>
            <NavLink to="/prescriptions">E-Prescriptions</NavLink>
            <NavLink to="/admissions">Inpatient & Billing</NavLink>
            <span style={{ fontSize: "0.8rem", opacity: 0.85 }}>
              {user.username} ({user.role})
            </span>
            <button className="btn btn-outline btn-sm" style={{ color: "#fff", borderColor: "rgba(255,255,255,0.35)" }} onClick={handleLogout}>
              <LogOut size={14} /> Logout
            </button>
          </div>
        </nav>
      )}

      <div className="container">
        <Routes>
          <Route
            path="/login"
            element={user ? <Navigate to={user.role === "PATIENT" ? "/appointments" : "/dashboard"} /> : <LoginPage onAuthSuccess={setUser} />}
          />
          <Route
            path="/dashboard"
            element={user && user.role !== "PATIENT" ? <AdminDashboard /> : <Navigate to={user ? "/appointments" : "/login"} />}
          />
          <Route
            path="/appointments"
            element={user ? <AppointmentsPage user={user} /> : <Navigate to="/login" />}
          />
          <Route
            path="/prescriptions"
            element={user ? <PrescriptionsPage user={user} /> : <Navigate to="/login" />}
          />
          <Route
            path="/admissions"
            element={user ? <AdmissionsPage user={user} /> : <Navigate to="/login" />}
          />
          <Route
            path="*"
            element={<Navigate to={user ? (user.role === "PATIENT" ? "/appointments" : "/dashboard") : "/login"} />}
          />
        </Routes>
      </div>
    </BrowserRouter>
  );
}