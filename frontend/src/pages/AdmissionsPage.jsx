import { useEffect, useState } from "react";
import { LogOut, AlertCircle } from "lucide-react";
import api from "../api";

export default function AdmissionsPage({ user }) {
  const [admissions, setAdmissions] = useState([]);

  const loadAdmissions = async () => {
    const res = await api.get("/admissions/");
    setAdmissions(res.data);
  };

  useEffect(() => {
    loadAdmissions();
  }, []);

  const dischargeNow = async (id) => {
    await api.patch(`/admissions/${id}/`, {
      discharged_at: new Date().toISOString(),
      missing_discharge_flagged: false,
      tpa_claim_approved: true,
    });
    loadAdmissions();
  };

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Inpatient Admissions & TPA Billing Audit</h2>
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Patient</th>
              <th>Hospital & Ward</th>
              <th>ICD-10 Diagnosis</th>
              <th>Length of Stay</th>
              <th>Billed (INR)</th>
              <th>Discharge / Data Status</th>
              {user?.role !== "PATIENT" && <th>Action</th>}
            </tr>
          </thead>
          <tbody>
            {admissions.map((adm) => (
              <tr key={adm.id}>
                <td><strong>{adm.patient_name}</strong></td>
                <td>{adm.hospital_name} ({adm.ward_type})</td>
                <td><span className="badge badge-blue">{adm.diagnosis_icd10}</span></td>
                <td>{adm.length_of_stay_days} days</td>
                <td>₹{Number(adm.billed_amount_inr).toLocaleString("en-IN")}</td>
                <td>
                  {adm.missing_discharge_flagged ? (
                    <span className="badge badge-red"><AlertCircle size={12} /> Missing Discharge Date</span>
                  ) : adm.discharged_at ? (
                    <span className="badge badge-green">Discharged</span>
                  ) : (
                    <span className="badge badge-amber">Active Inpatient</span>
                  )}
                </td>
                {user?.role !== "PATIENT" && (
                  <td>
                    {!adm.discharged_at && (
                      <button className="btn btn-sm" onClick={() => dischargeNow(adm.id)}>
                        <LogOut size={13} /> Discharge & Close Claim
                      </button>
                    )}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}