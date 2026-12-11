import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity, ShieldAlert, Newspaper, Mic, Link2, Image, GraduationCap, Flag, AlertTriangle, RefreshCw, Users
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { riskBadgeClass } from '../components/RiskResultPanel';
import { DatabaseStatusBanner } from '../components/DatabaseStatusBanner';
import { ModuleGuideCard } from '../components/ModuleGuideCard';

const CHART_COLORS = ['#059669', '#D97706', '#DC2626', '#7F1D1D', '#64748B'];

export function DashboardPage() {
  const { t } = useLanguage();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadStats = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.dashboardStats();
      setStats(data);
    } catch (err) {
      setError(err.message || t('common.dbError'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  const statCards = stats ? [
    { label: t('dashboard.totalScans'), value: stats.total_scans, icon: Activity, color: '#1D4ED8' },
    { label: t('dashboard.threatsDetected'), value: stats.potential_threats_detected, icon: ShieldAlert, color: '#DC2626' },
    { label: t('dashboard.newsCount'), value: stats.news_analysis_count, icon: Newspaper, color: '#0D9488' },
    { label: t('dashboard.audioCount'), value: stats.audio_analysis_count, icon: Mic, color: '#2563EB' },
    { label: t('dashboard.linksCount'), value: stats.phishing_urls_count, icon: Link2, color: '#1E40AF' },
    { label: t('dashboard.mediaCount'), value: stats.deepfake_media_count, icon: Image, color: '#0F766E' },
    { label: t('dashboard.studentCount'), value: stats.student_scam_count, icon: GraduationCap, color: '#1D4ED8' },
    { label: t('dashboard.communityCount'), value: stats.community_reports_count, icon: Flag, color: '#D97706' },
    { label: 'Registered Users', value: stats.registered_users_count ?? 0, icon: Users, color: '#059669' },
  ] : [];

  return (
    <div>
      <div
        className="module-banner"
        style={{
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(29, 78, 216, 0.82)), url('https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h1 style={{ margin: '0 0 0.35rem', fontSize: '1.65rem' }}>{t('dashboard.title')}</h1>
            <p style={{ margin: 0, color: '#CBD5E1', fontSize: '0.92rem' }}>{t('dashboard.subtitle')}</p>
          </div>
          <button type="button" className="btn btn-outline" onClick={loadStats} disabled={loading}>
            <RefreshCw size={15} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      <DatabaseStatusBanner />

      <ModuleGuideCard guideKey="dashboard" />

      {error && (
        <div className="alert alert-error">
          <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong>{t('common.errorPrefix')}:</strong> {error}
          </div>
        </div>
      )}

      {loading && <div className="card">{t('common.loading')}</div>}

      {!loading && stats && (
        <>

          <div className="grid-4" style={{ marginBottom: '1.5rem' }}>
            {statCards.map((c) => {
              const Icon = c.icon;
              return (
                <div key={c.label} className="card">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                    <span style={{ fontSize: '0.82rem', color: 'var(--slate-600)', fontWeight: 600 }}>{c.label}</span>
                    <Icon size={18} color={c.color} />
                  </div>
                  <div style={{ fontSize: '1.85rem', fontWeight: 800, color: 'var(--navy-900)' }}>{c.value}</div>
                </div>
              );
            })}
          </div>

          <div className="grid-2" style={{ marginBottom: '1.5rem' }}>
                <div className="card" style={{ marginBottom: '1.5rem' }}>
            <h3 style={{ margin: '0 0 0.85rem' }}>AI Model Training Status</h3>
            {stats.model_training_summary?.length > 0 ? (
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Status</th>
                      <th>Dataset</th>
                      <th>Samples</th>
                      <th>Accuracy</th>
                      <th>F1 Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.model_training_summary.map((m) => (
                      <tr key={m.model_name}>
                        <td style={{ fontWeight: 600 }}>{m.model_name}</td>
                        <td>
                          <span className={`badge ${m.artifact_available ? 'badge-low' : 'badge-inconclusive'}`}>
                            {m.training_status}
                          </span>
                        </td>
                        <td style={{ maxWidth: '280px' }}>{m.dataset_name}</td>
                        <td>{m.dataset_size || 0}</td>
                        <td>{m.accuracy != null ? `${(m.accuracy * 100).toFixed(1)}%` : 'Inconclusive'}</td>
                        <td>{m.f1_score != null ? m.f1_score : '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
            )}
          </div>

          <div className="card">
              <h3 style={{ margin: '0 0 1rem' }}>{t('dashboard.moduleBreakdown')}</h3>
              {stats.module_breakdown?.length > 0 ? (
                <div style={{ width: '100%', height: 260 }}>
                  <ResponsiveContainer>
                    <BarChart data={stats.module_breakdown}>
                      <XAxis dataKey="module_type" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#1D4ED8" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
              )}
            </div>

                <div className="card" style={{ marginBottom: '1.5rem' }}>
            <h3 style={{ margin: '0 0 0.85rem' }}>AI Model Training Status</h3>
            {stats.model_training_summary?.length > 0 ? (
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Status</th>
                      <th>Dataset</th>
                      <th>Samples</th>
                      <th>Accuracy</th>
                      <th>F1 Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.model_training_summary.map((m) => (
                      <tr key={m.model_name}>
                        <td style={{ fontWeight: 600 }}>{m.model_name}</td>
                        <td>
                          <span className={`badge ${m.artifact_available ? 'badge-low' : 'badge-inconclusive'}`}>
                            {m.training_status}
                          </span>
                        </td>
                        <td style={{ maxWidth: '280px' }}>{m.dataset_name}</td>
                        <td>{m.dataset_size || 0}</td>
                        <td>{m.accuracy != null ? `${(m.accuracy * 100).toFixed(1)}%` : 'Inconclusive'}</td>
                        <td>{m.f1_score != null ? m.f1_score : '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
            )}
          </div>

          <div className="card">
              <h3 style={{ margin: '0 0 1rem' }}>{t('dashboard.riskDistribution')}</h3>
              {stats.risk_distribution?.length > 0 ? (
                <div style={{ width: '100%', height: 260 }}>
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie data={stats.risk_distribution} dataKey="count" nameKey="risk_level" cx="50%" cy="50%" outerRadius={90} label>
                        {stats.risk_distribution.map((entry, idx) => (
                          <Cell key={entry.risk_level} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
              )}
            </div>
          </div>

          <div className="grid-2" style={{ marginBottom: '1.5rem' }}>
                <div className="card" style={{ marginBottom: '1.5rem' }}>
            <h3 style={{ margin: '0 0 0.85rem' }}>AI Model Training Status</h3>
            {stats.model_training_summary?.length > 0 ? (
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Status</th>
                      <th>Dataset</th>
                      <th>Samples</th>
                      <th>Accuracy</th>
                      <th>F1 Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.model_training_summary.map((m) => (
                      <tr key={m.model_name}>
                        <td style={{ fontWeight: 600 }}>{m.model_name}</td>
                        <td>
                          <span className={`badge ${m.artifact_available ? 'badge-low' : 'badge-inconclusive'}`}>
                            {m.training_status}
                          </span>
                        </td>
                        <td style={{ maxWidth: '280px' }}>{m.dataset_name}</td>
                        <td>{m.dataset_size || 0}</td>
                        <td>{m.accuracy != null ? `${(m.accuracy * 100).toFixed(1)}%` : 'Inconclusive'}</td>
                        <td>{m.f1_score != null ? m.f1_score : '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
            )}
          </div>

          <div className="card">
              <h3 style={{ margin: '0 0 0.85rem' }}>{t('dashboard.recentScans')}</h3>
              {stats.recent_scans?.length > 0 ? (
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Module</th>
                        <th>Summary</th>
                        <th>Risk</th>
                      </tr>
                    </thead>
                    <tbody>
                      {stats.recent_scans.map((s) => (
                        <tr key={s.id}>
                          <td style={{ fontWeight: 600 }}>{s.module_type}</td>
                          <td style={{ maxWidth: '240px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{s.input_summary}</td>
                          <td><span className={riskBadgeClass(s.risk_level)}>{s.risk_level || 'Pending'}</span></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
              )}
            </div>

                <div className="card" style={{ marginBottom: '1.5rem' }}>
            <h3 style={{ margin: '0 0 0.85rem' }}>AI Model Training Status</h3>
            {stats.model_training_summary?.length > 0 ? (
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Status</th>
                      <th>Dataset</th>
                      <th>Samples</th>
                      <th>Accuracy</th>
                      <th>F1 Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.model_training_summary.map((m) => (
                      <tr key={m.model_name}>
                        <td style={{ fontWeight: 600 }}>{m.model_name}</td>
                        <td>
                          <span className={`badge ${m.artifact_available ? 'badge-low' : 'badge-inconclusive'}`}>
                            {m.training_status}
                          </span>
                        </td>
                        <td style={{ maxWidth: '280px' }}>{m.dataset_name}</td>
                        <td>{m.dataset_size || 0}</td>
                        <td>{m.accuracy != null ? `${(m.accuracy * 100).toFixed(1)}%` : 'Inconclusive'}</td>
                        <td>{m.f1_score != null ? m.f1_score : '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
            )}
          </div>

          <div className="card">
              <h3 style={{ margin: '0 0 0.85rem' }}>{t('dashboard.recentActivity')}</h3>
              {stats.recent_activity?.length > 0 ? (
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Action</th>
                        <th>Resource</th>
                        <th>Time</th>
                      </tr>
                    </thead>
                    <tbody>
                      {stats.recent_activity.map((a) => (
                        <tr key={a.id}>
                          <td style={{ fontWeight: 600 }}>{a.action}</td>
                          <td>{a.resource_type} #{a.resource_id || '-'}</td>
                          <td>{new Date(a.created_at).toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
              )}
            </div>
          </div>
        </>
      )}

          <div className="card" style={{ marginBottom: '1.5rem' }}>
            <h3 style={{ margin: '0 0 0.85rem' }}>AI Model Training Status</h3>
            {stats.model_training_summary?.length > 0 ? (
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Status</th>
                      <th>Dataset</th>
                      <th>Samples</th>
                      <th>Accuracy</th>
                      <th>F1 Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.model_training_summary.map((m) => (
                      <tr key={m.model_name}>
                        <td style={{ fontWeight: 600 }}>{m.model_name}</td>
                        <td>
                          <span className={`badge ${m.artifact_available ? 'badge-low' : 'badge-inconclusive'}`}>
                            {m.training_status}
                          </span>
                        </td>
                        <td style={{ maxWidth: '280px' }}>{m.dataset_name}</td>
                        <td>{m.dataset_size || 0}</td>
                        <td>{m.accuracy != null ? `${(m.accuracy * 100).toFixed(1)}%` : 'Inconclusive'}</td>
                        <td>{m.f1_score != null ? m.f1_score : '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p style={{ color: 'var(--slate-500)', margin: 0 }}>{t('common.noData')}</p>
            )}
          </div>

          <div className="card">
        <h3 style={{ margin: '0 0 0.85rem' }}>{t('dashboard.quickActions')}</h3>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.6rem' }}>
          <Link to="/fake-news" className="btn btn-outline">{t('nav.fakeNews')}</Link>
          <Link to="/deepfake-audio" className="btn btn-outline">{t('nav.deepfakeAudio')}</Link>
          <Link to="/scam-links" className="btn btn-outline">{t('nav.scamLinks')}</Link>
          <Link to="/deepfake-image" className="btn btn-outline">{t('nav.deepfakeImage')}</Link>
          <Link to="/deepfake-video" className="btn btn-outline">{t('nav.deepfakeVideo')}</Link>
          <Link to="/qr-scanner" className="btn btn-outline">{t('nav.qrScanner')}</Link>
          <Link to="/fact-checking" className="btn btn-outline">{t('nav.factChecking')}</Link>
          <Link to="/studentshield" className="btn btn-primary">{t('nav.studentShield')}</Link>
          <Link to="/assistant" className="btn btn-teal">{t('nav.assistant')}</Link>
          <Link to="/community" className="btn btn-outline">{t('nav.community')}</Link>
        </div>
      </div>
    </div>
  );
}
