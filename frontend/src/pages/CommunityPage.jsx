import React, { useEffect, useState } from 'react';
import { Flag, AlertCircle, CheckCircle2, Info } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/AuthContext';
import { useLanguage } from '../hooks/LanguageContext';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { PhotoAttachmentControl } from '../components/PhotoAttachmentControl';
import { ModuleGuideCard } from '../components/ModuleGuideCard';
import { MODULE_GUIDES } from '../data/moduleGuides';
import { DatabaseStatusBanner } from '../components/DatabaseStatusBanner';

export function CommunityPage() {
  const { t, language } = useLanguage();
  const { user } = useAuth();
  const [reports, setReports] = useState([]);
  const [trends, setTrends] = useState([]);
  const [disclaimer, setDisclaimer] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [submitMsg, setSubmitMsg] = useState('');

  const [category, setCategory] = useState('phishing_link');
  const [title, setTitle] = useState('');
  const [entity, setEntity] = useState('');
  const [description, setDescription] = useState('');
  const [evidenceFile, setEvidenceFile] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const loadReports = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.listReports();
      setReports(data.reports || []);
      setTrends(data.trends || []);
      setDisclaimer(data.verification_disclaimer || '');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitMsg('');
    if (!user) {
      setError(t('common.authRequired'));
      return;
    }
    if (title.trim().length < 5 || description.trim().length < 15) {
      setError('Title (5+ chars) and description (15+ chars) are required.');
      return;
    }
    setSubmitting(true);
    try {
      if (evidenceFile) {
        setUploadProgress(0);
        const fd = new FormData();
        fd.append('category', category);
        fd.append('title', title.trim());
        fd.append('description', description.trim());
        if (entity.trim()) fd.append('suspected_url_or_entity', entity.trim());
        fd.append('report_language', language);
        fd.append('evidence_file', evidenceFile);
        await api.submitReportWithEvidence(fd, setUploadProgress);
      } else {
        await api.submitReport({
          category,
          title: title.trim(),
          description: description.trim(),
          suspected_url_or_entity: entity.trim() || null,
          report_language: language,
        });
      }
      setTitle('');
      setEntity('');
      setDescription('');
      setEvidenceFile(null);
      setSubmitMsg('Report submitted for analyst review (PII redacted automatically).');
      await loadReports();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
      setUploadProgress(null);
    }
  };

  return (
    <div>
      <div
        className="module-banner"
        style={{
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(29, 78, 216, 0.80)), url('https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <Flag size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('community.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('community.subtitle')}</p>
        </div>
      </div>

      <DatabaseStatusBanner />

      <ModuleGuideCard
        guideKey="community"
        onTryExample={() => {
          const ex = MODULE_GUIDES.community.example.value;
          setError('');
          setSubmitMsg('');
          setCategory(ex.category);
          setTitle(ex.title);
          setEntity(ex.entity);
          setDescription(ex.description);
        }}
      />

      {disclaimer && (
        <div className="alert alert-info">
          <Info size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{disclaimer}</span>
        </div>
      )}

      {error && (
        <div className="alert alert-error">
          <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{error}</span>
        </div>
      )}

      {submitMsg && (
        <div className="alert alert-success">
          <CheckCircle2 size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{submitMsg}</span>
        </div>
      )}

      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>{t('community.title')}</h3>
          {!user && (
            <div className="alert alert-warning">{t('common.authRequired')}</div>
          )}
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label className="form-label">{t('community.category')}</label>
              <select className="form-control" value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="phishing_link">Phishing Link</option>
                <option value="fake_internship">Fake Internship</option>
                <option value="scholarship_scam">Scholarship Scam</option>
                <option value="fake_news">Fake News</option>
                <option value="deepfake_media">Deepfake Media</option>
                <option value="voice_cloning_scam">Voice Cloning Scam</option>
                <option value="financial_upi_scam">Financial / UPI Scam</option>
                <option value="other">Other</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">{t('community.reportTitle')}</label>
              <input type="text" className="form-control" value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>

            <div className="form-group">
              <label className="form-label">{t('community.entity')}</label>
              <input type="text" className="form-control" value={entity} onChange={(e) => setEntity(e.target.value)} />
            </div>

            <div className="form-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                <label className="form-label" style={{ margin: 0 }}>{t('community.description')}</label>
                <VoiceInputButton onTranscript={(chunk) => setDescription((p) => (p ? `${p} ${chunk}` : chunk))} disabled={submitting} />
              </div>
              <textarea className="form-control" value={description} onChange={(e) => setDescription(e.target.value)} />
            </div>

            <div className="form-group">
              <label className="form-label">{t('community.evidence')}</label>
              <PhotoAttachmentControl
                file={evidenceFile}
                onFileChange={setEvidenceFile}
                disabled={submitting}
                uploadProgress={uploadProgress}
                onError={setError}
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={submitting || !user}>
              {submitting ? t('common.loading') : t('common.submit')}
            </button>
          </form>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>{t('community.publicReports')}</h3>
          {trends.length > 0 && (
            <div style={{ marginBottom: '1rem', display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              {trends.map((tr, i) => (
                <span key={i} className="badge badge-inconclusive">
                  {tr.category} ({tr.status}): {tr.count}
                </span>
              ))}
            </div>
          )}

          {loading ? (
            <p>{t('common.loading')}</p>
          ) : reports.length === 0 ? (
            <p style={{ color: 'var(--slate-500)' }}>{t('common.noData')}</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {reports.map((r) => (
                <div key={r.id} style={{ padding: '0.85rem', background: 'var(--slate-50)', borderRadius: '8px', border: '1px solid var(--slate-200)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', marginBottom: '0.3rem' }}>
                    <strong>{r.title}</strong>
                    <span className="badge badge-inconclusive">{r.status}</span>
                  </div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--slate-500)', marginBottom: '0.35rem' }}>Category: {r.category}</div>
                  <p style={{ margin: 0, fontSize: '0.86rem' }}>{r.description}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
