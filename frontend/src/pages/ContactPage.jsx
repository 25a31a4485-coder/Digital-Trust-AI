import React from 'react';
import { HelpCircle, PhoneCall, ExternalLink } from 'lucide-react';
import { useLanguage } from '../hooks/LanguageContext';

export function ContactPage() {
  const { t } = useLanguage();

  const resources = [
    { name: 'National Cyber Crime Reporting Portal (India)', url: 'https://cybercrime.gov.in/', detail: 'Report online financial fraud, phishing, and impersonation scams (Helpline: 1930).' },
    { name: 'CERT-In (Indian Computer Emergency Response Team)', url: 'https://www.cert-in.org.in/', detail: 'Official cybersecurity advisories and vulnerability alerts.' },
    { name: 'RBI Kehta Hai (Financial Fraud Awareness)', url: 'https://rbikehtahai.rbi.org.in/', detail: 'Official Reserve Bank of India banking and UPI safety guidelines.' },
    { name: 'AICTE National Internship Portal', url: 'https://internship.aicte-india.org/', detail: 'Verified student internships for Indian engineering and degree students.' },
    { name: 'National Scholarship Portal (NSP)', url: 'https://scholarships.gov.in/', detail: 'Official Government of India scholarship application portal.' },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.6rem' }}>
          <HelpCircle size={22} color="#1D4ED8" />
          <h1 style={{ margin: 0, fontSize: '1.5rem' }}>{t('pages.contactTitle')}</h1>
        </div>
        <div className="alert alert-info" style={{ marginBottom: 0 }}>
          <PhoneCall size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>
            For active financial cyber fraud in India, call the toll-free national helpline <strong>1930</strong> immediately or file a report on <strong>cybercrime.gov.in</strong>. Digital Trust AI is an analytical and educational tool, not a law enforcement agency.
          </span>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Official Verification & Help Resources</h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {resources.map((r) => (
            <div key={r.url} style={{ padding: '0.85rem', background: 'var(--slate-50)', borderRadius: '8px', border: '1px solid var(--slate-200)' }}>
              <a href={r.url} target="_blank" rel="noopener noreferrer" style={{ fontWeight: 700, display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <span>{r.name}</span>
                <ExternalLink size={14} />
              </a>
              <p style={{ margin: '0.3rem 0 0', fontSize: '0.86rem', color: 'var(--slate-600)' }}>{r.detail}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
