import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Calculator, ChevronRight, Info, Sigma, Table2 } from 'lucide-react'
import { Card, CardHeader } from '../components/Card'
import { DataTable } from '../components/DataTable'
import { EmptyState, ErrorState } from '../components/Feedback'
import { EstimationPointInput } from '../components/EstimationPointInput'
import { FormulaBlock, StepsList } from '../components/MathDisplay'
import { PageHeader } from '../components/PageHeader'
import { ClassificationBadge } from '../components/MethodBadge'
import { useToast } from '../context/ToastContext'
import { useWorkspace } from '../context/WorkspaceContext'
import { interpolationApi } from '../services/interpolation'
import { getErrorMessage } from '../services/api'
import { formatNumber } from '../utils/format'

const CONFIG = {
  newton: {
    title: 'Newton Interpolation',
    eyebrow: 'Divided differences',
    description: 'Builds the Newton-form polynomial from a divided difference table. Unequal time intervals are handled directly.',
    formula: 'P(x) = f[x₀] + f[x₀,x₁](x−x₀) + f[x₀,x₁,x₂](x−x₀)(x−x₁) + …',
    action: 'Compute Newton interpolation',
    color: 'chip-blue',
  },
  lagrange: {
    title: 'Lagrange Interpolation',
    eyebrow: 'Basis polynomials',
    description: 'Constructs each Lagrange basis polynomial explicitly and sums the weighted contributions.',
    formula: 'P(x) = Σ yᵢ Lᵢ(x), where Lᵢ(x) = Πⱼ≠ᵢ (x−xⱼ)/(xᵢ−xⱼ)',
    action: 'Compute Lagrange interpolation',
    color: 'chip-cyan',
  },
}

