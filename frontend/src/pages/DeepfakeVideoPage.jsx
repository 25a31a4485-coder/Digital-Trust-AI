import React, { useState } from 'react';
import { Video, Upload, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { RiskResultPanel } from '../components/RiskResultPanel';
import { ModuleGuideCard } from '../components/ModuleGuideCard';

export function DeepfakeVideoPage() {
  const { t, language } = useLanguage();
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [uploadProgress, setUploadProgress] = useState(null);
  const [stageInfo, setStageInfo] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleFile = (e) => {
    const f = e.target.files?.[0] || null;
    setFile(f);
    setResult(null);
    setStageInfo(null);
    setError('');
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(f ? URL.createObjectURL(f) : '');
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
    setStageInfo({ stage: 'Uploading video', progress: 0 });
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('media_kind', 'video');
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
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(29, 78, 216, 0.80)), url('https://images.unsplash.com/photo-1574717024653-61fd2cf4d44d?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <Video size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('video.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('video.subtitle')}</p>
        </div>
      </div>

      <ModuleGuideCard guideKey="deepfakeVideo" />

      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">{t('video.selectFile')}</label>
            <input type="file" accept=".mp4,.avi,.mov,.mkv,.webm" className="form-control" onChange={handleFile} />
            <small style={{ color: 'var(--slate-500)' }}>Max size 60 MB; sampled up to 24 frames with 45s processing timeout.</small>
          </div>

          {previewUrl && (
            <div style={{ marginBottom: '1rem' }}>
              <video controls src={previewUrl} style={{ maxWidth: '460px', maxHeight: '280px', borderRadius: '8px', border: '1px solid var(--slate-200)' }} />
            </div>
          )}

          {error && (
            <div className="alert alert-error">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{error}</span>
            </div>
          )}

          {loading && stageInfo && (
            <div className="alert alert-info">
              <span>
                {typeof uploadProgress === 'number' && uploadProgress < 100
                  ? `Uploading (${uploadProgress}%)`
                  : `${stageInfo.stage || t('common.analyzing')} (${stageInfo.progress ?? 0}%)`}
              </span>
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
              <div><small style={{ color: 'var(--slate-500)' }}>Frames Sampled</small><div style={{ fontWeight: 700 }}>{result.frame_count_analyzed}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>Avg Faces / Frame</small><div style={{ fontWeight: 700 }}>{result.faces_detected}</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>Temporal Consistency</small><div style={{ fontWeight: 700 }}>{result.temporal_consistency_score}</div></div>
            </div>
          </div>
          <RiskResultPanel risk={result.risk_assessment} explanations={result.explanations} />
        </>
      )}
    </div>
  );
}
