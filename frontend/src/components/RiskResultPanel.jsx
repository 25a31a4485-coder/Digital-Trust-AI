import React from 'react';
import { ShieldAlert, ShieldCheck, HelpCircle, ExternalLink, Info } from 'lucide-react';
import { useLanguage } from '../hooks/LanguageContext';

export function riskBadgeClass(level) {
  switch (level) {
    case 'Low Risk':
      return 'badge badge-low';
    case 'Medium Risk':
      return 'badge badge-medium';
    case 'High Risk':
      return 'badge badge-high';
    case 'Critical Risk':
      return 'badge badge-critical';
    default:
      return 'badge badge-inconclusive';
  }
}

export function RiskResultPanel({ risk, explanations = [], evidence = [] }) {
  const { t } = useLanguage();
  if (!risk) return null;

  const isSafe = risk.risk_level === 'Low Risk';
  const isUnknown = risk.risk_level === 'Inconclusive';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.15rem', marginTop: '1.25rem' }}>
      <div className="card" style={{ borderLeft: '4px solid var(--royal-600)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            {isSafe ? <ShieldCheck size={22} color="#059669" /> : isUnknown ? <HelpCircle size={22} color="#64748B" /> : <ShieldAlert size={22} color="#DC2626" />}
            <h3 style={{ margin: 0 }}>{t('common.riskAssessment')}</h3>
          </div>
          <span className={riskBadgeClass(risk.risk_level)}>{risk.risk_level}</span>
        </div>

        <p style={{ margin: '0 0 0.85rem', fontSize: '0.96rem', color: 'var(--slate-700)' }}>{risk.summary}</p>

        <div className="grid-3" style={{ gap: '0.75rem', marginBottom: '0.85rem' }}>
          <div style={{ background: 'var(--slate-50)', padding: '0.7rem', borderRadius: '8px' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--slate-500)' }}>Prediction</div>
            <div style={{ fontWeight: 700 }}>{risk.prediction_label}</div>
          </div>
          <div style={{ background: 'var(--slate-50)', padding: '0.7rem', borderRadius: '8px' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--slate-500)' }}>{t('common.confidence')}</div>
            <div style={{ fontWeight: 700 }}>
              {risk.calibrated_confidence !== null && risk.calibrated_confidence !== undefined
                ? `${(risk.calibrated_confidence * 100).toFixed(1)}%`
                : 'N/A'}
            </div>
          </div>
          <div style={{ background: 'var(--slate-50)', padding: '0.7rem', borderRadius: '8px' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--slate-500)' }}>{t('common.riskScore')}</div>
            <div style={{ fontWeight: 700 }}>
              {risk.risk_score !== null && risk.risk_score !== undefined
                ? `${(risk.risk_score * 100).toFixed(1)} / 100`
                : 'Inconclusive'}
            </div>
          </div>
        </div>

        {risk.safety_recommendations?.length > 0 && (
          <div>
            <h4 style={{ margin: '0 0 0.45rem', fontSize: '0.9rem' }}>{t('common.recommendations')}</h4>
            <ul style={{ margin: 0, paddingLeft: '1.2rem', fontSize: '0.88rem', color: 'var(--slate-700)' }}>
              {risk.safety_recommendations.map((rec, idx) => (
                <li key={idx} style={{ marginBottom: '0.25rem' }}>{rec}</li>
              ))}
            </ul>
          </div>
        )}

        {risk.rule_trace?.length > 0 && (
          <div style={{ marginTop: '0.85rem', paddingTop: '0.75rem', borderTop: '1px solid var(--slate-200)', fontSize: '0.8rem', color: 'var(--slate-500)' }}>
            <strong>{t('common.ruleTrace')}:</strong> {risk.rule_trace.join(' | ')}
          </div>
        )}
      </div>

      {explanations?.length > 0 && (
        <div className="card">
          <h3 style={{ margin: '0 0 0.75rem' }}>{t('common.xaiTitle')}</h3>
          {explanations.map((exp, idx) => (
            <div key={idx} style={{ marginBottom: idx < explanations.length - 1 ? '1.1rem' : 0, paddingBottom: idx < explanations.length - 1 ? '1rem' : 0, borderBottom: idx < explanations.length - 1 ? '1px solid var(--slate-200)' : 'none' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.45rem' }}>
                <span className="badge badge-inconclusive">{exp.method}</span>
              </div>
              <p style={{ margin: '0 0 0.75rem', fontSize: '0.9rem' }}>{exp.summary}</p>
              {exp.feature_contributions?.length > 0 && (
                <div>
                  {exp.feature_contributions.map((fc, fIdx) => {
                    const widthPct = Math.min(100, Math.max(8, Math.round(fc.impact * 100)));
                    return (
                      <div key={fIdx} className="xai-bar-row" title={fc.description}>
                        <span style={{ fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{fc.feature}</span>
                        <div className="xai-bar-track">
                          <div
                            className={fc.direction === 'decreases_risk' ? 'xai-bar-fill-safe' : 'xai-bar-fill-risk'}
                            style={{ width: `${widthPct}%` }}
                          />
                        </div>
                        <span style={{ textAlign: 'right', color: 'var(--slate-600)' }}>{fc.impact.toFixed(3)}</span>
                      </div>
                    );
                  })}
                </div>
              )}
              {exp.limitations && (
                <div className="alert alert-info" style={{ marginTop: '0.75rem', marginBottom: 0, fontSize: '0.82rem' }}>
                  <Info size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
                  <span><strong>{t('common.limitations')}:</strong> {exp.limitations}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {evidence?.length > 0 && (
        <div className="card">
          <h3 style={{ margin: '0 0 0.75rem' }}>{t('common.evidenceTitle')}</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {evidence.map((ev, idx) => (
              <div key={idx} style={{ padding: '0.85rem', background: 'var(--slate-50)', borderRadius: '8px', border: '1px solid var(--slate-200)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.35rem' }}>
                  <strong>{ev.source_name}</strong>
                  <span className={`badge ${ev.stance === 'contradicting' ? 'badge-high' : ev.stance === 'supporting' ? 'badge-low' : 'badge-inconclusive'}`}>
                    {ev.stance}
                  </span>
                </div>
                <p style={{ margin: '0 0 0.45rem', fontSize: '0.88rem', color: 'var(--slate-700)' }}>{ev.excerpt}</p>
                <div style={{ display: 'flex', gap: '1rem', fontSize: '0.8rem', color: 'var(--slate-500)', flexWrap: 'wrap' }}>
                  {ev.publication_date && <span>Date: {ev.publication_date}</span>}
                  {ev.source_url && (
                    <a href={ev.source_url} target="_blank" rel="noopener noreferrer" style={{ display: 'inline-flex', alignItems: 'center', gap: '0.25rem' }}>
                      <span>Source</span>
                      <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
