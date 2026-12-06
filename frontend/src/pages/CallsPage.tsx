import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from '../components/StatusBadge'

function parseUploadedCalls(rawText: string, fileName: string): Array<Record<string, unknown>> {
  const trimmed = rawText.trim()
  if (!trimmed) {
    throw new Error('Selected file is empty.')
  }
  if (fileName.toLowerCase().endsWith('.jsonl')) {
    return trimmed
      .split(/\r?\n/)
      .filter((line) => line.trim().length > 0)
      .map((line) => JSON.parse(line) as Record<string, unknown>)
  }
  const parsed = JSON.parse(trimmed) as unknown
  if (Array.isArray(parsed)) {
    return parsed as Array<Record<string, unknown>>
  }
  if (parsed && typeof parsed === 'object') {
    const obj = parsed as Record<string, unknown>
    if (Array.isArray(obj.calls)) {
      return obj.calls as Array<Record<string, unknown>>
    }
    return [obj]
  }
  throw new Error('JSON file must be a call object, array of calls, or { "calls": [...] }.')
}

export function CallsPage() {
  const { hasAnyRole } = useAuth()
  const qc = useQueryClient()
  const canUpload = hasAnyRole('OrgAdmin', 'PlatformAdmin', 'IntegrationDev')

  const [cursor, setCursor] = useState<string | null>(null)
  const [procFilter, setProcFilter] = useState('')
  const [covFilter, setCovFilter] = useState('')
  const [uploadStatus, setUploadStatus] = useState<string | null>(null)
  const [uploadErr, setUploadErr] = useState<string | null>(null)

  const query = useQuery({
    queryKey: ['calls', cursor, procFilter, covFilter],
    queryFn: () =>
      sentinelApi.listCalls({
        cursor,
        processing_status: procFilter || undefined,
        coverage_status: covFilter || undefined,
      }),
  })

  const uploadMut = useMutation({
    mutationFn: (calls: Array<Record<string, unknown>>) => sentinelApi.ingestBatchCalls({ calls }),
    onSuccess: (res) => {
      setUploadErr(null)
      setUploadStatus(
        `Queued ${res.accepted_count} new call(s) (${res.duplicate_count} duplicate(s) skipped). Worker evaluates them asynchronously—click Refresh Calls in 1-2s.`,
      )
      setTimeout(() => {
        qc.invalidateQueries({ queryKey: ['calls'] })
        qc.invalidateQueries({ queryKey: ['overview'] })
      }, 1200)
    },
    onError: (e: Error) => {
      setUploadStatus(null)
      setUploadErr(e.message)
    },
  })

  async function onFileSelected(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadStatus(null)
    setUploadErr(null)
    try {
      const text = await file.text()
      const calls = parseUploadedCalls(text, file.name)
      if (!calls.length) {
        throw new Error('No call records found in file.')
      }
      uploadMut.mutate(calls)
    } catch (err) {
      setUploadErr((err as Error).message)
    } finally {
      e.target.value = ''
    }
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ marginTop: 0 }}>Conversation Explorer</h1>
        <button
          type="button"
          className="secondary"
          onClick={() => qc.invalidateQueries({ queryKey: ['calls'] })}
        >
          Refresh Calls
        </button>
      </div>

      {canUpload && (
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>
            Upload Call Transcripts (.json / .jsonl)
          </h2>
          <p style={{ color: 'var(--muted)', fontSize: '0.85rem', marginTop: 0 }}>
            Upload completed voice-call transcripts exported from Speech-to-Text (accepts{' '}
            <span className="mono">{'{"calls":[...]}'}</span>, JSON array, or{' '}
            <span className="mono">.jsonl</span> like{' '}
            <span className="mono">data/samples/demo_calls.json</span>). Make sure each call&apos;s{' '}
            <span className="mono">external_agent_key</span> exists in{' '}
            <Link to="/agents">Voice Agents</Link>.
          </p>
          {uploadErr && <div className="alert alert-error">{uploadErr}</div>}
          {uploadStatus && <div className="alert alert-warning">{uploadStatus}</div>}
          <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <input
              type="file"
              accept=".json,.jsonl,application/json"
              disabled={uploadMut.isPending}
              onChange={onFileSelected}
              style={{ maxWidth: 360 }}
            />
            {uploadMut.isPending && <span>Uploading & validating batch...</span>}
            <Link to="/integrations" style={{ marginLeft: 'auto', fontSize: '0.85rem' }}>
              Connect Live Voice Agent / STT Pipeline →
            </Link>
          </div>
        </div>
      )}
      <div className="card" style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
        <label style={{ flex: 1 }}>
          Processing Status
          <select
            value={procFilter}
            onChange={(e) => {
              setCursor(null)
              setProcFilter(e.target.value)
            }}
          >
            <option value="">All</option>
            <option value="COMPLETED">COMPLETED</option>
            <option value="COMPLETED_DEGRADED">COMPLETED_DEGRADED</option>
            <option value="QUARANTINED_DLQ">QUARANTINED_DLQ</option>
            <option value="EVALUATION_INTEGRITY_ERROR">EVALUATION_INTEGRITY_ERROR</option>
          </select>
        </label>
        <label style={{ flex: 1 }}>
          Coverage Status
          <select
            value={covFilter}
            onChange={(e) => {
              setCursor(null)
              setCovFilter(e.target.value)
            }}
          >
            <option value="">All</option>
            <option value="COMPLETE">COMPLETE</option>
            <option value="TRANSCRIPT_INCOMPLETE">TRANSCRIPT_INCOMPLETE</option>
            <option value="ACTIONS_UNAVAILABLE">ACTIONS_UNAVAILABLE</option>
            <option value="UNSUPPORTED_LANGUAGE">UNSUPPORTED_LANGUAGE</option>
          </select>
        </label>
        <button
          type="button"
          className="secondary"
          onClick={() => {
            setProcFilter('')
            setCovFilter('')
            setCursor(null)
          }}
        >
          Reset
        </button>
      </div>

      <div className="card">
        {query.isLoading ? (
          <p>Loading redacted calls...</p>
        ) : query.isError ? (
          <div className="alert alert-error">{(query.error as Error).message}</div>
        ) : !query.data?.items.length ? (
          <p style={{ color: 'var(--muted)' }}>No calls match the selected filters.</p>
        ) : (
          <>
            <table>
              <thead>
                <tr>
                  <th>Call ID</th>
                  <th>External Call Token</th>
                  <th>Processing</th>
                  <th>Coverage</th>
                  <th>Verdict</th>
                  <th>Evaluation</th>
                  <th>Accepted</th>
                </tr>
              </thead>
              <tbody>
                {query.data.items.map((c) => (
                  <tr key={c.call_id}>
                    <td className="mono">
                      <Link to={`/calls/${c.call_id}`}>{c.call_id.slice(0, 8)}</Link>
                    </td>
                    <td className="mono">{c.external_call_id}</td>
                    <td>
                      <StatusBadge value={c.processing_status} />
                    </td>
                    <td>
                      <StatusBadge value={c.coverage_status} />
                    </td>
                    <td>
                      <StatusBadge value={c.assessment_verdict} />
                    </td>
                    <td>
                      {c.latest_evaluation_id ? (
                        <Link to={`/evaluations/${c.latest_evaluation_id}`}>Inspect Evaluation</Link>
                      ) : (
                        'Pending'
                      )}
                    </td>
                    <td>{new Date(c.accepted_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div style={{ marginTop: '0.75rem', display: 'flex', gap: '0.5rem' }}>
              {cursor && (
                <button type="button" className="secondary" onClick={() => setCursor(null)}>
                  First Page
                </button>
              )}
              {query.data.has_more && query.data.next_cursor && (
                <button type="button" onClick={() => setCursor(query.data!.next_cursor)}>
                  Next Page →
                </button>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
