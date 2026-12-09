import React, { createContext, useContext, useMemo, useState } from 'react';
import { LANGUAGE_OPTIONS, TRANSLATION_MAP } from '../translations';

const LanguageContext = createContext(null);

export function LanguageProvider({ children }) {
  const [language, setLanguageState] = useState(() => {
    const saved = localStorage.getItem('dtai_lang');
    return saved && TRANSLATION_MAP[saved] ? saved : 'en';
  });

  const setLanguage = (code) => {
    if (TRANSLATION_MAP[code]) {
      localStorage.setItem('dtai_lang', code);
      setLanguageState(code);
    }
  };

  const t = useMemo(() => {
    const dict = TRANSLATION_MAP[language] || TRANSLATION_MAP.en;
    const fallback = TRANSLATION_MAP.en;
    return (keyPath) => {
      const keys = keyPath.split('.');
      let cur = dict;
      let fb = fallback;
      for (const k of keys) {
        cur = cur?.[k];
        fb = fb?.[k];
      }
      return cur ?? fb ?? keyPath;
    };
  }, [language]);

  const currentLangMeta = LANGUAGE_OPTIONS.find((l) => l.code === language) || LANGUAGE_OPTIONS[0];

  return (
    <LanguageContext.Provider value={{ language, setLanguage, t, languages: LANGUAGE_OPTIONS, currentLangMeta }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error('useLanguage must be used within LanguageProvider');
  return ctx;
}
