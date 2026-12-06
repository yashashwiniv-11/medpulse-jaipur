import { useEffect, useState } from "react";
import { FilePlus2, Paperclip } from "lucide-react";
import api from "../api";

export default function PrescriptionsPage({ user }) {
  const [prescriptions, setPrescriptions] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [appointmentId, setAppointmentId] = useState("");
  const [diagnosisRaw, setDiagnosisRaw] = useState("");
  const [medName, setMedName] = useState("");
  const [dosage, setDosage] = useState("1-0-1");
  const [days, setDays] = useState(5);
  const [notes, setNotes] = useState("");
  const [labFile, setLabFile] = useState(null);
  const [error, setError] = useState("");

  const loadData = async () => {
    const [rxRes, apptRes] = await Promise.all([
      api.get("/prescriptions/"),
      api.get("/appointments/"),
    ]);
    setPrescriptions(rxRes.data);
    const unprescribed = apptRes.data.filter((a) => !a.prescription);
    setAppointments(unprescribed);
    if (unprescribed.length && !appointmentId) {
      setAppointmentId(unprescribed[0].id);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleIssueRx = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const formData = new FormData();
      formData.append("appointment", appointmentId);
      formData.append("prescribed_by", user.username);
      formData.append("diagnosis_raw", diagnosisRaw);
      formData.append("medications", JSON.stringify([{ name: medName, dosage, days: Number(days) }]));
      formData.append("clinical_notes", notes);
      if (labFile) {
        formData.append("lab_report_file", labFile);
      }

      await api.post("/prescriptions/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setDiagnosisRaw("");
      setMedName("");
      setNotes("");
      setLabFile(null);
      loadData();
    } catch (err) {
      setError(JSON.stringify(err.response?.data?.errors || "Could not issue e-prescription."));
    }
  };

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>E-Prescriptions & Diagnostic Lab Attachments</h2>
      {error && <div className="alert-error">{error}</div>}

      {user?.role !== "PATIENT" && (
        <div className="card">
          <h3 style={{ marginBottom: "0.75rem" }}>Issue Digital E-Prescription & Upload Lab Scan</h3>
          {appointments.length === 0 ? (
            <p style={{ color: "#64748b", fontSize: "0.9rem" }}>
              All existing appointments already have prescriptions. Book a new appointment to issue another.
            </p>
          ) : (
            <form onSubmit={handleIssueRx}>
              <div className="form-grid">
                <div className="form-group">
                  <label>Select Pending Appointment</label>
                  <select value={appointmentId} onChange={(e) => setAppointmentId(e.target.value)} required>
                    {appointments.map((a) => (
                      <option key={a.id} value={a.id}>
                        #{a.id} — {a.patient_name} ({a.hospital_name})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label>Clinical Diagnosis (Free Text)</label>
                  <input
                    required
                    placeholder="e.g., viral fever / dengue"
                    value={diagnosisRaw}
                    onChange={(e) => setDiagnosisRaw(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label>Medication Name</label>
                  <input
                    required
                    placeholder="e.g., Paracetamol 650mg"
                    value={medName}
                    onChange={(e) => setMedName(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label>Dosage Schedule</label>
                  <input required value={dosage} onChange={(e) => setDosage(e.target.value)} />
                </div>

                <div className="form-group">
                  <label>Duration (Days)</label>
                  <input type="number" min={1} max={90} value={days} onChange={(e) => setDays(e.target.value)} />
                </div>

                <div className="form-group">
                  <label>Attach Lab Report (PDF / Image)</label>
                  <input type="file" accept=".pdf,.png,.jpg,.jpeg" onChange={(e) => setLabFile(e.target.files[0])} />
                </div>
              </div>

              <div className="form-group">
                <label>Clinical Notes</label>
                <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
              </div>

              <button className="btn btn-accent" type="submit">
                <FilePlus2 size={16} /> Issue E-Prescription
              </button>
            </form>
          )}
        </div>
      )}

      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>Issued E-Prescriptions</h3>
        <table>
          <thead>
            <tr>
              <th>Patient</th>
              <th>Hospital</th>
              <th>Normalized ICD-10</th>
              <th>Medications</th>
              <th>Lab Report</th>
            </tr>
          </thead>
          <tbody>
            {prescriptions.map((rx) => (
              <tr key={rx.id}>
                <td><strong>{rx.patient_name}</strong></td>
                <td>{rx.hospital_name}</td>
                <td><span className="badge badge-blue">{rx.diagnosis_icd10}</span></td>
                <td>
                  {rx.medications.map((m, i) => (
                    <div key={i}>{m.name} — <strong>{m.dosage}</strong> ({m.days}d)</div>
                  ))}
                </td>
                <td>
                  {rx.lab_report_file ? (
                    <a href={rx.lab_report_file} target="_blank" rel="noreferrer" className="btn btn-outline btn-sm">
                      <Paperclip size={13} /> View File
                    </a>
                  ) : (
                    <span style={{ color: "#94a3b8", fontSize: "0.82rem" }}>None</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}