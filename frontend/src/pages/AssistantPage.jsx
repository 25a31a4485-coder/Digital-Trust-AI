import React, { useState } from 'react';
import { MessageSquare, Send, Trash2, ExternalLink, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { VoiceInputButton } from '../components/VoiceInputButton';

const QUICK_PROMPTS = [
  'How can I identify a fake internship?',
  'Someone is asking for an OTP. What should I do?',
  'How do I identify a phishing website?',
  'How can I identify a deepfake voice?',
  'How can I report cybercrime?',
];

export function AssistantPage() {
  const { t, language } = useLanguage();
  const [sessionKey] = useState(() => `sess_${Date.now()}`);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const sendMessage = async (textToSend) => {
    const msg = (textToSend ?? input).trim();
    if (!msg) return;
    setError('');
    setMessages((prev) => [...prev, { role: 'user', text: msg }]);
    setInput('');
    setLoading(true);
    try {
      const res = await api.assistantChat({
        message: msg,
        session_key: sessionKey,
        output_language: language,
      });
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: res.reply, sources: res.sources || [], mode: res.response_mode },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleClear = async () => {
    try {
      await api.deleteAssistantHistory(sessionKey);
    } catch {
      // ignore if DB unreachable
    }
    setMessages([]);
  };

  return (
    <div>
      <div
        className="module-banner"
        style={{
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(13, 148, 136, 0.80)), url('https://images.unsplash.com/photo-1531746790731-6c087fecd65a?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
              <MessageSquare size={24} />
              <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('assistant.title')}</h1>
            </div>
            <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('assistant.subtitle')}</p>
          </div>
          <button type="button" className="btn btn-outline" onClick={handleClear}>
            <Trash2 size={15} />
            <span>{t('assistant.clearHistory')}</span>
          </button>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '1rem' }}>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
          {QUICK_PROMPTS.map((q) => (
            <button key={q} type="button" className="btn btn-outline" style={{ fontSize: '0.8rem', padding: '0.4rem 0.7rem' }} onClick={() => sendMessage(q)}>
              {q}
            </button>
          ))}
        </div>

        <div style={{ minHeight: '280px', maxHeight: '440px', overflowY: 'auto', padding: '0.75rem', background: 'var(--slate-50)', borderRadius: '10px', border: '1px solid var(--slate-200)', marginBottom: '1rem' }}>
          {messages.length === 0 && (
            <p style={{ color: 'var(--slate-500)', margin: 0 }}>
              Ask any question above or speak using the microphone button.
            </p>
          )}
          {messages.map((m, idx) => (
            <div
              key={idx}
              style={{
                marginBottom: '0.85rem',
                display: 'flex',
                flexDirection: 'column',
                alignItems: m.role === 'user' ? 'flex-end' : 'flex-start',
              }}
            >
              <div
                style={{
                  maxWidth: '82%',
                  padding: '0.75rem 1rem',
                  borderRadius: '12px',
                  background: m.role === 'user' ? 'var(--royal-600)' : 'var(--white)',
                  color: m.role === 'user' ? 'var(--white)' : 'var(--slate-900)',
                  border: m.role === 'user' ? 'none' : '1px solid var(--slate-200)',
                  whiteSpace: 'pre-wrap',
                }}
              >
                {m.text}
                {m.sources?.length > 0 && (
                  <div style={{ marginTop: '0.65rem', paddingTop: '0.5rem', borderTop: '1px solid var(--slate-200)', display: 'flex', gap: '0.75rem', flexWrap: 'wrap', fontSize: '0.8rem' }}>
                    {m.sources.map((s, sIdx) => (
                      <a key={sIdx} href={s.url} target="_blank" rel="noopener noreferrer" style={{ display: 'inline-flex', alignItems: 'center', gap: '0.25rem' }}>
                        <span>{s.name}</span>
                        <ExternalLink size={12} />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        {error && (
          <div className="alert alert-error">
            <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
            <span>{error}</span>
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}
        >
          <VoiceInputButton onTranscript={(chunk) => setInput((p) => (p ? `${p} ${chunk}` : chunk))} disabled={loading} />
          <div style={{ display: 'flex', gap: '0.65rem' }}>
            <input
              type="text"
              className="form-control"
              placeholder={t('assistant.placeholder')}
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Send size={16} />
              <span>{t('assistant.send')}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
