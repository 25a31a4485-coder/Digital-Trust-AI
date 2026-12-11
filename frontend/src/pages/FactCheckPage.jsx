import React, { useState } from 'react';
import { FileCheck2, Search, AlertCircle, Info } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { RiskResultPanel } from '../components/RiskResultPanel';
import { ModuleGuideCard } from '../components/ModuleGuideCard';
import { MODULE_GUIDES } from '../data/moduleGuides';

export function FactCheckPage() {
  const { t, language } = useLanguage();
  const [claim, setClaim] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    if (claim.trim().length < 8) {
      setError(t('common.requiredField'));
      return;
    }
    setLoading(true);
    try {
      const res = await api.verifyFact({ claim: claim.trim(), output_language: language });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const allEvidence = result
    ? [...(result.contradicting_evidence || []), ...(result.supporting_evidence || []), ...(result.neutral_evidence || [])]
    : [];

  return (
    <div>
      <div
        className="module-banner"
        style={{
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(29, 78, 216, 0.80)), url('https://images.unsplash.com/photo-1450101499163-c8848c66ca85?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <FileCheck2 size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('factCheck.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('factCheck.subtitle')}</p>
        </div>
      </div>

      <ModuleGuideCard
        guideKey="factCheck"
        onTryExample={() => {
          setError('');
          setClaim(MODULE_GUIDES.factCheck.example.value);
        }}
      />

      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem' }}>
              <label className="form-label" style={{ margin: 0 }}>{t('factCheck.title')}</label>
              <VoiceInputButton onTranscript={(chunk) => setClaim((p) => (p ? `${p} ${chunk}` : chunk))} disabled={loading} />
            </div>
            <textarea
              className="form-control"
              placeholder={t('factCheck.placeholder')}
              value={claim}
              onChange={(e) => setClaim(e.target.value)}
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
            <div><strong>Extracted Central Claim:</strong> {result.extracted_claim}</div>
            <div style={{ marginTop: '0.35rem' }}><strong>Verification Status:</strong> {result.verification_status}</div>
            {result.unverified_notice && (
              <div className="alert alert-info" style={{ marginTop: '0.75rem', marginBottom: 0 }}>
                <Info size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
                <span>{result.unverified_notice}</span>
              </div>
            )}
          </div>
          <RiskResultPanel risk={result.risk_assessment} explanations={result.explanations} evidence={allEvidence} />
        </>
      )}
    </div>
  );
}