export function InterpolationDetail({ method }) {
  const config = CONFIG[method]
  const { notify } = useToast()
  const { selectedDatasetId, estimationX, setEstimationX, allowExtrapolation, setAllowExtrapolation } = useWorkspace()
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setError(null)
    if (!selectedDatasetId) return notify('Select a dataset first.', 'error')
    if (estimationX === '' || !Number.isFinite(Number(estimationX))) return notify('Enter a valid estimation point.', 'error')
    setLoading(true)
    try {
      const payload = {
        dataset_id: Number(selectedDatasetId),
        x: Number(estimationX),
        allow_extrapolation: allowExtrapolation,
      }
      const response = method === 'newton' ? await interpolationApi.newton(payload) : await interpolationApi.lagrange(payload)
      setResult(response)
      notify(`${config.title} completed and saved to history.`, 'success')
    } catch (err) {
      setError(err)
      setResult(null)
      notify(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  const pointColumns = [
    { key: 'time_position', label: 'Day', render: (row) => formatNumber(row.time_position) },
    { key: 'level', label: 'Level', render: (row) => <span className="font-mono text-cyan-200">{formatNumber(row.level)}</span> },
    { key: 'date_time', label: 'Date / label', render: (row) => row.date_time || '—' },
  ]

  const dividedColumns = result
    ? result.table_headers.map((header, index) => ({
        key: `col-${index}`,
        label: header,
        render: (row) => (row[index] === null || row[index] === undefined ? '—' : formatNumber(row[index], 8)),
      }))
    : []
  const dividedRows = result?.divided_difference_table?.map((row, index) => ({
    id: index,
    ...Object.fromEntries(row.map((value, column) => [`col-${column}`, value])),
  })) ?? []

  const basisColumns = [
    { key: 'index', label: 'i' },
    { key: 'xi', label: 'xᵢ', render: (row) => formatNumber(row.xi) },
    { key: 'yi', label: 'yᵢ', render: (row) => formatNumber(row.yi) },
    { key: 'denominator', label: 'Denominator', render: (row) => formatNumber(row.denominator, 8) },
    { key: 'basis_value', label: `Lᵢ(${formatNumber(result?.x)})`, render: (row) => formatNumber(row.basis_value, 8) },
    { key: 'contribution', label: 'yᵢ·Lᵢ(x)', render: (row) => formatNumber(row.contribution, 8) },
  ]

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow={config.eyebrow}
        title={config.title}
        description={config.description}
        badge={<span className={`chip ${config.color}`}><Sigma size={13} /> Polynomial method</span>}
        actions={<Link to="/comparison" className="btn-secondary">Compare both methods <ChevronRight size={15} /></Link>}
      />

      <Card>
        <div className="flex items-center gap-2.5 border-b border-white/[0.07] pb-4">
          <div className="rounded-lg bg-electric-500/15 p-2 text-sky-300"><Info size={16} /></div>
          <div className="formula-box flex-1">{config.formula}</div>
        </div>
        <div className="mt-5">
          <EstimationPointInput
            value={estimationX}
            onChange={setEstimationX}
            datasetId={selectedDatasetId}
            allowExtrapolation={allowExtrapolation}
            onToggleExtrapolation={setAllowExtrapolation}
          />
        </div>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <button className="btn-primary" onClick={calculate} disabled={loading}>
            <Calculator size={16} /> {loading ? 'Computing…' : config.action}
          </button>
          <span className="text-xs text-slate-500">Every calculation is stored in SQLite history.</span>
        </div>
        {error && <div className="mt-4 rounded-xl border border-rose-400/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{getErrorMessage(error)}</div>}
      </Card>

      {!result ? (
        <Card>
          <EmptyState
            icon={Sigma}
            title="No calculation yet"
            description="Choose a dataset and a time position, then run the interpolation to see the full derivation."
          />
        </Card>
      ) : (
        <div className="space-y-6">
          <Card className="border-electric-400/25 bg-gradient-to-br from-electric-500/[0.09] to-transparent">
            <div className="flex flex-wrap items-end justify-between gap-5">
              <div>
                <p className="section-label">Estimated groundwater level</p>
                <p className="mt-1 text-4xl font-semibold text-white">
                  {formatNumber(result.estimate, 6)} <span className="text-lg text-slate-400">m</span>
                </p>
                <p className="mt-2 text-xs text-slate-400">
                  at day {formatNumber(result.x)} · {result.point_count} measurements · range {formatNumber(result.x_min)}–{formatNumber(result.x_max)} days
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <ClassificationBadge value={result.classification} />
                <span className="chip">{method === 'newton' ? 'Newton form' : 'Lagrange form'}</span>
                {result.calculation_id && <span className="chip chip-green">Saved #{result.calculation_id}</span>}
              </div>
            </div>
            {result.warnings?.length > 0 && (
              <p className="mt-4 rounded-lg border border-ember-400/25 bg-ember-500/10 px-3 py-2 text-xs text-orange-200">
                {result.warnings.join(' ')}
              </p>
            )}
          </Card>

          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <CardHeader title="Interpolation equations" subtitle="Newton form and expanded power basis" icon={Sigma} accent="blue" />
              <div className="space-y-4">
                <FormulaBlock label={method === 'newton' ? 'Newton form' : 'Lagrange summation form'} value={result.equation} />
                <FormulaBlock label="Expanded polynomial" value={result.expanded_equation} />
              </div>
            </Card>
            <Card>
              <CardHeader title="Input dataset" subtitle="Sorted by time position" icon={Table2} accent="cyan" />
              <DataTable columns={pointColumns} rows={result.points ?? []} />
            </Card>
          </div>

          {method === 'newton' ? (
            <Card>
              <CardHeader title="Divided difference table" subtitle="Coefficients are the first entry of each column" icon={Table2} accent="blue" />
              <DataTable columns={dividedColumns} rows={dividedRows} rowKey={(row) => row.id} className="max-h-[420px]" />
              <div className="mt-4 flex flex-wrap gap-2">
                {result.coefficients.map((coefficient, index) => (
                  <span key={index} className="chip chip-blue font-mono">c{index} = {formatNumber(coefficient, 8)}</span>
                ))}
              </div>
            </Card>
          ) : (
            <Card>
              <CardHeader title="Lagrange basis functions" subtitle="Evaluated at the selected estimation point" icon={Table2} accent="cyan" />
              <DataTable columns={basisColumns} rows={result.basis_functions ?? []} />
              <div className="mt-4 space-y-2">
                {result.basis_functions.map((basis) => (
                  <p key={basis.index} className="formula-box text-[11px]">{basis.expression}</p>
                ))}
              </div>
            </Card>
          )}

          <Card>
            <CardHeader title="Calculation trace" subtitle="Term-by-term evaluation without intermediate rounding" icon={Calculator} accent="orange" />
            <StepsList steps={result.steps} />
          </Card>
        </div>
      )}
    </div>
  )
}
