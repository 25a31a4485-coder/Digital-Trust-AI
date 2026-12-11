import React, { useEffect, useState } from 'react';
import { ShieldAlert, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/AuthContext';
import { useLanguage } from '../hooks/LanguageContext';

export function AdminPage() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);
  const [modelStatus, setModelStatus] = useState([]);
  const [retrainMsg, setRetrainMsg] = useState('');
  const [retraining, setRetraining] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadOverview = async () => {
    setLoading(true);
    setError('');
    try {
      const [data, mData] = await Promise.all([api.adminOverview(), api.modelsStatus().catch(() => ({ models: [] }))]);
      setOverview(data);
      setModelStatus(mData.models || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRetrain = async () => {
    if (retraining) return;
    setRetraining(true);
    setError('');
    setRetrainMsg('');
    try {
      const res = await api.adminRetrainModels('all');
      setRetrainMsg(`Training completed (${res.retrained_target}); MySQL synced: ${res.mysql_synced ? 'Yes' : 'No'}.`);
      await loadOverview();
    } catch (err) {
      setError(err.message);
    } finally {
      setRetraining(false);
    }
  };

  useEffect(() => {
    if (user) {
      loadOverview();
    } else {
      setLoading(false);
    }
  }, [user]);

  const handleStatusChange = async (reportId, status) => {
    try {
      await api.adminUpdateReport(reportId, { status, reviewer_notes: `Updated by ${user?.email}` });
      await loadOverview();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <div className="card" style={{ marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <ShieldAlert size={22} color="#DC2626" />
          <h1 style={{ margin: 0, fontSize: '1.5rem' }}>{t('pages.adminTitle')}</h1>
        </div>
      </div>

      {!user && <div className="alert alert-warning">{t('common.authRequired')}</div>}
      {error && <div className="alert alert-error"><AlertCircle size={17} /><span>{error}</span></div>}
      {loading && <div className="card">{t('common.loading')}</div>}

      {overview && (
        <>
          <div className="grid-2" style={{ marginBottom: '1.25rem' }}>
            <div className="card"><small>Total Users</small><div style={{ fontSize: '1.8rem', fontWeight: 800 }}>{overview.total_users}</div></div>
            <div className="card"><small>Active Threat Indicators</small><div style={{ fontSize: '1.8rem', fontWeight: 800 }}>{overview.active_threats}</div></div>
          </div>

          <div className="card" style={{ marginBottom: '1.25rem' }}>
            <h3 style={{ marginTop: 0 }}>Community Reports Review</h3>
            {overview.reports?.length === 0 ? (
              <p>{t('common.noData')}</p>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Category</th>
                      <th>Title</th>
                      <th>Status</th>
                      <th>Update</th>
                    </tr>
                  </thead>
                  <tbody>
                    {overview.reports.map((r) => (
                      <tr key={r.id}>
                        <td>#{r.id}</td>
                        <td>{r.category}</td>
                        <td>{r.title}</td>
                        <td>{r.status}</td>
                        <td>
                          <select className="form-control" style={{ padding: '0.35rem' }} value={r.status} onChange={(e) => handleStatusChange(r.id, e.target.value)}>
                            <option value="Pending review">Pending review</option>
                            <option value="Under investigation">Under investigation</option>
                            <option value="Confirmed">Confirmed</option>
                            <option value="Rejected">Rejected</option>
                            <option value="Resolved">Resolved</option>
                          </select>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="card" style={{ marginBottom: '1.25rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.85rem' }}>
              <h3 style={{ margin: 0 }}>AI Model Training & Performance Management</h3>
              <button type="button" className="btn btn-primary" onClick={handleRetrain} disabled={retraining}>
                {retraining ? 'Training...' : 'Retrain Available Models'}
              </button>
            </div>
            {retrainMsg && <div className="alert alert-success">{retrainMsg}</div>}
            {modelStatus.length > 0 && (
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Version</th>
                      <th>Status</th>
                      <th>Samples</th>
                      <th>Accuracy</th>
                      <th>F1</th>
                    </tr>
                  </thead>
                  <tbody>
                    {modelStatus.map((m) => (
                      <tr key={m.model_name}>
                        <td style={{ fontWeight: 600 }}>{m.model_name}</td>
                        <td>{m.model_version}</td>
                        <td>{m.training_status}</td>
                        <td>{m.dataset_size || 0}</td>
                        <td>{m.accuracy != null ? `${(m.accuracy * 100).toFixed(1)}%` : 'Awaiting dataset'}</td>
                        <td>{m.f1_score != null ? m.f1_score : '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="card">
            <h3 style={{ marginTop: 0 }}>Audit Logs</h3>
            <div style={{ overflowX: 'auto' }}>
              <table className="data-table">
                <thead>
                  <tr><th>Action</th><th>Resource</th><th>IP</th><th>Time</th></tr>
                </thead>
                <tbody>
                  {(overview.audit_logs || []).map((a) => (
                    <tr key={a.id}>
                      <td>{a.action}</td>
                      <td>{a.resource_type} #{a.resource_id || '-'}</td>
                      <td>{a.ip_address}</td>
                      <td>{new Date(a.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
