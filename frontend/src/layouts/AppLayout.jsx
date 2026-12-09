import React, { useState } from 'react';
import { NavLink, Link, useNavigate } from 'react-router-dom';
import {
  Shield, LayoutDashboard, Newspaper, Mic, Link2, Image, Video, QrCode,
  FileCheck2, GraduationCap, MessageSquare, Flag, History, User, ShieldAlert,
  Settings, Info, HelpCircle, LogIn, UserPlus, LogOut, Menu, X, Globe
} from 'lucide-react';
import { useLanguage } from '../hooks/LanguageContext';
import { useAuth } from '../hooks/AuthContext';
import { Logo } from '../components/Logo';

export function AppLayout({ children }) {
  const { t, language, setLanguage, languages } = useLanguage();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const moduleLinks = [
    { to: '/dashboard', label: t('nav.dashboard'), icon: LayoutDashboard },
    { to: '/fake-news', label: t('nav.fakeNews'), icon: Newspaper },
    { to: '/deepfake-audio', label: t('nav.deepfakeAudio'), icon: Mic },
    { to: '/scam-links', label: t('nav.scamLinks'), icon: Link2 },
    { to: '/deepfake-image', label: t('nav.deepfakeImage'), icon: Image },
    { to: '/deepfake-video', label: t('nav.deepfakeVideo'), icon: Video },
    { to: '/qr-scanner', label: t('nav.qrScanner'), icon: QrCode },
    { to: '/fact-checking', label: t('nav.factChecking'), icon: FileCheck2 },
    { to: '/studentshield', label: t('nav.studentShield'), icon: GraduationCap },
    { to: '/assistant', label: t('nav.assistant'), icon: MessageSquare },
    { to: '/community', label: t('nav.community'), icon: Flag },
  ];

  const platformLinks = [
    { to: '/history', label: t('nav.history'), icon: History },
    { to: '/profile', label: t('nav.profile'), icon: User },
    ...(user && ['admin', 'moderator'].includes(user.role)
      ? [{ to: '/admin', label: t('nav.admin'), icon: ShieldAlert }]
      : []),
    { to: '/settings', label: t('nav.settings'), icon: Settings },
    { to: '/about', label: t('nav.about'), icon: Info },
    { to: '/contact', label: t('nav.contact'), icon: HelpCircle },
  ];

  return (
    <div className="app-shell">
      <header className="top-header">
        <div className="top-header-inner">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <button
              type="button"
              className="mobile-menu-btn"
              onClick={() => setMobileOpen(!mobileOpen)}
              aria-label="Toggle menu"
            >
              {mobileOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
            <Link to="/" className="brand-link">
              <Logo size={34} />
              <div>
                <span className="brand-title">{t('appName')}</span>
                <span className="brand-tagline">{t('tagline')}</span>
              </div>
            </Link>
          </div>

          <nav className="header-nav">
            <NavLink to="/" end className={({ isActive }) => `nav-pill ${isActive ? 'active' : ''}`}>
              <Shield size={15} />
              <span>{t('nav.home')}</span>
            </NavLink>
            <NavLink to="/dashboard" className={({ isActive }) => `nav-pill ${isActive ? 'active' : ''}`}>
              <LayoutDashboard size={15} />
              <span>{t('nav.dashboard')}</span>
            </NavLink>
            <NavLink to="/studentshield" className={({ isActive }) => `nav-pill ${isActive ? 'active' : ''}`}>
              <GraduationCap size={15} />
              <span>{t('nav.studentShield')}</span>
            </NavLink>
            <NavLink to="/assistant" className={({ isActive }) => `nav-pill ${isActive ? 'active' : ''}`}>
              <MessageSquare size={15} />
              <span>{t('nav.assistant')}</span>
            </NavLink>
          </nav>

          <div className="header-actions">
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
              <Globe size={15} color="#93C5FD" />
              <select
                aria-label="Language selector"
                className="lang-select"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
              >
                {languages.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.native} ({lang.label})
                  </option>
                ))}
              </select>
            </div>

            {user ? (
              <button type="button" className="btn btn-outline" style={{ padding: '0.4rem 0.75rem', fontSize: '0.82rem' }} onClick={handleLogout}>
                <LogOut size={14} />
                <span>{t('nav.logout')}</span>
              </button>
            ) : (
              <div style={{ display: 'flex', gap: '0.45rem' }}>
                <Link to="/login" className="btn btn-outline" style={{ padding: '0.4rem 0.75rem', fontSize: '0.82rem' }}>
                  <LogIn size={14} />
                  <span>{t('nav.login')}</span>
                </Link>
                <Link to="/register" className="btn btn-teal" style={{ padding: '0.4rem 0.75rem', fontSize: '0.82rem' }}>
                  <UserPlus size={14} />
                  <span>{t('nav.register')}</span>
                </Link>
              </div>
            )}
          </div>
        </div>
      </header>

      <div className="main-layout">
        <aside className={`sidebar ${mobileOpen ? 'open-mobile' : ''}`}>
          <div className="sidebar-section-label">{t('nav.modulesSection')}</div>
          {moduleLinks.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}

          <div className="sidebar-section-label">{t('nav.platformSection')}</div>
          {platformLinks.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </aside>

        <main className="page-content">{children}</main>
      </div>

      <footer className="app-footer">
        <div style={{ maxWidth: '1400px', margin: '0 auto', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <strong style={{ color: '#FFFFFF' }}>{t('appName')}</strong> — {t('secondaryTagline')}
          </div>
          <div>
            India Cybercrime Helpline: <strong>1930</strong> | Portal: <strong>cybercrime.gov.in</strong>
          </div>
        </div>
      </footer>
    </div>
  );
}
