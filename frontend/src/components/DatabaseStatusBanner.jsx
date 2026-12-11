import React, { useCallback, useEffect, useState } from 'react';
import { Database, CheckCircle2, AlertTriangle, RefreshCw, Loader2 } from 'lucide-react';
import { api } from '../services/api';

/**
 * Truthful MySQL connectivity indicator backed by GET /api/database/health.
 * Displays explicit Checking connection / Connected / Disconnected states without silent fallbacks.
 */
export function DatabaseStatusBanner({ compact = false, onStatusChange = null }) {
  const [status, setStatus] = useState('checking'); // 'checking' | 'connected' | 'disconnected'
  const [details, setDetails] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');

  const checkConnection = useCallback(async () => {
    setStatus('checking');
    setErrorMessage('');
    try {
      const data = await api.dbHealth();
      setDetails(data);
      const isConnected = Boolean(data?.connected);
      setStatus(isConnected ? 'connected' : 'disconnected');
      if (!isConnected) {
        setErrorMessage(data?.error || 'MySQL database reported disconnected.');
      }
      if (onStatusChange) {
        onStatusChange({ status: isConnected ? 'connected' : 'disconnected', data });
      }
    } catch (err) {
      const payloadDetail = err?.payload?.detail;
      const diagnostic =
        (typeof payloadDetail === 'object' && payloadDetail !== null
          ? payloadDetail.error
          : payloadDetail) ||
        err?.message ||
        'Unable to reach backend database health endpoint.';
      setDetails(typeof payloadDetail === 'object' ? payloadDetail : null);
      setErrorMessage(diagnostic);
      setStatus('disconnected');
      if (onStatusChange) {
        onStatusChange({ status: 'disconnected', error: diagnostic, data: payloadDetail });
      }
    }
  }, [onStatusChange]);

  useEffect(() => {
    checkConnection();
  }, [checkConnection]);

  const isPlaceholderHost =
    details?.host &&
    (/cloud database host/i.test(details.host) || /placeholder/i.test(details.host));

  if (status === 'checking') {
    return (
      <div
        className="alert alert-info"
        role="status"
        style={{
          marginBottom: compact ? '1rem' : '1.15rem',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem' }}>
          <Loader2 size={17} style={{ flexShrink: 0, animation: 'spin 1s linear infinite' }} />
          <div>
            <strong>MySQL Database Status:</strong> Checking connection...
          </div>
        </div>
      </div>
    );
  }

  if (status === 'connected') {
    const schemaReady = Boolean(details?.schema_ready);
    return (
      <div
        className={`alert ${schemaReady ? 'alert-success' : 'alert-warning'}`}
        role="status"
        style={{
          marginBottom: compact ? '1rem' : '1.15rem',
          alignItems: 'flex-start',
          justifyContent: 'space-between',
          gap: '0.75rem',
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.55rem', flex: 1 }}>
          <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
          <div style={{ fontSize: '0.88rem', lineHeight: 1.5 }}>
            <div>
              <strong>MySQL Database Status: Connected</strong>
              {details?.mysql_version ? ` (MySQL ${details.mysql_version})` : ''}
            </div>
            {!compact && (
              <div style={{ color: '#0F172A', marginTop: '0.15rem' }}>
                Database: <code>{details?.database || 'digital_trust_db'}</code>
                {details?.host ? ` @ ${details.host}:${details.port || 3306}` : ''}
                {typeof details?.tables_found === 'number'
                  ? ` — ${details.tables_found}/${details.required_tables_count} required tables verified`
                  : ''}
              </div>
            )}
            {!schemaReady && Array.isArray(details?.missing_tables) && details.missing_tables.length > 0 && (
              <div style={{ marginTop: '0.3rem', color: '#92400E' }}>
                Schema warning: missing tables ({details.missing_tables.join(', ')}). Apply database/schema.sql on the target MySQL instance.
              </div>
            )}
          </div>
        </div>
        <button
          type="button"
          className="btn btn-outline"
          onClick={checkConnection}
          style={{ padding: '0.35rem 0.65rem', fontSize: '0.78rem', background: '#FFFFFF' }}
        >
          <RefreshCw size={13} /> Check
        </button>
      </div>
    );
  }

  return (
    <div
      className="alert alert-error"
      role="alert"
      style={{
        marginBottom: compact ? '1rem' : '1.15rem',
        alignItems: 'flex-start',
        justifyContent: 'space-between',
        gap: '0.75rem',
        flexWrap: 'wrap',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.55rem', flex: 1 }}>
        <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
        <div style={{ fontSize: '0.88rem', lineHeight: 1.5 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', flexWrap: 'wrap' }}>
            <Database size={15} />
            <strong>MySQL Database Status: Disconnected</strong>
          </div>
          <div style={{ marginTop: '0.2rem' }}>{errorMessage}</div>
          {!compact && details?.host && (
            <div style={{ marginTop: '0.25rem', fontSize: '0.82rem' }}>
              Configured target: <code>{details.host}:{details.port || 3306}</code> / <code>{details.database || 'digital_trust_db'}</code>
            </div>
          )}
          {isPlaceholderHost && (
            <div style={{ marginTop: '0.35rem', fontSize: '0.82rem', background: '#FFF5F5', padding: '0.45rem 0.6rem', borderRadius: '6px', border: '1px solid #FECACA' }}>
              <strong>Render Configuration Required:</strong> Replace placeholder <code>MYSQL_HOST</code> in Render Environment Variables with your provisioned cloud MySQL hostname (e.g., Aiven, Railway, PlanetScale/TiDB, or AWS RDS), plus <code>MYSQL_PORT</code>, <code>MYSQL_USER</code>, <code>MYSQL_PASSWORD</code>, and <code>MYSQL_DATABASE=digital_trust_db</code>.
            </div>
          )}
        </div>
      </div>
      <button
        type="button"
        className="btn btn-outline"
        onClick={checkConnection}
        style={{ padding: '0.35rem 0.65rem', fontSize: '0.78rem', background: '#FFFFFF' }}
      >
        <RefreshCw size={13} /> Retry
      </button>
    </div>
  );
}
