import React, { useState } from 'react';
import { Image as ImageIcon, Upload, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { RiskResultPanel } from '../components/RiskResultPanel';

export function DeepfakeImagePage() {
  const { t, language } = useLanguage();
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleFile = (e) => {
    const f = e.target.files?.[0] || null;
    setFile(f);
    setResult(null);
    setError('');
    if (preview) URL.revokeObjectURL(preview);
    setPreview(f ? URL.createObjectURL(f) : '');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!file) {
      setError(t('common.requiredField'));
      return;
    }
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('media_kind', 'image');
      fd.append('output_language', language);
      const res = await api.analyzeMedia(fd);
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
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(13, 148, 136, 0.78)), url('https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <ImageIcon size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('image.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('image.subtitle')}</p>
        </div>
      </div>

      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">{t('image.selectFile')}</label>
            <input type="file" accept=".png,.jpg,.jpeg,.webp,.bmp" className="form-control" onChange={handleFile} />
          </div>
          {preview && (
            <div style={{ marginBottom: '1rem' }}>
              <img src={preview} alt="Uploaded preview" style={{ maxWidth: '360px', maxHeight: '260px', borderRadius: '8px', border: '1px solid var(--slate-200)' }} />
            </div>
          )}
          {error && (
            <div className="alert alert-error">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{error}</span>
            </div>
          )}
          <button type="submit" className="btn btn-primary" disabled={loading}>
            <Upload size={16} />
            <span>{loading ? t('common.analyzing') : t('common.analyze')}</span>
          </button>
        </form>
      </div>

      {result && (
        <>
          <div className="card" style={{ marginTop: '1.15rem' }}>
            <div className="grid-4">
              <div><small style={{ color: 'var(--slate-500)' }}>Resolution</small><div style={{ fontWeight: 700 }}>{result.width} x {result.height}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>Faces Detected</small><div style={{ fontWeight: 700 }}>{result.faces_detected}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>Laplacian Variance</small><div style={{ fontWeight: 700 }}>{result.forensic_metrics?.laplacian_variance}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>FFT High/Low Ratio</small><div style={{ fontWeight: 700 }}>{result.forensic_metrics?.fft_high_freq_ratio}</div></div>
            </div>
          </div>
          <RiskResultPanel risk={result.risk_assessment} explanations={result.explanations} />
        </>
      )}
    </div>
  );
}
