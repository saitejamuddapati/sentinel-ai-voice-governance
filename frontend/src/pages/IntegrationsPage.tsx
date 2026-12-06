import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from '../components/StatusBadge'

export function IntegrationsPage() {
  const { hasAnyRole } = useAuth()
  const qc = useQueryClient()
  const canCreateCred = hasAnyRole('OrgAdmin', 'PlatformAdmin')
  const canAddKey = hasAnyRole('OrgAdmin', 'PlatformAdmin', 'IntegrationDev')

  const keysQ = useQuery({ queryKey: ['signing-keys'], queryFn: sentinelApi.listSigningKeys })
  const [credSecret, setCredSecret] = useState<string | null>(null)
  const [keyId, setKeyId] = useState('')
  const [pubKey, setPubKey] = useState('')
  const [err, setErr] = useState<string | null>(null)

  const credMut = useMutation({
    mutationFn: () => sentinelApi.createCredential({ scopes: ['calls:ingest'] }),
    onSuccess: (res) => {
      setErr(null)
      setCredSecret(res.api_key)
    },
    onError: (e: Error) => setErr(e.message),
  })

  const keyMut = useMutation({
    mutationFn: () => sentinelApi.createSigningKey({ key_id: keyId, public_key: pubKey }),
    onSuccess: () => {
      setKeyId('')
      setPubKey('')
      setErr(null)
      qc.invalidateQueries({ queryKey: ['signing-keys'] })
    },
    onError: (e: Error) => setErr(e.message),
  })

  function submitKey(e: React.FormEvent) {
    e.preventDefault()
    keyMut.mutate()
  }

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Integration Credentials & Ed25519 Signing Keys</h1>
      {err && <div className="alert alert-error">{err}</div>}

      {credSecret && (
        <div className="alert alert-warning">
          One-time API Key generated (copy now — SENTINEL stores only the salted hash):{' '}
          <div className="mono" style={{ marginTop: 6 }}>
            {credSecret}
          </div>
        </div>
      )}

      {canCreateCred && (
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Issue Ingestion API Credential</h2>
          <button type="button" onClick={() => credMut.mutate()} disabled={credMut.isPending}>
            Generate Scoped Ingestion API Key
          </button>
        </div>
      )}

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>
          Registered Ed25519 Tenant Signing Public Keys
        </h2>
        {!keysQ.data?.items.length ? (
          <p style={{ color: 'var(--muted)' }}>No Ed25519 signing keys registered yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Key ID</th>
                <th>Algorithm</th>
                <th>Status</th>
                <th>Valid From</th>
              </tr>
            </thead>
            <tbody>
              {keysQ.data.items.map((k) => (
                <tr key={k.signing_key_id}>
                  <td className="mono">{k.key_id}</td>
                  <td>{k.algorithm}</td>
                  <td>
                    <StatusBadge value={k.status} />
                  </td>
                  <td>{new Date(k.valid_from).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {canAddKey && (
          <form onSubmit={submitKey} className="form-grid" style={{ maxWidth: 520, marginTop: '1rem' }}>
            <label>
              Signing Key ID
              <input value={keyId} onChange={(e) => setKeyId(e.target.value)} required />
            </label>
            <label>
              Base64 Raw 32-Byte Ed25519 Public Key
              <input value={pubKey} onChange={(e) => setPubKey(e.target.value)} required />
            </label>
            <button type="submit" disabled={keyMut.isPending}>
              Register Ed25519 Public Key
            </button>
          </form>
        )}
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>
          Upstream RFC 8785 (JCS) v1.0 Canonical Signing Envelope
        </h2>
        <pre className="mono" style={{ background: 'var(--bg)', padding: '0.75rem', borderRadius: 6 }}>
          {JSON.stringify(
            {
              canonical_payload_version: '1.0',
              algorithm: 'Ed25519',
              key_id: '<key_id>',
              event_nonce: '<unique-nonce>',
              tenant_slug: '<tenant_slug>',
              external_agent_key: '<external_agent_key>',
              external_call_id: '<raw_external_call_id>',
              external_action_id: '<external_action_id>',
              execution_timestamp: 'YYYY-MM-DDTHH:MM:SSZ',
              tool_name: '<tool>',
              action_status: 'EXECUTED',
              arguments: {},
            },
            null,
            2,
          )}
        </pre>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>
          Connecting Voice Agents & Speech-to-Text (STT) Pipelines
        </h2>
        <ol style={{ marginTop: 0, paddingLeft: '1.25rem', color: 'var(--text)' }}>
          <li>
            Register your bot&apos;s <span className="mono">external_agent_key</span> under{' '}
            <Link to="/agents">Voice Agents</Link> (and specify its allowed tool catalog).
          </li>
          <li>
            Click <strong>Generate Scoped Ingestion API Key</strong> above to obtain a{' '}
            <span className="mono">calls:ingest</span> secret.
          </li>
          <li>
            Configure your STT / Voice Orchestrator (YuVoice ASR, Whisper, Deepgram) to send
            completed call transcripts to <span className="mono">POST /api/v1/calls/ingest</span>{' '}
            (or <span className="mono">/api/v1/calls/ingest/batch</span>) with header{' '}
            <span className="mono">X-Sentinel-Api-Key</span>, or upload{' '}
            <span className="mono">.json</span> / <span className="mono">.jsonl</span> batches
            directly in <Link to="/calls">Calls Explorer</Link>.
          </li>
        </ol>
      </div>
    </div>
  )
}
