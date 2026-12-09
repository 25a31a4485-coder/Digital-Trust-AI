import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { LanguageProvider } from './hooks/LanguageContext';
import { AuthProvider } from './hooks/AuthContext';
import { AppLayout } from './layouts/AppLayout';
import { HomePage } from './pages/HomePage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { DashboardPage } from './pages/DashboardPage';
import { FakeNewsPage } from './pages/FakeNewsPage';
import { DeepfakeAudioPage } from './pages/DeepfakeAudioPage';
import { ScamLinksPage } from './pages/ScamLinksPage';
import { DeepfakeImagePage } from './pages/DeepfakeImagePage';
import { DeepfakeVideoPage } from './pages/DeepfakeVideoPage';
import { QrScannerPage } from './pages/QrScannerPage';
import { FactCheckPage } from './pages/FactCheckPage';
import { StudentShieldPage } from './pages/StudentShieldPage';
import { AssistantPage } from './pages/AssistantPage';
import { CommunityPage } from './pages/CommunityPage';
import { HistoryPage } from './pages/HistoryPage';
import { ProfilePage } from './pages/ProfilePage';
import { AdminPage } from './pages/AdminPage';
import { SettingsPage } from './pages/SettingsPage';
import { AboutPage } from './pages/AboutPage';
import { ContactPage } from './pages/ContactPage';

export default function App() {
  return (
    <LanguageProvider>
      <AuthProvider>
        <BrowserRouter basename={import.meta.env.BASE_URL}>
          <AppLayout>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/fake-news" element={<FakeNewsPage />} />
              <Route path="/deepfake-audio" element={<DeepfakeAudioPage />} />
              <Route path="/scam-links" element={<ScamLinksPage />} />
              <Route path="/deepfake-image" element={<DeepfakeImagePage />} />
              <Route path="/deepfake-video" element={<DeepfakeVideoPage />} />
              <Route path="/qr-scanner" element={<QrScannerPage />} />
              <Route path="/fact-checking" element={<FactCheckPage />} />
              <Route path="/studentshield" element={<StudentShieldPage />} />
              <Route path="/assistant" element={<AssistantPage />} />
              <Route path="/community" element={<CommunityPage />} />
              <Route path="/history" element={<HistoryPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/admin" element={<AdminPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/about" element={<AboutPage />} />
              <Route path="/contact" element={<ContactPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </AppLayout>
        </BrowserRouter>
      </AuthProvider>
    </LanguageProvider>
  );
}
