import React from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldCheck, Newspaper, Mic, Link2, Image, Video, QrCode,
  FileCheck2, GraduationCap, MessageSquare, Flag, Brain, Globe, ArrowRight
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
        <h1 className="hero-title">{t('home.heroTitle')}</h1>
        <p style={{ margin: '0 0 0.75rem', fontWeight: 600, color: '#99F6E4', fontSize: '1.05rem' }}>
          {t('secondaryTagline')}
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
