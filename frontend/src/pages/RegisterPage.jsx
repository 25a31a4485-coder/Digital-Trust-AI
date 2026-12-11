import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { UserPlus, AlertCircle } from 'lucide-react';
import { useAuth } from '../hooks/AuthContext';
import { useLanguage } from '../hooks/LanguageContext';
import { DatabaseStatusBanner } from '../components/DatabaseStatusBanner';

export function RegisterPage() {
  const { register } = useAuth();
  const { t, languages, language, setLanguage } = useLanguage();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [preferredLanguage, setPreferredLanguage] = useState(language);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (loading) return;
    setError('');
    if (fullName.trim().length < 2 || !email.trim() || password.length < 8) {
      setError('Full name (2+ chars), valid email, and password (8+ chars) are required.');
      return;
    }
    setLoading(true);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        preferred_language: preferredLanguage,
      });
      setLanguage(preferredLanguage);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: '480px', margin: '1.5rem auto' }}>
      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1rem' }}>
          <UserPlus size={22} color="#0D9488" />
          <h1 style={{ margin: 0, fontSize: '1.35rem' }}>{t('auth.registerTitle')}</h1>
        </div>
        <DatabaseStatusBanner compact />
        {error && (
          <div className="alert alert-error">
            <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
            <span>{error}</span>
          </div>
        )}
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">{t('auth.fullName')}</label>
            <input type="text" className="form-control" value={fullName} onChange={(e) => setFullName(e.target.value)} required minLength={2} />
          </div>
          <div className="form-group">
            <label className="form-label">{t('auth.email')}</label>
            <input type="email" className="form-control" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div className="form-group">
            <label className="form-label">{t('auth.password')}</label>
            <input type="password" className="form-control" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
          </div>
          <div className="form-group">
            <label className="form-label">{t('auth.preferredLang')}</label>
            <select className="form-control" value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value)}>
              {languages.map((l) => (
                <option key={l.code} value={l.code}>{l.native} ({l.label})</option>
              ))}
            </select>
          </div>
          <button type="submit" className="btn btn-teal" style={{ width: '100%' }} disabled={loading}>
            {loading ? t('common.loading') : t('nav.register')}
          </button>
        </form>
        <p style={{ marginTop: '1rem', textAlign: 'center', fontSize: '0.88rem' }}>
          <Link to="/login">{t('auth.hasAccount')}</Link>
        </p>
      </div>
    </div>
  );
}
