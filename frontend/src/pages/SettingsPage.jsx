import React, { useEffect, useState } from 'react';
import { Settings, Database, Server } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';

export function SettingsPage() {
  const { t, language, setLanguage, languages } = useLanguage();
  const [health, setHealth] = useState(null);
  const [dbHealth, setDbHealth] = useState(null);
  const [dbError, setDbError] = useState('');

  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
    api.dbHealth()
      .then(setDbHealth)
      .catch((err) => setDbError(err.message));
  }, []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.85rem' }}>
          <Settings size={22} color="#1D4ED8" />
          <h1 style={{ margin: 0, fontSize: '1.5rem' }}>{t('pages.settingsTitle')}</h1>
        </div>
        <div className="form-group" style={{ maxWidth: '340px' }}>
          <label className="form-label">{t('auth.preferredLang')}</label>
          <select className="form-control" value={language} onChange={(e) => setLanguage(e.target.value)}>
            {languages.map((l) => (
              <option key={l.code} value={l.code}>{l.native} ({l.label})</option>
            ))}
          </select>
        </div>
      </div>

      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.75rem' }}>
          <Database size={20} color="#0D9488" />
          <h3 style={{ margin: 0 }}>MySQL Database Health (digital_trust_db)</h3>
        </div>
        {dbHealth ? (
          <div style={{ fontSize: '0.9rem' }}>
            <div><strong>Status:</strong> Connected (MySQL {dbHealth.mysql_version})</div>
            <div><strong>Tables Ready:</strong> {dbHealth.tables_found} / {dbHealth.required_tables_count}</div>
          </div>
        ) : (
          <div className="alert alert-error" style={{ marginBottom: 0 }}>
            {dbError || 'Checking database health...'}
          </div>
        )}
      </div>

      {health && (
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.75rem' }}>
            <Server size={20} color="#1D4ED8" />
            <h3 style={{ margin: 0 }}>External Service & API Configuration Status</h3>
          </div>
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr><th>Service</th><th>Configured</th><th>Provider / Mode</th><th>Status Details</th></tr>
              </thead>
              <tbody>
                {Object.entries(health.external_services || {}).map(([name, info]) => (
                  <tr key={name}>
                    <td style={{ fontWeight: 600 }}>{name}</td>
                    <td>{info.configured ? 'Yes' : 'No (Local mode)'}</td>
                    <td>{info.provider}</td>
                    <td>{info.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
