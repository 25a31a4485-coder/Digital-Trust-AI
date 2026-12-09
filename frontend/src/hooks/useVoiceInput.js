import { useRef, useState } from 'react';
import { useLanguage } from './LanguageContext';

export function useVoiceInput({ onTranscript }) {
  const { currentLangMeta, t } = useLanguage();
  const [isRecording, setIsRecording] = useState(false);
  const [voiceError, setVoiceError] = useState('');
  const [statusNote, setStatusNote] = useState('');
  const recognitionRef = useRef(null);

  const SpeechRecognition =
    typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null;

  const isSupported = Boolean(SpeechRecognition);

  const startRecording = async () => {
    setVoiceError('');
    setStatusNote('');

    if (!SpeechRecognition) {
      setVoiceError(t('common.micUnsupported'));
      return;
    }

    if (navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((track) => track.stop());
      } catch (err) {
        if (err?.name === 'NotAllowedError' || err?.name === 'PermissionDeniedError') {
          setVoiceError(t('common.micDenied'));
        } else if (err?.name === 'NotFoundError' || err?.name === 'DevicesNotFoundError') {
          setVoiceError(t('common.micNoDevice'));
        } else {
          setVoiceError(err?.message || t('common.micDenied'));
        }
        return;
      }
    }

    const recognition = new SpeechRecognition();
    recognition.lang = currentLangMeta.speechLocale || 'en-IN';
    recognition.interimResults = true;
    recognition.continuous = true;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      setIsRecording(true);
      setStatusNote(`${t('common.micListening')} (${recognition.lang})`);
    };

    recognition.onresult = (event) => {
      let finalChunk = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        if (event.results[i].isFinal) {
          finalChunk += `${event.results[i][0].transcript} `;
        }
      }
      if (finalChunk.trim() && onTranscript) {
        onTranscript(finalChunk.trim());
      }
    };

    recognition.onerror = (event) => {
      setIsRecording(false);
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        setVoiceError(t('common.micDenied'));
      } else if (event.error === 'audio-capture') {
        setVoiceError(t('common.micNoDevice'));
      } else if (event.error === 'language-not-supported') {
        setVoiceError(
          `Browser speech recognition engine reported '${recognition.lang}' is unavailable on this device. Please type manually or switch speech locale.`
        );
      } else if (event.error !== 'aborted') {
        setVoiceError(`Speech recognition error: ${event.error}`);
      }
    };

    recognition.onend = () => {
      setIsRecording(false);
      setStatusNote('');
    };

    recognitionRef.current = recognition;
    recognition.start();
  };

  const stopRecording = () => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
      recognitionRef.current = null;
    }
    setIsRecording(false);
    setStatusNote('');
  };

  return {
    isSupported,
    isRecording,
    voiceError,
    statusNote,
    startRecording,
    stopRecording,
    clearVoiceError: () => setVoiceError(''),
  };
}
