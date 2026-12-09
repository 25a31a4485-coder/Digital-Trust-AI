import React, { useEffect, useState } from 'react';
import { ShieldAlert, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/AuthContext';
import { useLanguage } from '../hooks/LanguageContext';

export function AdminPage() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadOverview = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.adminOverview();
      setOverview(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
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
