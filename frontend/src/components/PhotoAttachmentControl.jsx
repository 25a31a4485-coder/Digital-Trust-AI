import React, { useEffect, useRef, useState } from 'react';
import { ImagePlus, RefreshCw, X, AlertCircle } from 'lucide-react';
import { useLanguage } from '../hooks/LanguageContext';

const DEFAULT_PHOTO_EXTS = ['jpg', 'jpeg', 'png', 'webp'];
const DEFAULT_PHOTO_MIME = ['image/jpeg', 'image/png', 'image/webp'];

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function validatePhotoFile(file, allowedExts = DEFAULT_PHOTO_EXTS, allowedMime = DEFAULT_PHOTO_MIME) {
  if (!file) return { valid: false, error: '' };
  const ext = (file.name.split('.').pop() || '').toLowerCase();
  const mime = (file.type || '').toLowerCase();
  const extOk = allowedExts.includes(ext);
  const mimeOk = !mime || allowedMime.includes(mime);
  if (!extOk || !mimeOk) {
    return { valid: false, errorKey: 'common.invalidPhotoType' };
  }
  return { valid: true, errorKey: '' };
}

export function PhotoPreviewCard({ file, previewUrl, uploadProgress, onChangeClick, onRemove, disabled }) {
  const { t } = useLanguage();
  if (!file || !previewUrl) return null;

  return (
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        gap: '0.85rem',
        padding: '0.7rem 0.85rem',
        background: 'var(--slate-50)',
        border: '1px solid var(--slate-200)',
        borderRadius: '10px',
        marginTop: '0.6rem',
      }}
    >
      <img
        src={previewUrl}
        alt={file.name || t('common.photoSelected')}
        style={{
          width: '84px',
          height: '84px',
          objectFit: 'cover',
          borderRadius: '8px',
          border: '1px solid var(--slate-200)',
          background: 'var(--white)',
          flexShrink: 0,
        }}
      />
      <div style={{ flex: '1 1 180px', minWidth: 0 }}>
        <div style={{ fontSize: '0.8rem', color: 'var(--slate-500)', marginBottom: '0.15rem' }}>
          {t('common.photoSelected')}
        </div>
        <div
          style={{
            fontWeight: 600,
            fontSize: '0.88rem',
            color: 'var(--navy-900)',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
          }}
          title={file.name}
        >
          {file.name}
        </div>
        <div style={{ fontSize: '0.78rem', color: 'var(--slate-500)', marginTop: '0.1rem' }}>
          {formatBytes(file.size)}
        </div>
        {typeof uploadProgress === 'number' && (
          <div style={{ marginTop: '0.45rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: 'var(--royal-700)', marginBottom: '0.2rem' }}>
              <span>{t('common.uploading')}</span>
              <span>{uploadProgress}%</span>
            </div>
            <div style={{ height: '6px', background: 'var(--slate-200)', borderRadius: '999px', overflow: 'hidden' }}>
              <div
                style={{
                  width: `${uploadProgress}%`,
                  height: '100%',
                  background: 'var(--royal-600)',
                  transition: 'width 0.15s ease',
                }}
              />
            </div>
          </div>
        )}
      </div>
      <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
        <button
          type="button"
          className="btn btn-outline"
          style={{ padding: '0.38rem 0.7rem', fontSize: '0.8rem' }}
          onClick={onChangeClick}
          disabled={disabled}
        >
          <RefreshCw size={14} />
          <span>{t('common.changePhoto')}</span>
        </button>
        <button
          type="button"
          className="btn btn-outline"
          style={{ padding: '0.38rem 0.7rem', fontSize: '0.8rem', color: '#B91C1C', borderColor: '#FCA5A5' }}
          onClick={onRemove}
          disabled={disabled}
        >
          <X size={14} />
          <span>{t('common.removePhoto')}</span>
        </button>
      </div>
    </div>
  );
}

export function PhotoAttachmentControl({
  file,
  onFileChange,
  disabled = false,
  uploadProgress = null,
  accept = '.jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp',
  allowedExts = DEFAULT_PHOTO_EXTS,
  allowedMime = DEFAULT_PHOTO_MIME,
  hintText = '',
  inlineButtonOnly = false,
  showPreview = true,
  inputRefExternal = null,
  onError,
}) {
  const { t } = useLanguage();
  const internalRef = useRef(null);
  const inputRef = inputRefExternal || internalRef;
  const [previewUrl, setPreviewUrl] = useState('');
  const [localError, setLocalError] = useState('');

  useEffect(() => {
    if (!file) {
      setPreviewUrl('');
      return undefined;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const handleSelect = (e) => {
    const selected = e.target.files?.[0] || null;
    e.target.value = '';
    if (!selected) return;

    const check = validatePhotoFile(selected, allowedExts, allowedMime);
    if (!check.valid) {
      const msg = t(check.errorKey || 'common.invalidPhotoType');
      setLocalError(msg);
      if (onError) onError(msg);
      return;
    }
    setLocalError('');
    if (onError) onError('');
    onFileChange(selected);
  };

  const triggerPicker = () => {
    if (!disabled && inputRef.current) {
      inputRef.current.click();
    }
  };

  const handleRemove = () => {
    setLocalError('');
    if (onError) onError('');
    onFileChange(null);
  };

  return (
    <div style={inlineButtonOnly ? { display: 'inline-flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' } : undefined}>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        onChange={handleSelect}
        style={{ display: 'none' }}
        aria-label={t('common.browsePhotos')}
      />
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
        <button
          type="button"
          className="btn btn-outline"
          onClick={triggerPicker}
          disabled={disabled}
          style={{ padding: inlineButtonOnly ? '0.45rem 0.85rem' : undefined, fontSize: inlineButtonOnly ? '0.84rem' : undefined }}
        >
          <ImagePlus size={16} />
          <span>{file ? t('common.changePhoto') : t('common.browsePhotos')}</span>
        </button>
        {!inlineButtonOnly && (
          <span style={{ fontSize: '0.8rem', color: 'var(--slate-500)' }}>
            {hintText || t('common.photoHint')}
          </span>
        )}
      </div>

      {!inlineButtonOnly && localError && (
        <div className="alert alert-error" style={{ marginTop: '0.5rem', marginBottom: 0 }}>
          <AlertCircle size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{localError}</span>
        </div>
      )}

      {showPreview && (
        <PhotoPreviewCard
          file={file}
          previewUrl={previewUrl}
          uploadProgress={uploadProgress}
          onChangeClick={triggerPicker}
          onRemove={handleRemove}
          disabled={disabled}
        />
      )}
    </div>
  );
}
