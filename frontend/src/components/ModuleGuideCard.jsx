import React, { useState } from 'react';
import {
  BookOpen,
  ChevronDown,
  ChevronUp,
  HelpCircle,
  ShieldAlert,
  Cpu,
  ListOrdered,
  Sparkles,
  Scale,
  ShieldCheck,
} from 'lucide-react';
import { MODULE_GUIDES } from '../data/moduleGuides';

/**
 * Reusable plain-English educational guide card for each Digital Trust AI module.
 * Displays a concise overview, an expandable structured guide (What / Why / How / Usage / Results / Tips),
 * and an accessible Example card with optional "Try Example" button (populates only, never auto-submits).
 */
export function ModuleGuideCard({ guideKey, onTryExample = null }) {
  const guide = MODULE_GUIDES[guideKey];
  const [expanded, setExpanded] = useState(false);
  const [activeTab, setActiveTab] = useState('overview');

  if (!guide) return null;

  const tabs = [
    { id: 'overview', label: 'What & Why', icon: HelpCircle },
    { id: 'how', label: 'How It Works & Steps', icon: ListOrdered },
    { id: 'results', label: 'Understanding Results', icon: Scale },
    { id: 'tips', label: 'Safety Tips', icon: ShieldCheck },
  ];

  return (
    <section className="guide-card" aria-label={guide.title}>
      <div
        style={{
          display: 'flex',
          alignItems: 'flex-start',
          justifyContent: 'space-between',
          gap: '0.85rem',
          flexWrap: 'wrap',
        }}
      >
        <div style={{ flex: 1, minWidth: '240px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <BookOpen size={18} color="#1D4ED8" />
            <h2 style={{ margin: 0, fontSize: '1.03rem', color: '#0F172A' }}>{guide.title}</h2>
          </div>
          <p style={{ margin: '0.3rem 0 0', fontSize: '0.86rem', color: '#475569' }}>
            {guide.subtitle}
          </p>
        </div>

        <button
          type="button"
          className="btn btn-outline"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}
          style={{ padding: '0.42rem 0.78rem', fontSize: '0.82rem' }}
        >
          {expanded ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
          {expanded ? 'Hide Module Guide' : 'Learn How This Works'}
        </button>
      </div>

      {/* Concise visible summary so first-time users immediately grasp purpose & formats */}
      {!expanded && (
        <div
          style={{
            marginTop: '0.7rem',
            paddingTop: '0.65rem',
            borderTop: '1px solid #E2E8F0',
            fontSize: '0.85rem',
            color: '#334155',
            lineHeight: 1.55,
          }}
        >
          <div>
            <strong>What it does:</strong> {guide.whatIs}
          </div>
          <div style={{ marginTop: '0.3rem', color: '#475569' }}>
            <strong>Supported input:</strong> {guide.howToUse.formats}
          </div>
        </div>
      )}

      {/* Expandable 7-part structured educational panels */}
      {expanded && (
        <div style={{ marginTop: '0.75rem', paddingTop: '0.75rem', borderTop: '1px solid #E2E8F0' }}>
          <div className="guide-tab-row" role="tablist" aria-label="Module learning sections">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  className={`guide-tab-btn ${isActive ? 'active' : ''}`}
                  onClick={() => setActiveTab(tab.id)}
                >
                  <Icon size={14} />
                  {tab.label}
                </button>
              );
            })}
          </div>

          {activeTab === 'overview' && (
            <div className="guide-panel">
              <div style={{ marginBottom: '0.75rem' }}>
                <div style={{ fontWeight: 700, color: '#0F172A', marginBottom: '0.2rem' }}>
                  1. What is this?
                </div>
                <div>{guide.whatIs}</div>
              </div>
              <div>
                <div style={{ fontWeight: 700, color: '#0F172A', marginBottom: '0.2rem', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                  <ShieldAlert size={15} color="#B45309" />
                  2. Why is it important?
                </div>
                <div>{guide.whyImportant}</div>
              </div>
            </div>
          )}

          {activeTab === 'how' && (
            <div className="guide-panel">
              <div style={{ marginBottom: '0.8rem' }}>
                <div style={{ fontWeight: 700, color: '#0F172A', marginBottom: '0.2rem', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                  <Cpu size={15} color="#1D4ED8" />
                  3. How does it work?
                </div>
                <div>{guide.howItWorks}</div>
              </div>
              <div>
                <div style={{ fontWeight: 700, color: '#0F172A', marginBottom: '0.3rem' }}>
                  4. How to use this feature
                </div>
                <ol style={{ margin: '0 0 0.5rem 1.2rem', padding: 0 }}>
                  {guide.howToUse.steps.map((step, idx) => (
                    <li key={idx} style={{ marginBottom: '0.25rem' }}>{step}</li>
                  ))}
                </ol>
                <div style={{ fontSize: '0.83rem', color: '#0F172A', background: '#FFFFFF', border: '1px solid #CBD5E1', borderRadius: '6px', padding: '0.45rem 0.65rem' }}>
                  <strong>Supported formats & limits:</strong> {guide.howToUse.formats}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'results' && (
            <div className="guide-panel">
              <div style={{ fontWeight: 700, color: '#0F172A', marginBottom: '0.35rem' }}>
                6. Understanding the results
              </div>
              <ul style={{ margin: '0 0 0.6rem 1.15rem', padding: 0 }}>
                {guide.understandingResults.levels.map((lvl, idx) => (
                  <li key={idx} style={{ marginBottom: '0.25rem' }}>{lvl}</li>
                ))}
              </ul>
              <div style={{ background: '#FFFBEB', border: '1px solid #FDE68A', borderRadius: '6px', padding: '0.5rem 0.7rem', color: '#92400E', fontSize: '0.84rem' }}>
                {guide.understandingResults.note}
              </div>
            </div>
          )}

          {activeTab === 'tips' && (
            <div className="guide-panel">
              <div style={{ fontWeight: 700, color: '#0F172A', marginBottom: '0.35rem' }}>
                7. Safety tips
              </div>
              <ul style={{ margin: 0, paddingLeft: '1.15rem' }}>
                {guide.safetyTips.map((tip, idx) => (
                  <li key={idx} style={{ marginBottom: '0.28rem' }}>{tip}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Visible Example Input Box (Section 5) with optional Try Example button */}
      {guide.example && (
        <div className="guide-example-box">
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '0.65rem',
              flexWrap: 'wrap',
              marginBottom: '0.35rem',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.84rem', fontWeight: 700, color: '#0F172A' }}>
              <Sparkles size={14} color="#0D9488" />
              5. {guide.example.label}
            </div>
            {guide.example.actionLabel && typeof onTryExample === 'function' && (
              <button
                type="button"
                className="btn btn-teal"
                onClick={onTryExample}
                style={{ padding: '0.34rem 0.72rem', fontSize: '0.8rem' }}
              >
                {guide.example.actionLabel}
              </button>
            )}
          </div>

          {typeof guide.example.value === 'string' && (
            <div style={{ fontSize: '0.85rem', color: '#0F172A', background: '#FFFFFF', border: '1px solid #E2E8F0', borderRadius: '6px', padding: '0.5rem 0.7rem' }}>
              {guide.example.value}
            </div>
          )}

          {typeof guide.example.value === 'object' && guide.example.value !== null && (
            <div style={{ fontSize: '0.84rem', color: '#0F172A', background: '#FFFFFF', border: '1px solid #E2E8F0', borderRadius: '6px', padding: '0.5rem 0.7rem' }}>
              <div><strong>Title:</strong> {guide.example.value.title}</div>
              <div><strong>Entity / Link:</strong> {guide.example.value.entity}</div>
              <div><strong>Description:</strong> {guide.example.value.description}</div>
            </div>
          )}

          {Array.isArray(guide.example.questions) && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', marginTop: '0.35rem' }}>
              {guide.example.questions.map((q) => (
                <button
                  key={q}
                  type="button"
                  className="btn btn-outline"
                  onClick={() => typeof onTryExample === 'function' && onTryExample(q)}
                  style={{ fontSize: '0.78rem', padding: '0.28rem 0.58rem', background: '#FFFFFF' }}
                >
                  {q}
                </button>
              ))}
            </div>
          )}

          <div style={{ marginTop: '0.35rem', fontSize: '0.78rem', color: '#475569' }}>
            {guide.example.note}
          </div>
        </div>
      )}
    </section>
  );
}
