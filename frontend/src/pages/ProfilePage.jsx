import React, { useEffect, useState } from 'react';
import { User, CheckCircle2, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/AuthContext';
import { useLanguage } from '../hooks/LanguageContext';

export function ProfilePage() {
  const { t, languages, setLanguage } = useLanguage();
  const { user, setUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [prefLang, setPrefLang] = useState(user?.preferred_language || 'en');
  const [savedMsg, setSavedMsg] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || '');
      setPrefLang(user.preferred_language || 'en');
    }
  }, [user]);

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setSavedMsg('');
    try {
      const updated = await api.updateMe({ full_name: fullName.trim(), preferred_language: prefLang });
      setUser(updated);
      setLanguage(prefLang);
      setSavedMsg('Profile updated.');
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div style={{ maxWidth: '620px' }}>
      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1rem' }}>
          <User size={22} color="#1D4ED8" />
          <h1 style={{ margin: 0, fontSize: '1.5rem' }}>{t('pages.profileTitle')}</h1>
        </div>
        {!user ? (
          <div className="alert alert-warning">{t('common.authRequired')}</div>
        ) : (
          <>
            {error && <div className="alert alert-error"><AlertCircle size={17} /><span>{error}</span></div>}
            {savedMsg && <div className="alert alert-success"><CheckCircle2 size={17} /><span>{savedMsg}</span></div>}
            <form onSubmit={handleSave}>
              <div className="form-group">
                <label className="form-label">{t('auth.email')}</label>
                <input type="text" className="form-control" value={user.email} disabled />
              </div>
              <div className="form-group">
                <label className="form-label">Role</label>
                <input type="text" className="form-control" value={user.role} disabled />
              </div>
              <div className="form-group">
                <label className="form-label">{t('auth.fullName')}</label>
                <input type="text" className="form-control" value={fullName} onChange={(e) => setFullName(e.target.value)} minLength={2} required />
              </div>
              <div className="form-group">
                <label className="form-label">{t('auth.preferredLang')}</label>
                <select className="form-control" value={prefLang} onChange={(e) => setPrefLang(e.target.value)}>
                  {languages.map((l) => (
                    <option key={l.code} value={l.code}>{l.native} ({l.label})</option>
                  ))}
                </select>
              </div>
              <button type="submit" className="btn btn-primary">{t('common.submit')}</button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
