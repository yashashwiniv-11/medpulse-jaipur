import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import api from "../api";

export default function LoginPage({ onAuthSuccess }) {
  const [isRegister, setIsRegister] = useState(false);
  const [form, setForm] = useState({
    username: "",
    password: "",
    email: "",
    full_name: "",
    phone: "",
    role: "PATIENT",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const formatApiError = (err) => {
    if (!err.response) {
      return "Cannot reach Django API at http://127.0.0.1:8000. Open a second terminal and run 'python manage.py runserver'.";
    }
    const data = err.response.data;
    const errors = data?.errors || data;
    if (typeof errors === "string") return errors;
    if (typeof errors === "object" && errors !== null) {
      return Object.entries(errors)
        .map(([field, msgs]) => `${field}: ${Array.isArray(msgs) ? msgs.join(", ") : msgs}`)
        .join(" | ");
    }
    return "Authentication failed. Please verify your inputs.";
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (isRegister) {
        const res = await api.post("/auth/register/", form);
        localStorage.setItem("access_token", res.data.access);
        localStorage.setItem("refresh_token", res.data.refresh);
      } else {
        const res = await api.post("/auth/login/", {
          username: form.username,
          password: form.password,
        });
        localStorage.setItem("access_token", res.data.access);
        localStorage.setItem("refresh_token", res.data.refresh);
      }
      const me = await api.get("/auth/me/");
      onAuthSuccess(me.data);
      navigate(me.data.role === "PATIENT" ? "/appointments" : "/dashboard");
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const quickDemoLogin = async (username, password) => {
    setError("");
    setLoading(true);
    try {
      const res = await api.post("/auth/login/", { username, password });
      localStorage.setItem("access_token", res.data.access);
      localStorage.setItem("refresh_token", res.data.refresh);
      const me = await api.get("/auth/me/");
      onAuthSuccess(me.data);
      navigate(me.data.role === "PATIENT" ? "/appointments" : "/dashboard");
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-wrapper">
      <div className="card">
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
          <ShieldCheck size={26} color="#0f4c81" />
          <h2>MedPulse Jaipur TPA</h2>
        </div>
        <p style={{ color: "#64748b", fontSize: "0.88rem", marginBottom: "1.2rem" }}>
          Clinic Appointment, E-Prescription & Claims Analytics Platform
        </p>

        {error && <div className="alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Username</label>
            <input
              required
              value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })}
              placeholder="e.g., admin_jaipur"
            />
          </div>

          {isRegister && (
            <>
              <div className="form-group">
                <label>Full Name</label>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  placeholder="Aarav Mehta"
                />
              </div>
              <div className="form-group">
                <label>Email</label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  placeholder="name@example.com"
                />
              </div>
              <div className="form-group">
                <label>Phone (10 digits)</label>
                <input
                  required
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                  placeholder="9829011223"
                />
              </div>
              <div className="form-group">
                <label>Account Role</label>
                <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                  <option value="PATIENT">Patient</option>
                  <option value="STAFF">Clinic Staff / Doctor</option>
                  <option value="ADMIN">TPA Admin</option>
                </select>
              </div>
            </>
          )}

          <div className="form-group">
            <label>Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              placeholder="Minimum 8 characters"
            />
          </div>

          <button className="btn" style={{ width: "100%", justifyContent: "center" }} disabled={loading}>
            {loading ? "Authenticating..." : isRegister ? "Create Account" : "Sign In"}
          </button>
        </form>

        <div style={{ marginTop: "1rem", textAlign: "center" }}>
          <button
            type="button"
            className="btn-outline btn-sm"
            style={{ border: "none", color: "#0f4c81", cursor: "pointer" }}
            onClick={() => {
              setError("");
              setIsRegister(!isRegister);
            }}
          >
            {isRegister ? "Already have an account? Sign In" : "New Patient or Staff? Register Here"}
          </button>
        </div>

        <hr style={{ margin: "1.1rem 0", borderColor: "#e2e8f0" }} />
        <p style={{ fontSize: "0.78rem", color: "#64748b", marginBottom: "0.5rem", fontWeight: 600 }}>
          1-Click Evaluator Demo Logins:
        </p>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-sm" onClick={() => quickDemoLogin("admin_jaipur", "Admin@1234")}>
            TPA Admin
          </button>
          <button type="button" className="btn btn-accent btn-sm" onClick={() => quickDemoLogin("dr_sharma", "Staff@1234")}>
            Clinic Doctor
          </button>
          <button type="button" className="btn btn-outline btn-sm" onClick={() => quickDemoLogin("aarav_mehta", "Patient@1234")}>
            Patient
          </button>
        </div>
      </div>
    </div>
  );
}