import React from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldCheck, Newspaper, Mic, Link2, Image, Video, QrCode,
  FileCheck2, GraduationCap, MessageSquare, Flag, Brain, Globe, ArrowRight,
  CheckCircle2, Lock, AlertTriangle, Layers
} from 'lucide-react';
import { useLanguage } from '../hooks/LanguageContext';

export function HomePage() {
  const { t, languages, setLanguage, language } = useLanguage();

  const modules = [
    { to: '/fake-news', title: t('nav.fakeNews'), desc: t('fakeNews.subtitle'), icon: Newspaper },
    { to: '/deepfake-audio', title: t('nav.deepfakeAudio'), desc: t('audio.subtitle'), icon: Mic },
    { to: '/scam-links', title: t('nav.scamLinks'), desc: t('links.subtitle'), icon: Link2 },
    { to: '/deepfake-image', title: t('nav.deepfakeImage'), desc: t('image.subtitle'), icon: Image },
    { to: '/deepfake-video', title: t('nav.deepfakeVideo'), desc: t('video.subtitle'), icon: Video },
    { to: '/qr-scanner', title: t('nav.qrScanner'), desc: t('qr.subtitle'), icon: QrCode },
    { to: '/fact-checking', title: t('nav.factChecking'), desc: t('factCheck.subtitle'), icon: FileCheck2 },
    { to: '/studentshield', title: t('nav.studentShield'), desc: t('studentShield.subtitle'), icon: GraduationCap },
    { to: '/assistant', title: t('nav.assistant'), desc: t('assistant.subtitle'), icon: MessageSquare },
    { to: '/community', title: t('nav.community'), desc: t('community.subtitle'), icon: Flag },
    { to: '/about', title: t('common.xaiTitle'), desc: 'SHAP, LIME, acoustic, and forensic signal attribution integrated across modules.', icon: Brain },
  ];

  return (
    <div>
      <section className="hero-banner">
        <div className="hero-badge">
          <ShieldCheck size={16} />
          <span>{t('home.badge')}</span>
        </div>
        <h1 className="hero-title">Verify Before You Trust.</h1>
        <p style={{ margin: '0 0 0.5rem', fontWeight: 700, color: '#99F6E4', fontSize: '1.1rem' }}>
          {t('home.heroTitle')} — {t('secondaryTagline')}
        </p>
        <p className="hero-subtitle">{t('home.heroDesc')}</p>
        <div style={{ display: 'flex', gap: '0.85rem', flexWrap: 'wrap' }}>
          <Link to="/dashboard" className="btn btn-teal">
            <span>{t('home.launchDashboard')}</span>
            <ArrowRight size={16} />
          </Link>
          <Link to="/studentshield" className="btn btn-outline" style={{ background: 'rgba(255,255,255,0.12)', color: '#FFFFFF', borderColor: 'rgba(255,255,255,0.35)' }}>
            <GraduationCap size={16} />
            <span>{t('home.tryStudentShield')}</span>
          </Link>
        </div>
      </section>

      <section className="grid-2" style={{ marginBottom: '2rem' }}>
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', marginBottom: '0.55rem' }}>
            <Lock size={19} color="#1D4ED8" />
            <h2 style={{ margin: 0, fontSize: '1.1rem', color: 'var(--navy-900)' }}>What Is Digital Trust AI &amp; Why It Matters</h2>
          </div>
          <p style={{ margin: '0 0 0.7rem', fontSize: '0.9rem', color: 'var(--slate-600)', lineHeight: 1.6 }}>
            Online scams, AI voice cloning, deepfake videos, deceptive QR codes, and fake internship offers target students and everyday internet users in multiple languages. Digital Trust AI brings forensic analysis, explainable indicators, and evidence verification into one accessible platform.
          </p>
          <ul style={{ margin: 0, paddingLeft: '1.15rem', fontSize: '0.86rem', color: '#334155', lineHeight: 1.6 }}>
            <li>Detects misleading viral news, fake WhatsApp claims, and phishing links before you click or share.</li>
            <li>Inspects uploaded audio, images, and videos for signs of synthetic manipulation.</li>
            <li>Protects college students from advance-fee internships, fake scholarships, and fraudulent exam links.</li>
          </ul>
        </div>

        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', marginBottom: '0.55rem' }}>
            <Layers size={19} color="#0D9488" />
            <h2 style={{ margin: 0, fontSize: '1.1rem', color: 'var(--navy-900)' }}>How the Platform Works &amp; How to Get Started</h2>
          </div>
          <ol style={{ margin: '0 0 0.75rem', paddingLeft: '1.2rem', fontSize: '0.88rem', color: '#334155', lineHeight: 1.6 }}>
            <li><strong>Select a module below or in the sidebar</strong> (such as StudentShield AI, Scam Links, QR Scanner, or Deepfake Image).</li>
            <li><strong>Try a built-in example or submit your content</strong> via paste, Browse Photos, audio/video upload, or microphone speech.</li>
            <li><strong>Review Risk Level, Explainable AI signals, and safety advice</strong> — remember that AI scores assist decisions and do not replace official verification.</li>
          </ol>
          <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
            <Link to="/scam-links" className="btn btn-primary" style={{ fontSize: '0.82rem', padding: '0.42rem 0.8rem' }}>Check a Link</Link>
            <Link to="/fake-news" className="btn btn-outline" style={{ fontSize: '0.82rem', padding: '0.42rem 0.8rem' }}>Verify News</Link>
            <Link to="/register" className="btn btn-outline" style={{ fontSize: '0.82rem', padding: '0.42rem 0.8rem' }}>Create Free Account</Link>
          </div>
        </div>
      </section>

      <section style={{ marginBottom: '2rem' }}>
        <h2 style={{ margin: '0 0 1rem', color: 'var(--navy-900)' }}>{t('home.modulesHeading')}</h2>
        <div className="grid-3">
          {modules.map((m) => {
            const Icon = m.icon;
            return (
              <Link key={m.to} to={m.to} className="card card-hover" style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem', color: 'inherit', textDecoration: 'none' }}>
                <div style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'var(--blue-50)', color: 'var(--royal-600)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <Icon size={20} />
                </div>
                <h3 style={{ margin: 0, fontSize: '1.02rem', color: 'var(--navy-900)' }}>{m.title}</h3>
                <p style={{ margin: 0, fontSize: '0.86rem', color: 'var(--slate-600)' }}>{m.desc}</p>
              </Link>
            );
          })}
        </div>
      </section>

      <section className="card" style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', marginBottom: '0.75rem' }}>
          <AlertTriangle size={20} color="#B45309" />
          <h2 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--navy-900)' }}>Essential Digital Safety Tips</h2>
        </div>
        <div className="grid-3">
          <div style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', borderRadius: '8px', padding: '0.85rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 700, color: 'var(--navy-900)', marginBottom: '0.3rem', fontSize: '0.9rem' }}>
              <CheckCircle2 size={15} color="#0D9488" /> Zero Advance Fee for Jobs
            </div>
            <p style={{ margin: 0, fontSize: '0.84rem', color: 'var(--slate-600)' }}>
              Reputable companies do not demand registration fees, training charges, or security deposits before an internship or offer.
            </p>
          </div>
          <div style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', borderRadius: '8px', padding: '0.85rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 700, color: 'var(--navy-900)', marginBottom: '0.3rem', fontSize: '0.9rem' }}>
              <CheckCircle2 size={15} color="#0D9488" /> Scan QR to Pay Only
            </div>
            <p style={{ margin: 0, fontSize: '0.84rem', color: 'var(--slate-600)' }}>
              You never scan a QR code or enter a UPI PIN to receive refunds, stipends, or prize money. Always inspect decoded QR targets first.
            </p>
          </div>
          <div style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', borderRadius: '8px', padding: '0.85rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 700, color: 'var(--navy-900)', marginBottom: '0.3rem', fontSize: '0.9rem' }}>
              <CheckCircle2 size={15} color="#0D9488" /> Verify Urgent Voices Directly
            </div>
            <p style={{ margin: 0, fontSize: '0.84rem', color: 'var(--slate-600)' }}>
              If an urgent voice note asks for money, call the person back on their trusted phone number before acting. Report fraud at 1930 or cybercrime.gov.in.
            </p>
          </div>
        </div>
      </section>

      <section className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.85rem' }}>
          <Globe size={20} color="#1D4ED8" />
          <h2 style={{ margin: 0, fontSize: '1.15rem' }}>{t('home.languagesHeading')}</h2>
        </div>
        <div style={{ display: 'flex', gap: '0.65rem', flexWrap: 'wrap' }}>
          {languages.map((lang) => (
            <button
              key={lang.code}
              type="button"
              onClick={() => setLanguage(lang.code)}
              className={`btn ${language === lang.code ? 'btn-primary' : 'btn-outline'}`}
            >
              {lang.native} ({lang.label})
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
