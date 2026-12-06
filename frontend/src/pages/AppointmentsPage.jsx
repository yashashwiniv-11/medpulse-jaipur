import { useEffect, useState } from "react";
import { Plus, Search, Trash2, CheckCircle } from "lucide-react";
import api from "../api";

export default function AppointmentsPage({ user }) {
  const [appointments, setAppointments] = useState([]);
  const [hospitals, setHospitals] = useState([]);
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState("");
  const [hospitalFilter, setHospitalFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    patient: "",
    hospital: "",
    doctor_name: "Dr. Rohan Sharma",
    department: "General Medicine",
    scheduled_at: "",
    raw_symptoms_text: "",
  });

  const loadData = async () => {
    try {
      const params = {};
      if (search) params.search = search;
      if (hospitalFilter) params.hospital = hospitalFilter;
      if (statusFilter) params.status = statusFilter;

      const [apptRes, hospRes, patRes] = await Promise.all([
        api.get("/appointments/", { params }),
        api.get("/hospitals/"),
        api.get("/patients/"),
      ]);
      setAppointments(apptRes.data);
      setHospitals(hospRes.data);
      setPatients(patRes.data);
      if (patRes.data.length && !form.patient) {
        setForm((prev) => ({
          ...prev,
          patient: patRes.data[0].id,
          hospital: hospRes.data[0]?.id || "",
        }));
      }
    } catch {
      setError("Failed to load appointments.");
    }
  };

  useEffect(() => {
    loadData();
  }, [search, hospitalFilter, statusFilter]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/appointments/", form);
      setForm({ ...form, raw_symptoms_text: "" });
      loadData();
    } catch (err) {
      setError(JSON.stringify(err.response?.data?.errors || "Validation failed."));
    }
  };

  const handleStatusUpdate = async (id, newStatus) => {
    await api.patch(`/appointments/${id}/`, { status: newStatus });
    loadData();
  };

  const handleDelete = async (id) => {
    await api.delete(`/appointments/${id}/`);
    loadData();
  };

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>OPD Clinic Appointments & ICD-10 Symptom Triage</h2>

      {error && <div className="alert-error">{error}</div>}

      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>Book New OPD Appointment</h3>
        <form onSubmit={handleCreate}>
          <div className="form-grid">
            <div className="form-group">
              <label>Patient (Master UHID)</label>
              <select
                required
                value={form.patient}
                onChange={(e) => setForm({ ...form, patient: e.target.value })}
              >
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.full_name} ({p.master_uhid})
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Jaipur Network Hospital</label>
              <select
                required
                value={form.hospital}
                onChange={(e) => setForm({ ...form, hospital: e.target.value })}
              >
                {hospitals.map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.name} ({h.zone})
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Consulting Doctor</label>
              <input
                required
                minLength={3}
                value={form.doctor_name}
                onChange={(e) => setForm({ ...form, doctor_name: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label>Department</label>
              <input
                required
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label>Appointment Date & Time</label>
              <input
                type="datetime-local"
                required
                value={form.scheduled_at}
                onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label>Chief Complaint / Free-Text Symptoms</label>
              <input
                required
                placeholder="e.g., uncontrolled high sugar or chest pain"
                value={form.raw_symptoms_text}
                onChange={(e) => setForm({ ...form, raw_symptoms_text: e.target.value })}
              />
            </div>
          </div>

          <button className="btn" type="submit">
            <Plus size={16} /> Book Appointment
          </button>
        </form>
      </div>

      <div className="card">
        <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginBottom: "1rem", alignItems: "center" }}>
          <div style={{ position: "relative", flex: 1, minWidth: 220 }}>
            <input
              style={{ width: "100%" }}
              placeholder="Search patient, doctor, symptom, or ICD-10 code..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select value={hospitalFilter} onChange={(e) => setHospitalFilter(e.target.value)}>
            <option value="">All 4 Jaipur Hospitals</option>
            {hospitals.map((h) => (
              <option key={h.code} value={h.code}>{h.name}</option>
            ))}
          </select>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="SCHEDULED">Scheduled</option>
            <option value="COMPLETED">Completed</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
        </div>

        <table>
          <thead>
            <tr>
              <th>Patient & UHID</th>
              <th>Hospital & Doctor</th>
              <th>Free-Text Symptoms</th>
              <th>Auto-Mapped ICD-10</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {appointments.map((a) => (
              <tr key={a.id}>
                <td>
                  <strong>{a.patient_name}</strong><br />
                  <small style={{ color: "#64748b" }}>{a.master_uhid}</small>
                </td>
                <td>
                  {a.hospital_name}<br />
                  <small style={{ color: "#64748b" }}>{a.doctor_name} • {a.department}</small>
                </td>
                <td>{a.raw_symptoms_text}</td>
                <td>
                  <span className={`badge ${a.needs_coding_review ? "badge-amber" : "badge-blue"}`}>
                    {a.normalized_icd10}
                  </span>
                </td>
                <td>
                  <span className={`badge ${a.status === "COMPLETED" ? "badge-green" : "badge-amber"}`}>
                    {a.status}
                  </span>
                </td>
                <td style={{ display: "flex", gap: "0.4rem" }}>
                  {user?.role !== "PATIENT" && a.status === "SCHEDULED" && (
                    <button
                      className="btn btn-accent btn-sm"
                      title="Mark Completed"
                      onClick={() => handleStatusUpdate(a.id, "COMPLETED")}
                    >
                      <CheckCircle size={14} />
                    </button>
                  )}
                  <button className="btn btn-danger btn-sm" title="Delete" onClick={() => handleDelete(a.id)}>
                    <Trash2 size={14} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}