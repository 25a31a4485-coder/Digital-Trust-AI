import React, { useEffect, useState } from 'react';
import { Info } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';

export function AboutPage() {
  const { t } = useLanguage();
  const [evalReport, setEvalReport] = useState(null);

  useEffect(() => {
    api.evaluations().then(setEvalReport).catch(() => {});
  }, []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.65rem' }}>
          <Info size={22} color="#1D4ED8" />
          <h1 style={{ margin: 0, fontSize: '1.5rem' }}>{t('pages.aboutTitle')}</h1>
        </div>
        <p style={{ marginTop: 0 }}>
          <strong>Digital Trust AI</strong> — {t('tagline')} {t('secondaryTagline')}
        </p>
        <p style={{ marginBottom: 0, color: 'var(--slate-700)' }}>
          Built with FastAPI, MySQL 8.0, React, Scikit-learn, XGBoost, PyTorch, Librosa, OpenCV, SHAP, LIME, and six-language Indic localization (English, Telugu, Hindi, Tamil, Kannada, and Malayalam).
        </p>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Held-Out Model Evaluation Report</h3>
        {!evalReport ? (
          <p>{t('common.loading')}</p>
        ) : !evalReport.available ? (
          <p style={{ color: 'var(--slate-600)' }}>{evalReport.message}</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
            {Object.entries(evalReport.models || {}).map(([key, item]) => (
              <div key={key} style={{ padding: '0.85rem', background: 'var(--slate-50)', borderRadius: '8px', border: '1px solid var(--slate-200)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
                  <strong>{item.module}</strong>
                  <span className="badge badge-inconclusive">{item.status}</span>
                </div>
                {item.dataset_source && <div style={{ fontSize: '0.82rem', color: 'var(--slate-600)', marginTop: '0.3rem' }}>Dataset: {item.dataset_source}</div>}
                {item.metrics && (
                  <pre style={{ margin: '0.5rem 0 0', fontSize: '0.8rem', overflowX: 'auto' }}>{JSON.stringify(item.metrics, null, 2)}</pre>
                )}
                {item.note && <div style={{ fontSize: '0.82rem', color: 'var(--slate-600)', marginTop: '0.35rem' }}>{item.note}</div>}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
