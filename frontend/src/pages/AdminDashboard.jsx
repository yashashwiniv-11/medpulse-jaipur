import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { Activity, BedDouble, RefreshCw, GitMerge, AlertTriangle } from "lucide-react";
import api from "../api";

export default function AdminDashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/analytics/dashboard/")
      .then((res) => setData(res.data))
      .catch(() => setError("Unable to load TPA analytics. Ensure you are logged in as Staff or Admin."));
  }, []);

  if (error) return <div className="alert-error">{error}</div>;
  if (!data) return <div className="card">Loading clinical KPIs across 4 Jaipur hospitals...</div>;

  const { kpis, hospital_breakdown, deduplication_logs } = data;

  return (
    <div>
      <h2 style={{ marginBottom: "0.3rem" }}>Jaipur TPA Clinical & Network Operations Dashboard</h2>
      <p style={{ color: "#64748b", fontSize: "0.9rem", marginBottom: "1.25rem" }}>
        Real-time utilization, readmission risk, and automated multi-hospital data hygiene telemetry
      </p>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label"><Activity size={14} /> Avg Length of Stay (ALOS)</div>
          <div className="kpi-value">{kpis.average_length_of_stay_days} days</div>
          <div className="kpi-sub">Excludes {kpis.missing_discharge_anomalies} missing-discharge anomaly</div>
        </div>

        <div className="kpi-card accent">
          <div className="kpi-label"><BedDouble size={14} /> Network Bed Occupancy</div>
          <div className="kpi-value">{kpis.bed_occupancy_rate_pct}%</div>
          <div className="kpi-sub">{kpis.active_inpatients} active inpatients / {kpis.total_network_beds} beds</div>
        </div>

        <div className="kpi-card danger">
          <div className="kpi-label"><RefreshCw size={14} /> 30-Day Readmission Rate</div>
          <div className="kpi-value">{kpis.readmission_30d_rate_pct}%</div>
          <div className="kpi-sub">Tracked across deduplicated Master UHIDs</div>
        </div>

        <div className="kpi-card warning">
          <div className="kpi-label"><GitMerge size={14} /> Duplicate IDs Merged</div>
          <div className="kpi-value">{kpis.duplicates_merged_count}</div>
          <div className="kpi-sub">{kpis.pending_icd10_reviews} free-text diagnoses awaiting review</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginBottom: "1rem" }}>Billed Claims Volume by Jaipur Hospital (INR)</h3>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={hospital_breakdown}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="code" />
                <YAxis />
                <Tooltip formatter={(val) => `₹${Number(val).toLocaleString("en-IN")}`} />
                <Bar dataKey="total_billed_inr" fill="#0f4c81" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: "0.75rem" }}>Hospital Bed Capacity & Zone Breakdown</h3>
          <table>
            <thead>
              <tr>
                <th>Hospital</th>
                <th>Zone</th>
                <th>Occupancy</th>
                <th>Billed (INR)</th>
              </tr>
            </thead>
            <tbody>
              {hospital_breakdown.map((h) => (
                <tr key={h.code}>
                  <td><strong>{h.name}</strong><br /><small style={{ color: "#64748b" }}>{h.code}</small></td>
                  <td>{h.zone}</td>
                  <td>{h.active_inpatients}/{h.total_beds} ({h.occupancy_pct}%)</td>
                  <td>₹{h.total_billed_inr.toLocaleString("en-IN")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginBottom: "0.5rem", display: "flex", alignItems: "center", gap: "0.4rem" }}>
          <AlertTriangle size={18} color="#d97706" /> Cross-Hospital Patient Deduplication Audit Log
        </h3>
        <p style={{ fontSize: "0.85rem", color: "#64748b", marginBottom: "0.9rem" }}>
          Patients registered twice under separate hospital IDs are automatically consolidated into a single Master UHID.
        </p>
        <table>
          <thead>
            <tr>
              <th>Master UHID</th>
              <th>Canonical Patient</th>
              <th>Source Hospital</th>
              <th>Discarded Duplicate ID</th>
              <th>Resolution Rule</th>
            </tr>
          </thead>
          <tbody>
            {deduplication_logs.map((log) => (
              <tr key={log.id}>
                <td><span className="badge badge-blue">{log.master_uhid}</span></td>
                <td><strong>{log.master_name}</strong></td>
                <td>{log.hospital_name}</td>
                <td><code>{log.discarded_legacy_id}</code></td>
                <td>{log.match_reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}