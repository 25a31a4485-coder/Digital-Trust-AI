import React, { useRef, useState } from 'react';
import { QrCode, Camera, StopCircle, Upload, AlertCircle, ShieldAlert } from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../hooks/LanguageContext';
import { PhotoAttachmentControl } from '../components/PhotoAttachmentControl';
import { RiskResultPanel } from '../components/RiskResultPanel';
import { ModuleGuideCard } from '../components/ModuleGuideCard';

export function QrScannerPage() {
  const { t, language } = useLanguage();
  const [file, setFile] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((tr) => tr.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  const startCamera = async () => {
    setError('');
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Camera access is not supported in this browser. Please upload a QR image file.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      streamRef.current = stream;
      setCameraActive(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play();
        }
      }, 100);
    } catch (err) {
      setError(`Unable to start camera: ${err.message}`);
    }
  };

  const analyzeBlobOrFile = async (blobOrFile, filename = 'qr.png') => {
    setLoading(true);
    setUploadProgress(0);
    setError('');
    setResult(null);
    try {
      const fd = new FormData();
      fd.append('file', blobOrFile, filename);
      fd.append('output_language', language);
      const res = await api.analyzeQr(fd, setUploadProgress);
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setUploadProgress(null);
    }
  };

  const handleCaptureFrame = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (blob) analyzeBlobOrFile(blob, 'camera_qr.png');
    }, 'image/png');
  };

  const handleTryExample = async () => {
    setError('');
    setResult(null);
    try {
      const response = await fetch(`${import.meta.env.BASE_URL}samples/demo-safe-qr.png`);
      if (!response.ok) throw new Error('Unable to load demonstration QR image.');
      const blob = await response.blob();
      const demoFile = new File([blob], 'demo-safe-qr.png', { type: 'image/png' });
      setFile(demoFile);
    } catch (err) {
      setError(err.message || 'Unable to load demonstration QR sample.');
    }
  };

  const handleUploadSubmit = (e) => {
    e.preventDefault();
    if (!file) {
      setError(t('common.requiredField'));
      return;
    }
    analyzeBlobOrFile(file, file.name);
  };

  return (
    <div>
      <div
        className="module-banner"
        style={{
          backgroundImage: `linear-gradient(125deg, rgba(10, 25, 47, 0.92), rgba(29, 78, 216, 0.80)), url('https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?auto=format&fit=crop&w=1400&q=80')`,
        }}
      >
        <div className="module-banner-overlay">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem' }}>
            <QrCode size={24} />
            <h1 style={{ margin: 0, fontSize: '1.6rem' }}>{t('qr.title')}</h1>
          </div>
          <p style={{ margin: 0, color: '#E2E8F0', fontSize: '0.92rem' }}>{t('qr.subtitle')}</p>
        </div>
      </div>

      <ModuleGuideCard guideKey="qrScanner" onTryExample={handleTryExample} />

      <div className="card">
        <form onSubmit={handleUploadSubmit}>
          <div className="form-group">
            <label className="form-label">{t('qr.selectFile')}</label>
            <PhotoAttachmentControl
              file={file}
              onFileChange={(selected) => {
                setFile(selected);
                setResult(null);
                setError('');
              }}
              disabled={loading}
              uploadProgress={uploadProgress}
              accept=".jpg,.jpeg,.png,.webp,.bmp,image/jpeg,image/png,image/webp,image/bmp"
              allowedExts={['jpg', 'jpeg', 'png', 'webp', 'bmp']}
              allowedMime={['image/jpeg', 'image/png', 'image/webp', 'image/bmp']}
              hintText="JPG, JPEG, PNG, WEBP, BMP"
              onError={setError}
            />
          </div>

          <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Upload size={16} />
              <span>{loading ? t('common.analyzing') : t('common.analyze')}</span>
            </button>
            {!cameraActive ? (
              <button type="button" className="btn btn-outline" onClick={startCamera}>
                <Camera size={16} />
                <span>{t('qr.startCamera')}</span>
              </button>
            ) : (
              <>
                <button type="button" className="btn btn-teal" onClick={handleCaptureFrame} disabled={loading}>
                  <QrCode size={16} />
                  <span>{t('qr.captureFrame')}</span>
                </button>
                <button type="button" className="btn btn-danger" onClick={stopCamera}>
                  <StopCircle size={16} />
                  <span>{t('qr.stopCamera')}</span>
                </button>
              </>
            )}
          </div>
        </form>

        {cameraActive && (
          <div style={{ marginTop: '0.75rem' }}>
            <video ref={videoRef} muted playsInline style={{ maxWidth: '420px', width: '100%', borderRadius: '8px', border: '1px solid var(--slate-200)' }} />
          </div>
        )}

        {error && (
          <div className="alert alert-error">
            <AlertCircle size={17} style={{ flexShrink: 0, marginTop: '2px' }} />
            <span>{error}</span>
          </div>
        )}
      </div>

      {result && (
        <>
          <div className="card" style={{ marginTop: '1.15rem' }}>
            <div style={{ display: 'grid', gap: '0.65rem' }}>
              <div><strong>Payload Type:</strong> {result.payload_type}</div>
              <div>
                <strong>Decoded Content (Never auto-opened):</strong>
                <pre style={{ background: 'var(--slate-100)', padding: '0.75rem', borderRadius: '8px', overflowX: 'auto', margin: '0.35rem 0 0' }}>
                  {result.decoded_payload || 'No QR payload decoded'}
                </pre>
              </div>

              {result.upi_details && (
                <div className="alert alert-warning" style={{ marginTop: '0.5rem' }}>
                  <ShieldAlert size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
                  <div>
                    <div><strong>{t('qr.upiWarning')}</strong></div>
                    <div style={{ fontSize: '0.85rem', marginTop: '0.35rem' }}>
                      Payee VPA: <strong>{result.upi_details.payee_vpa || 'Unknown'}</strong> |
                      Payee Name: <strong>{result.upi_details.payee_name || 'Not specified'}</strong> |
                      Amount: <strong>{result.upi_details.amount || 'User entered'} {result.upi_details.currency}</strong>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
          <RiskResultPanel risk={result.risk_assessment} explanations={result.explanations} />
        </>
      )}
    </div>
  );
}
