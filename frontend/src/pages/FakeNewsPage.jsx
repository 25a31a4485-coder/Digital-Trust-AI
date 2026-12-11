import React, { useState } from 'react';
import { Newspaper, Upload, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { RiskResultPanel } from '../components/RiskResultPanel';
import { ModuleGuideCard } from '../components/ModuleGuideCard';
import { MODULE_GUIDES } from '../data/moduleGuides';

export function FakeNewsPage() {
  const { t, language, languages } = useLanguage();
  const [text, setText] = useState('');
  const [overrideLang, setOverrideLang] = useState('');
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);

    if (!file && text.trim().length < 10) {
      setError(t('common.requiredField'));
      return;
    }

    setLoading(true);
    try {
      let res;
      if (file) {
        const fd = new FormData();
        fd.append('file', file);
        fd.append('output_language', language);
        if (overrideLang) fd.append('override_input_language', overrideLang);
        res = await api.analyzeNewsFile(fd);
      } else {
        res = await api.analyzeNews({
          text: text.trim(),
          output_language: language,
          override_input_language: overrideLang || null,
        });
      }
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
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(29, 78, 216, 0.82)), url('https://images.unsplash.com/photo-1504711434969-e33886168f5c?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <Newspaper size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('fakeNews.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('fakeNews.subtitle')}</p>
        </div>
      </div>

      <ModuleGuideCard
        guideKey="fakeNews"
        onTryExample={() => {
          setFile(null);
          setError('');
          setText(MODULE_GUIDES.fakeNews.example.value);
        }}
      />

      <div className="card">
        <form onSubmit={handleAnalyze}>
          <div className="form-group">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem' }}>
              <label className="form-label" style={{ margin: 0 }}>{t('fakeNews.title')}</label>
              <VoiceInputButton onTranscript={(chunk) => setText((prev) => (prev ? `${prev} ${chunk}` : chunk))} disabled={loading} />
            </div>
            <textarea
              className="form-control"
              placeholder={t('fakeNews.placeholder')}
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label className="form-label">{t('fakeNews.uploadDoc')}</label>
              <input
                type="file"
                accept=".txt,.md,.csv"
                className="form-control"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </div>

            <div className="form-group">
              <label className="form-label">{t('common.inputLanguageOverride')}</label>
              <select className="form-control" value={overrideLang} onChange={(e) => setOverrideLang(e.target.value)}>
                <option value="">{t('common.autoDetect')}</option>
                {languages.map((l) => (
                  <option key={l.code} value={l.code}>{l.native} ({l.label})</option>
                ))}
              </select>
            </div>
          </div>

          {error && (
            <div className="alert alert-error">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{error}</span>
            </div>
          )}

          <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Upload size={16} />
              <span>{loading ? t('common.analyzing') : t('common.analyze')}</span>
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => { setText(''); setFile(null); setResult(null); setError(''); }}
            >
              {t('common.clear')}
            </button>
          </div>
        </form>
      </div>

      {result && (
        <>
          <div className="card" style={{ marginTop: '1.15rem' }}>
            <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', fontSize: '0.9rem' }}>
              <div><strong>Detected Language:</strong> {result.detected_language?.language} ({result.detected_language?.method})</div>
              <div><strong>Classification:</strong> {result.classification_label}</div>
              <div><strong>Fact-Check Status:</strong> {result.fact_check_status}</div>
              <div><strong>Model:</strong> {result.model_version}</div>
            </div>
          </div>
          <RiskResultPanel risk={result.risk_assessment} explanations={result.explanations} evidence={result.evidence} />
        </>
      )}
    </div>
  );
}
