import React, { useState } from 'react';
import { Image as ImageIcon, Upload, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { PhotoAttachmentControl } from '../components/PhotoAttachmentControl';
import { RiskResultPanel } from '../components/RiskResultPanel';
import { ModuleGuideCard } from '../components/ModuleGuideCard';

export function DeepfakeImagePage() {
  const { t, language } = useLanguage();
  const [file, setFile] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [stageInfo, setStageInfo] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleFileChange = (selected) => {
    setFile(selected);
    setResult(null);
    setStageInfo(null);
    setError('');
  };

  const handleTryExample = async () => {
    setError('');
    try {
      const response = await fetch(`${import.meta.env.BASE_URL}samples/demo-portrait-sample.png`);
      if (!response.ok) throw new Error('Unable to load demo sample image.');
      const blob = await response.blob();
      const demoFile = new File([blob], 'demo-portrait-sample.png', { type: 'image/png' });
      handleFileChange(demoFile);
    } catch (err) {
      setError(err.message || 'Unable to load demonstration sample.');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (loading) return;
    setError('');
    if (!file) {
      setError(t('common.requiredField'));
      return;
    }
    setLoading(true);
    setUploadProgress(0);
    setStageInfo({ stage: 'Uploading image', progress: 0 });
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('media_kind', 'image');
      fd.append('output_language', language);
      const res = await api.runBackgroundJob(api.submitMediaJob, fd, {
        onUploadProgress: setUploadProgress,
        onStageChange: setStageInfo,
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setUploadProgress(null);
      setStageInfo(null);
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

      <ModuleGuideCard guideKey="deepfakeImage" onTryExample={handleTryExample} />

      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">{t('image.selectFile')}</label>
            <PhotoAttachmentControl
              file={file}
              onFileChange={handleFileChange}
              disabled={loading}
              uploadProgress={uploadProgress}
              accept=".jpg,.jpeg,.png,.webp,.bmp,image/jpeg,image/png,image/webp,image/bmp"
              allowedExts={['jpg', 'jpeg', 'png', 'webp', 'bmp']}
              allowedMime={['image/jpeg', 'image/png', 'image/webp', 'image/bmp']}
              hintText="JPG, JPEG, PNG, WEBP, BMP"
              onError={setError}
            />
          </div>
          {error && (
            <div className="alert alert-error">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{error}</span>
            </div>
          )}
          {loading && stageInfo && (
            <div className="alert alert-info">
              <span>{stageInfo.stage || t('common.analyzing')} ({stageInfo.progress ?? 0}%)</span>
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
