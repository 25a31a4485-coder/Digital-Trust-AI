import React, { useState } from 'react';
import { Link2, Search, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { RiskResultPanel } from '../components/RiskResultPanel';
import { ModuleGuideCard } from '../components/ModuleGuideCard';
import { MODULE_GUIDES } from '../data/moduleGuides';

export function ScamLinksPage() {
  const { t, language } = useLanguage();
  const [url, setUrl] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    if (!url.trim()) {
      setError(t('common.requiredField'));
      return;
    }
    setLoading(true);
    try {
      const res = await api.analyzeLink({ url: url.trim(), output_language: language });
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
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(30, 64, 175, 0.82)), url('https://images.unsplash.com/photo-1563986768609-322da13575f3?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <Link2 size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('links.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('links.subtitle')}</p>
        </div>
      </div>

      <ModuleGuideCard
        guideKey="scamLinks"
        onTryExample={() => {
          setError('');
          setUrl(MODULE_GUIDES.scamLinks.example.value);
        }}
      />

      <div className="card">
        <form onSubmit={handleAnalyze}>
          <div className="form-group">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem' }}>
              <label className="form-label" style={{ margin: 0 }}>URL</label>
              <VoiceInputButton onTranscript={(chunk) => setUrl(chunk.replace(/\s+/g, ''))} disabled={loading} />
            </div>
            <input
              type="text"
              className="form-control"
              placeholder={t('links.placeholder')}
              value={url}
              onChange={(e) => setUrl(e.target.value)}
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
              <div><small style={{ color: 'var(--slate-500)' }}>Domain</small><div style={{ fontWeight: 700, wordBreak: 'break-all' }}>{result.normalized_domain}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>HTTPS</small><div style={{ fontWeight: 700 }}>{result.uses_https ? 'Yes' : 'No'}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>Brand Target</small><div style={{ fontWeight: 700 }}>{result.brand_impersonation_target || 'None detected'}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>SSRF Guard</small><div style={{ fontWeight: 700 }}>{result.ssrf_blocked ? 'Blocked internal target' : 'External host'}</div></div>
            </div>
            {result.suspicious_characteristics?.length > 0 && (
              <ul style={{ margin: '0.85rem 0 0', paddingLeft: '1.2rem', fontSize: '0.88rem', color: '#991B1B' }}>
                {result.suspicious_characteristics.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            )}
          </div>
          <RiskResultPanel risk={result.risk_assessment} explanations={result.explanations} />
        </>
      )}
    </div>
  );
}
