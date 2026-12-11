import React, { useState } from 'react';
import { Mic, Upload, AlertCircle } from 'lucide-react';
import { AreaChart, Area, ResponsiveContainer, XAxis, YAxis, Tooltip } from 'recharts';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { RiskResultPanel } from '../components/RiskResultPanel';
import { ModuleGuideCard } from '../components/ModuleGuideCard';

export function DeepfakeAudioPage() {
  const { t, language } = useLanguage();
  const [file, setFile] = useState(null);
  const [audioUrl, setAudioUrl] = useState('');
  const [uploadProgress, setUploadProgress] = useState(null);
  const [stageInfo, setStageInfo] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0] || null;
    setFile(selected);
    setResult(null);
    setStageInfo(null);
    setError('');
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setAudioUrl(selected ? URL.createObjectURL(selected) : '');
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
    setStageInfo({ stage: 'Uploading audio', progress: 0 });
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('output_language', language);
      const res = await api.runBackgroundJob(api.submitAudioJob, fd, {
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

  const waveformData = (result?.waveform_preview || []).map((amp, idx) => ({ idx, amp }));

  return (
    <div>
      <div
        className="module-banner"
        style={{
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(13, 148, 136, 0.80)), url('https://images.unsplash.com/photo-1590602847861-f357a9332bbc?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <Mic size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('audio.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('audio.subtitle')}</p>
        </div>
      </div>

      <ModuleGuideCard guideKey="deepfakeAudio" />

      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">{t('audio.selectFile')}</label>
            <input type="file" accept=".wav,.mp3,.ogg,.flac,.m4a,.webm" className="form-control" onChange={handleFileChange} />
          </div>

          {audioUrl && (
            <div style={{ marginBottom: '1rem' }}>
              <audio controls src={audioUrl} style={{ width: '100%' }} />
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
            <div className="grid-4" style={{ marginBottom: '1rem' }}>
              <div><small style={{ color: 'var(--slate-500)' }}>{t('audio.duration')}</small><div style={{ fontWeight: 700 }}>{result.duration_seconds}s</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>{t('audio.sampleRate')}</small><div style={{ fontWeight: 700 }}>{result.sample_rate} Hz</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>{t('audio.silenceRatio')}</small><div style={{ fontWeight: 700 }}>{(result.silence_ratio * 100).toFixed(1)}%</div></div>
              <div><small style={{ color: 'var(--slate-500)' }}>{t('audio.centroid')}</small><div style={{ fontWeight: 700 }}>{result.spectral_centroid_mean} Hz</div></div>
            </div>

            {waveformData.length > 0 && (
              <div>
                <h4 style={{ margin: '0 0 0.5rem' }}>{t('audio.waveform')}</h4>
                <div style={{ width: '100%', height: 180 }}>
                  <ResponsiveContainer>
                    <AreaChart data={waveformData}>
                      <XAxis dataKey="idx" hide />
                      <YAxis domain={[-1, 1]} hide />
                      <Tooltip />
                      <Area type="monotone" dataKey="amp" stroke="#1D4ED8" fill="#93C5FD" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>
          <RiskResultPanel risk={result.risk_assessment} explanations={result.explanations} />
        </>
      )}
    </div>
  );
}
