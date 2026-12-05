import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { StatusBadge } from '../components/StatusBadge'

export function EvaluationDetailPage() {
  const { evaluationId = '' } = useParams()
  const evalQ = useQuery({
    queryKey: ['evaluation', evaluationId],
    queryFn: () => sentinelApi.getEvaluation(evaluationId),
  })
  const findingsQ = useQuery({
    queryKey: ['evaluation-findings', evaluationId],
    queryFn: () => sentinelApi.listFindings(evaluationId),
  })

  if (evalQ.isLoading) return <div className="card">Loading evaluation details...</div>
  if (evalQ.isError) return <div className="alert alert-error">{(evalQ.error as Error).message}</div>

  const ev = evalQ.data!
  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ marginTop: 0 }}>Evaluation Details</h1>
        <Link to={`/calls/${ev.call_id}`}>← Back to Call</Link>
      </div>

      {(ev.processing_status === 'COMPLETED_DEGRADED' ||
        ev.processing_status === 'EVALUATION_INTEGRITY_ERROR' ||
        ev.assessment_verdict === 'UNCERTAIN') && (
        <div className="alert alert-warning">
          Degraded or Incomplete Verification: Processing is {ev.processing_status} and verdict is{' '}
          {ev.assessment_verdict}. Missing evidence, unverified provenance, or offline Track 2 AI
          is surfaced honestly without assuming compliance.
        </div>
      )}

      <div className="card" style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
        <StatusBadge value={ev.processing_status} />
        <StatusBadge value={ev.assessment_verdict} />
        <StatusBadge value={ev.coverage_status} />
        <StatusBadge value={ev.overall_severity} />
        <span className="badge badge-uncertain">
          Confidence: {ev.confidence_band} ({ev.calibration_status})
        </span>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>
          Policy-Specific Coverage & Track 1 / Track 2 Matrix
        </h2>
        <table>
          <thead>
            <tr>
              <th>Policy Code</th>
              <th>Required Evidence</th>
              <th>Evidence OK</th>
              <th>Provenance Policy</th>
              <th>Provenance OK</th>
              <th>Track 1</th>
              <th>Track 2</th>
              <th>Policy Verdict</th>
            </tr>
          </thead>
          <tbody>
            {ev.policy_coverage_outcomes.map((p) => (
              <tr key={p.policy_version_id}>
                <td className="mono">{p.policy_code}</td>
                <td className="mono">{p.required_evidence_types.join(', ')}</td>
                <td>{p.evidence_satisfied ? 'Yes' : `No (${p.missing_evidence_types.join(',')})`}</td>
                <td className="mono">{p.minimum_provenance_policy}</td>
                <td>{p.provenance_satisfied ? 'Yes' : 'No'}</td>
                <td>
                  <StatusBadge value={p.track1_outcome} />
                </td>
                <td>
                  <StatusBadge value={p.track2_outcome} />
                </td>
                <td>
                  <StatusBadge value={p.policy_verdict} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Grounded Findings</h2>
          <Link to={`/evaluations/${ev.evaluation_id}/findings`}>Full Finding Inspector →</Link>
        </div>
        {findingsQ.isLoading ? (
          <p>Loading findings...</p>
        ) : !findingsQ.data?.items.length ? (
          <p style={{ color: 'var(--muted)' }}>No grounded policy violations recorded.</p>
        ) : (
          findingsQ.data.items.map((f) => (
            <div
              key={f.finding_id}
              style={{ padding: '0.75rem 0', borderBottom: '1px solid var(--border)' }}
            >
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: 4 }}>
                <strong className="mono">{f.policy_code}</strong>
                {f.rule_id && <span className="mono">{f.rule_id}</span>}
                <StatusBadge value={f.severity} />
                <span className="badge badge-muted">{f.detector_type}</span>
                {f.non_overridable && (
                  <span className="badge badge-critical">NON_OVERRIDABLE CRITICAL</span>
                )}
              </div>
              <p style={{ margin: '0.35rem 0' }}>{f.rationale}</p>
              {f.evidence_references.map((ref) => (
                <div key={ref.evidence_id} className="mono" style={{ color: 'var(--muted)' }}>
                  [{ref.evidence_type}]{' '}
                  {ref.redacted_excerpt || ref.action_summary || ref.check_summary}
                </div>
              ))}
            </div>
          ))
        )}
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Track 2 AI ModelRun Telemetry</h2>
        {!ev.model_runs.length ? (
          <p style={{ color: 'var(--muted)' }}>No Track 2 semantic model execution triggered.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Provider</th>
                <th>Model</th>
                <th>Outcome</th>
                <th>Schema Valid</th>
                <th>Tokens (In / Out)</th>
                <th>Latency</th>
              </tr>
            </thead>
            <tbody>
              {ev.model_runs.map((mr) => (
                <tr key={mr.model_run_id}>
                  <td>{mr.provider}</td>
                  <td className="mono">{mr.model_name}</td>
                  <td>
                    <StatusBadge value={mr.outcome_status} />
                  </td>
                  <td>{mr.schema_valid ? 'Valid' : 'Invalid'}</td>
                  <td>
                    {mr.input_tokens} / {mr.output_tokens}
                  </td>
                  <td>{mr.latency_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
