import React from 'react';
import { Mic, MicOff, AlertCircle } from 'lucide-react';
import { useLanguage } from '../hooks/LanguageContext';
import { useVoiceInput } from '../hooks/useVoiceInput';

export function VoiceInputButton({ onTranscript, disabled = false }) {
  const { t } = useLanguage();
  const {
    isSupported,
    isRecording,
    voiceError,
    statusNote,
    startRecording,
    stopRecording,
  } = useVoiceInput({ onTranscript });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
        <button
          type="button"
          className={`btn ${isRecording ? 'btn-danger pulse-recording' : 'btn-outline'}`}
          onClick={isRecording ? stopRecording : startRecording}
          disabled={disabled}
          title={isSupported ? t('common.micStart') : t('common.micUnsupported')}
        >
          {isRecording ? <MicOff size={16} /> : <Mic size={16} />}
          <span>{isRecording ? t('common.micStop') : t('common.micStart')}</span>
        </button>
        {statusNote && (
          <span style={{ fontSize: '0.82rem', color: '#DC2626', fontWeight: 600 }}>
            {statusNote}
          </span>
        )}
      </div>
      {voiceError && (
        <div className="alert alert-warning" style={{ marginBottom: 0, padding: '0.55rem 0.75rem', fontSize: '0.82rem' }}>
          <AlertCircle size={15} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{voiceError}</span>
        </div>
      )}
    </div>
  );
}
