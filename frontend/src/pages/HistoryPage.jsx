import React, { useEffect, useState } from 'react';
import { History, Trash2, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/AuthContext';
import { useLanguage } from '../hooks/LanguageContext';
import { riskBadgeClass } from '../components/RiskResultPanel';
import { DatabaseStatusBanner } from '../components/DatabaseStatusBanner';
import { ModuleGuideCard } from '../components/ModuleGuideCard';

export function HistoryPage() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadHistory = async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await api.history();
      setScans(res.scans || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [user]);

  const handleDelete = async (id) => {
    try {
      await api.deleteHistoryItem(id);
      setScans((prev) => prev.filter((s) => s.id !== id));
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <div className="card" style={{ marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <History size={22} color="#1D4ED8" />
          <h1 style={{ margin: 0, fontSize: '1.5rem' }}>{t('pages.historyTitle')}</h1>
        </div>
      </div>

      <DatabaseStatusBanner />

      <ModuleGuideCard guideKey="history" />

      {!user && <div className="alert alert-warning">{t('common.authRequired')}</div>}
      {error && (
        <div className="alert alert-error">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      {user && (
        <div className="card">
          {loading ? (
            <p>{t('common.loading')}</p>
          ) : scans.length === 0 ? (
            <p style={{ color: 'var(--slate-500)' }}>{t('common.noData')}</p>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Module</th>
                    <th>Summary</th>
                    <th>Risk</th>
                    <th>Date</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {scans.map((s) => (
                    <tr key={s.id}>
                      <td>#{s.id}</td>
                      <td style={{ fontWeight: 600 }}>{s.module_type}</td>
                      <td style={{ maxWidth: '280px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{s.input_summary}</td>
                      <td><span className={riskBadgeClass(s.risk_level)}>{s.risk_level || 'Pending'}</span></td>
                      <td>{new Date(s.created_at).toLocaleString()}</td>
                      <td>
                        <button type="button" className="btn btn-outline" style={{ padding: '0.3rem 0.55rem' }} onClick={() => handleDelete(s.id)}>
                          <Trash2 size={14} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
