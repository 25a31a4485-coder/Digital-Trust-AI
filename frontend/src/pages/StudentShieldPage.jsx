import React, { useState } from 'react';
import { GraduationCap, Search, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { RiskResultPanel } from '../components/RiskResultPanel';

export function StudentShieldPage() {
  const { t, language } = useLanguage();
  const [text, setText] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    if (text.trim().length < 10) {
      setError(t('common.requiredField'));
      return;
    }
    setLoading(true);
    try {
      const res = await api.analyzeStudentOffer({ text: text.trim(), output_language: language });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div
        className="module-banner"
        style={{
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(29, 78, 216, 0.82), rgba(13, 148, 136, 0.78)), url('https://images.unsplash.com/photo-1523240795612-9a054b0db644?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <GraduationCap size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('studentShield.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('studentShield.subtitle')}</p>
        </div>
      </div>

      <div className="card">
        <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', marginBottom: '0.95rem' }}>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => setText('Congratulations! You have been selected for a Google Internship. Pay ₹500 registration fees to confirm your seat within 2 hours at http://google-intern-confirm.xyz/pay')}
          >
            {t('studentShield.sampleFake')}
          </button>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => setText('AICTE National Internship Portal invites B.Tech students for summer internships. Apply free of cost at https://internship.aicte-india.org/')}
          >
            {t('studentShield.sampleGenuine')}
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem' }}>
              <label className="form-label" style={{ margin: 0 }}>{t('studentShield.title')}</label>
              <VoiceInputButton onTranscript={(chunk) => setText((p) => (p ? `${p} ${chunk}` : chunk))} disabled={loading} />
            </div>
            <textarea
              className="form-control"
              placeholder={t('studentShield.placeholder')}
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
          </div>

          {error && (
            <div className="alert alert-error">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{error}</span>
            </div>
          )}

          <button type="submit" className="btn btn-primary" disabled={loading}>
            <Search size={16} />
            <span>{loading ? t('common.analyzing') : t('common.analyze')}</span>
          </button>
        </form>
      </div>

      {result && (
        <>
          <div className="card" style={{ marginTop: '1.15rem' }}>
            <div className="grid-4" style={{ gap: '0.75rem' }}>
              <div><small style={{ color: 'var(--slate-500)' }}>Category</small><div style={{ fontWeight: 700 }}>{result.category_prediction}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>{t('studentShield.claimedOrg')}</small><div style={{ fontWeight: 700 }}>{result.claimed_organization || 'None identified'}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>{t('studentShield.paymentDetected')}</small><div style={{ fontWeight: 700 }}>{result.payment_request_detected ? (result.payment_amount_text || 'Yes') : 'No'}</div></div>
              <div>
                <small style={{ color: 'var(--slate-500)' }}>{t('studentShield.domainVerified')}</small>
                <div style={{ fontWeight: 700 }}>
                  {result.official_domain_verified === true ? 'Verified Official Domain' : result.official_domain_verified === false ? 'Mismatch / Unverified' : 'No URL Checked'}
                </div>
              </div>
            </div>
            {result.suspicious_indicators?.length > 0 && (
              <ul style={{ margin: '0.85rem 0 0', paddingLeft: '1.2rem', fontSize: '0.88rem' }}>
                {result.suspicious_indicators.map((ind, i) => <li key={i}>{ind}</li>)}
              </ul>
            )}
          </div>
          <RiskResultPanel risk={result.risk_assessment} explanations={result.explanations} evidence={result.evidence} />
        </>
      )}
    </div>
  );
}
