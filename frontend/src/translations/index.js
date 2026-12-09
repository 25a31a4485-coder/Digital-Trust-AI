import en from './en.json';
import te from './te.json';
import hi from './hi.json';
import ta from './ta.json';
import kn from './kn.json';
import ml from './ml.json';

export const TRANSLATION_MAP = { en, te, hi, ta, kn, ml };

export const LANGUAGE_OPTIONS = [
  { code: 'en', label: 'English', native: 'English', speechLocale: 'en-IN' },
  { code: 'te', label: 'Telugu', native: 'తెలుగు', speechLocale: 'te-IN' },
  { code: 'hi', label: 'Hindi', native: 'हिन्दी', speechLocale: 'hi-IN' },
  { code: 'ta', label: 'Tamil', native: 'தமிழ்', speechLocale: 'ta-IN' },
  { code: 'kn', label: 'Kannada', native: 'ಕನ್ನಡ', speechLocale: 'kn-IN' },
  { code: 'ml', label: 'Malayalam', native: 'മലയാളം', speechLocale: 'ml-IN' },
];
