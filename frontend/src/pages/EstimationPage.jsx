import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Calculator, CheckCircle2, GitCompareArrows, Sigma, Table2, Waves } from 'lucide-react'
import { Card, CardHeader } from '../components/Card'
import { DataTable } from '../components/DataTable'
import { EmptyState, ErrorState } from '../components/Feedback'
import { EstimationPointInput } from '../components/EstimationPointInput'
import { FormulaBlock, StepsList } from '../components/MathDisplay'
import { PageHeader } from '../components/PageHeader'
import { ClassificationBadge } from '../components/MethodBadge'
import { useToast } from '../context/ToastContext'
import { useWorkspace } from '../context/WorkspaceContext'
import { useApiResource } from '../hooks/useApiResource'
import { datasetsApi } from '../services/datasets'
import { estimationApi } from '../services/estimation'
import { getErrorMessage } from '../services/api'
import { cx, formatNumber } from '../utils/format'

const METHODS = [
  { value: 'newton', label: 'Newton', hint: 'Divided differences' },
  { value: 'lagrange', label: 'Lagrange', hint: 'Basis polynomials' },
  { value: 'both', label: 'Both', hint: 'Verify equivalence' },
]

export function EstimationPage() {
  const { notify } = useToast()
  const { selectedDatasetId, estimationX, setEstimationX, allowExtrapolation, setAllowExtrapolation } = useWorkspace()
  const [method, setMethod] = useState('both')
  const [dateLabel, setDateLabel] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const dataset = useApiResource(
    () => (selectedDatasetId ? datasetsApi.get(selectedDatasetId) : Promise.resolve(null)),
    [selectedDatasetId],
  )

  const calculate = async () => {
    setError(null)
    if (!selectedDatasetId) return notify('Select a dataset first.', 'error')
    if (estimationX === '' || !Number.isFinite(Number(estimationX))) return notify('Enter a valid estimation point.', 'error')
    setLoading(true)
    try {
      const response = await estimationApi.estimate({
        dataset_id: Number(selectedDatasetId),
        x: Number(estimationX),
        method,
        date_time: dateLabel.trim() || null,
        allow_extrapolation: allowExtrapolation,
      })
      setResult(response)
      dataset.reload()
      notify('Estimation completed and saved to history.', 'success')
    } catch (err) {
      setError(err)
      setResult(null)
      notify(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  const pointColumns = [
    { key: 'date_time', label: 'Date / label', render: (row) => row.date_time || '—' },
    { key: 'time_position', label: 'Day', render: (row) => formatNumber(row.time_position) },
    { key: 'level', label: 'Level (m)', render: (row) => formatNumber(row.level) },
    {
      key: 'marker',
      label: 'Relation to estimate',
      render: (row) =>
        result && Math.abs(row.time_position - result.x) < 1e-9 ? (
          <span className="chip chip-orange">Estimation point</span>
        ) : (
          <span className="text-slate-500">Measured</span>
        ),
    },
  ]

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Estimation engine"
        title="Groundwater Estimation"
        description="Estimate groundwater levels at any time position using either or both polynomial methods."
        badge={<span className="chip chip-blue"><Waves size={13} /> Live calculation</span>}
        actions={<Link to="/visualization" className="btn-secondary">View charts <GitCompareArrows size={15} /></Link>}
      />

      <Card>
        <EstimationPointInput
          value={estimationX}
          onChange={setEstimationX}
          datasetId={selectedDatasetId}
          allowExtrapolation={allowExtrapolation}
          onToggleExtrapolation={setAllowExtrapolation}
        />
        <div className="mt-5 grid gap-5 lg:grid-cols-2">
          <div>
            <p className="section-label mb-2">Method</p>
            <div className="grid gap-2 sm:grid-cols-3">
              {METHODS.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => setMethod(option.value)}
                  className={cx(
                    'rounded-xl border px-3 py-3 text-left transition',
                    method === option.value
                      ? 'border-electric-400/50 bg-electric-500/15 shadow-glow'
                      : 'border-white/10 bg-white/[0.03] hover:border-cyan-400/30',
                  )}
                >
                  <span className="block text-sm font-medium text-slate-100">{option.label}</span>
                  <span className="block text-[11px] text-slate-500">{option.hint}</span>
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="section-label mb-2 block" htmlFor="date-label">Date / label for this estimate (optional)</label>
            <input id="date-label" className="input-field" value={dateLabel} onChange={(event) => setDateLabel(event.target.value)} placeholder="e.g. 2026-Q2 forecast" />
          </div>
        </div>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <button className="btn-primary" onClick={calculate} disabled={loading}>
            <Calculator size={16} /> {loading ? 'Estimating…' : 'Estimate groundwater level'}
          </button>
          <span className="text-xs text-slate-500">Extrapolation is blocked unless explicitly enabled.</span>
        </div>
        {error && <div className="mt-4 rounded-xl border border-rose-400/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{getErrorMessage(error)}</div>}
      </Card>

      {!result ? (
        <Card>
          <EmptyState icon={Sigma} title="No estimate yet" description="Select a dataset, choose a method, and run the estimation to see equations and steps." />
        </Card>
      ) : (
        <>
          <Card className="border-electric-400/25">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <p className="section-label">Estimation summary</p>
                <p className="mt-1 text-2xl font-semibold text-white">{result.dataset_name} · day {formatNumber(result.x)}</p>
                <p className="mt-1 text-xs text-slate-400">{dateLabel || 'No label provided'}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <ClassificationBadge value={result.classification} />
                {result.calculation_ids.map((id) => <span key={id} className="chip chip-green"><CheckCircle2 size={12} /> Saved #{id}</span>)}
              </div>
            </div>
            <p className="mt-4 rounded-lg border border-cyan-400/20 bg-cyan-500/[0.07] px-3 py-2 text-xs text-cyan-200">{result.comparison_note}</p>
          </Card>

          <div className={cx('grid gap-5', Object.keys(result.results).length > 1 ? 'lg:grid-cols-2' : 'grid-cols-1')}>
            {Object.values(result.results).map((item) => (
              <Card key={item.method}>
                <CardHeader
                  title={item.method === 'newton' ? 'Newton result' : 'Lagrange result'}
                  subtitle={`${item.point_count} measurements · ${item.classification}`}
                  icon={Sigma}
                  accent={item.method === 'newton' ? 'blue' : 'cyan'}
                />
                <p className="text-3xl font-semibold text-white">{formatNumber(item.estimate, 6)} <span className="text-base text-slate-400">m</span></p>
                <div className="mt-4 space-y-4">
                  <FormulaBlock label="Equation" value={item.equation} />
                  <FormulaBlock label="Expanded polynomial" value={item.expanded_equation} />
                  <StepsList steps={item.steps} />
                </div>
              </Card>
            ))}
          </div>

          <Card>
            <CardHeader title="Actual measurements" subtitle="The same input points used for the estimate" icon={Table2} accent="orange" />
            <DataTable columns={pointColumns} rows={dataset.data?.measurements ?? []} />
          </Card>
        </>
      )}
    </div>
  )
}
