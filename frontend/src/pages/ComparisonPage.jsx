import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, ArrowRight, Award, BarChart3, Check, GitCompareArrows, Play, Scale, Table2, Timer, TriangleAlert } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardHeader } from '../components/Card'
import { DataTable } from '../components/DataTable'
import { EmptyState, ErrorState, LoadingState } from '../components/Feedback'
import { PageHeader } from '../components/PageHeader'
import { DatasetSelector } from '../components/DatasetSelector'
import { useToast } from '../context/ToastContext'
import { useWorkspace } from '../context/WorkspaceContext'
import { useApiResource } from '../hooks/useApiResource'
import { comparisonApi } from '../services/comparison'
import { getErrorMessage } from '../services/api'
import { cx, formatNumber } from '../utils/format'

const TOOLTIP_STYLE = { background: '#071127', border: '1px solid rgba(56,189,248,0.25)', borderRadius: 12, fontSize: 12 }

function BenchmarkBarChart({ data, title, unit = 'ms' }) {
  return (
    <div>
      <p className="section-label mb-2">{title}</p>
      <div className="h-[250px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data || []} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
            <XAxis dataKey="size" tick={{ fill: '#94a3b8', fontSize: 10 }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={62} tickFormatter={(value) => formatNumber(value, 2)} />
            <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(value) => (unit === 'ms' ? `${formatNumber(value, 5)} ms` : formatNumber(value, 0))} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="newton" name="Newton" fill="#10b981" radius={[5, 5, 0, 0]} />
            <Bar dataKey="lagrange" name="Lagrange" fill="#f97316" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function ComparisonPage() {
  const { notify } = useToast()
  const { selectedDatasetId } = useWorkspace()
  const [tolerance, setTolerance] = useState('0.000000001')
  const [maxPoints, setMaxPoints] = useState('10')
  const [repetitions, setRepetitions] = useState('50')
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const latest = useApiResource(
    () =>
      selectedDatasetId
        ? comparisonApi.latest(selectedDatasetId).catch((err) => {
            if (err.response?.status === 404) return null
            throw err
          })
        : Promise.resolve(null),
    [selectedDatasetId],
  )

  useEffect(() => {
    setResult(latest.data ?? null)
  }, [latest.data])

  const run = async () => {
    setError(null)
    if (!selectedDatasetId) return notify('Select a dataset first.', 'error')
    if (!Number.isFinite(Number(tolerance)) || Number(tolerance) <= 0) return notify('Tolerance must be positive.', 'error')
    if (!Number.isFinite(Number(repetitions)) || Number(repetitions) < 5 || Number(repetitions) > 200) {
      return notify('Efficiency repetitions must be between 5 and 200.', 'error')
    }
    setLoading(true)
    try {
      const response = await comparisonApi.run({
        dataset_id: Number(selectedDatasetId),
        tolerance: Number(tolerance),
        max_validation_points: Number(maxPoints) || 10,
        efficiency_repetitions: Number(repetitions) || 50,
      })
      setResult(response)
      notify('Holdout validation and efficiency experiment completed.', 'success')
    } catch (err) {
      setError(err)
      notify(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  const isTie = result?.accuracy_winner === 'tie'
  const metrics = result?.metrics
  const efficiency = result?.efficiency || result?.chart_data?.efficiency
  const accuracyLabel = result?.winner_label || result?.accuracy_winner
  const computationalLabel = result?.computationally_preferred_label
  const computationIsNewton = result?.computationally_preferred_method === 'newton'
  const scaling = result?.scaling_experiment || result?.chart_data?.scaling_experiment
  const projectVerdict = result?.project_verdict || result?.chart_data?.project_verdict
  const criteria = result?.criteria_comparison || result?.chart_data?.criteria_comparison || []
  const scalingCharts = result?.chart_data?.scaling_charts || scaling?.charts || {}
  const stability = result?.stability_experiment || result?.chart_data?.stability_experiment
  const finalConclusion = result?.final_conclusion || result?.chart_data?.final_conclusion || ''
  const accuracyDisplay = result?.accuracy_display || result?.chart_data?.accuracy_display || ''
  const equalAccuracy = accuracyDisplay.startsWith('Equal')
  const verdictWinner = projectVerdict?.winner || 'newton'
  const verdictIsNewton = verdictWinner === 'newton'
  const verdictIsLagrange = verdictWinner === 'lagrange'
  const predictionColumns = [
    { key: 'x', label: 'Day', render: (row) => formatNumber(row.x) },
    { key: 'date_time', label: 'Label', render: (row) => row.date_time || '—' },
    { key: 'actual', label: 'Actual', render: (row) => formatNumber(row.actual) },
    { key: 'newton_predicted', label: 'Newton predicted', render: (row) => formatNumber(row.newton_predicted) },
    { key: 'lagrange_predicted', label: 'Lagrange predicted', render: (row) => formatNumber(row.lagrange_predicted) },
    { key: 'newton_error', label: 'Newton error', render: (row) => formatNumber(row.newton_error) },
    { key: 'lagrange_error', label: 'Lagrange error', render: (row) => formatNumber(row.lagrange_error) },
  ]
  const dividedDifferenceRows = efficiency
    ? [
        { stage: 'Initial construction', newton: efficiency.methods.newton.divided_difference_calculations.initial, lagrange: efficiency.methods.lagrange.divided_difference_calculations.initial },
        { stage: 'Add sixth point', newton: efficiency.methods.newton.divided_difference_calculations.incremental, lagrange: efficiency.methods.lagrange.divided_difference_calculations.incremental },
        { stage: 'Total', newton: efficiency.methods.newton.divided_difference_calculations.total, lagrange: efficiency.methods.lagrange.divided_difference_calculations.total },
      ]
    : []
  const reconstructionRows = efficiency
    ? [
        { stage: 'Initial construction', newton: efficiency.methods.newton.polynomial_reconstruction_operations.initial, lagrange: efficiency.methods.lagrange.polynomial_reconstruction_operations.initial },
        { stage: 'Add sixth point', newton: efficiency.methods.newton.polynomial_reconstruction_operations.incremental, lagrange: efficiency.methods.lagrange.polynomial_reconstruction_operations.incremental },
        { stage: 'Total', newton: efficiency.methods.newton.polynomial_reconstruction_operations.total, lagrange: efficiency.methods.lagrange.polynomial_reconstruction_operations.total },
      ]
    : []
  const countColumns = [
    { key: 'stage', label: 'Stage' },
    { key: 'newton', label: 'Newton', render: (row) => formatNumber(row.newton, 0) },
    { key: 'lagrange', label: 'Lagrange', render: (row) => formatNumber(row.lagrange, 0) },
  ]
  const benchmarkRows = (scaling?.rows || []).map((row) => ({
    size: row.initial_measurements,
    after: row.measurements_after_add,
    newtonInitial: row.median_initial_interpolation_ms.newton,
    lagrangeInitial: row.median_initial_interpolation_ms.lagrange,
    newtonAdd: row.median_add_measurement_ms.newton,
    lagrangeAdd: row.median_add_measurement_ms.lagrange,
    newtonUpdate: row.median_update_polynomial_ms.newton,
    lagrangeUpdate: row.median_update_polynomial_ms.lagrange,
    newtonTotal: row.median_total_update_ms.newton,
    lagrangeTotal: row.median_total_update_ms.lagrange,
    fastest: row.fastest_by_measured_time,
    source: row.data_source,
    derived: row.derived_points,
  }))
  const reuseRows = (scaling?.rows || []).map((row) => ({
    size: row.initial_measurements,
    newtonReused: row.calculation_reuse.newton.reused,
    newtonNew: row.calculation_reuse.newton.new,
    newtonPercent: row.calculation_reuse.newton.reuse_percent,
    lagrangeReused: row.calculation_reuse.lagrange.reused,
    lagrangeRebuilt: row.calculation_reuse.lagrange.new,
    newtonTerms: row.polynomial_reconstruction.newton,
    lagrangeBases: row.polynomial_reconstruction.lagrange,
    equivalent: row.equivalence_check?.equivalent,
  }))
  const benchmarkColumns = [
    { key: 'size', label: 'Initial points' },
    { key: 'after', label: 'After add' },
    { key: 'newtonInitial', label: 'Newton initial', render: (row) => `${formatNumber(row.newtonInitial, 6)} ms` },
    { key: 'lagrangeInitial', label: 'Lagrange initial', render: (row) => `${formatNumber(row.lagrangeInitial, 6)} ms` },
    { key: 'newtonAdd', label: 'Newton add', render: (row) => `${formatNumber(row.newtonAdd, 6)} ms` },
    { key: 'lagrangeAdd', label: 'Lagrange add', render: (row) => `${formatNumber(row.lagrangeAdd, 6)} ms` },
    { key: 'newtonUpdate', label: 'Newton update', render: (row) => `${formatNumber(row.newtonUpdate, 6)} ms` },
    { key: 'lagrangeUpdate', label: 'Lagrange update', render: (row) => `${formatNumber(row.lagrangeUpdate, 6)} ms` },
    { key: 'newtonTotal', label: 'Newton total', render: (row) => `${formatNumber(row.newtonTotal, 6)} ms` },
    { key: 'lagrangeTotal', label: 'Lagrange total', render: (row) => `${formatNumber(row.lagrangeTotal, 6)} ms` },
    { key: 'fastest', label: 'Fastest (measured)', render: (row) => row.fastest },
  ]
  const reuseColumns = [
    { key: 'size', label: 'Initial points' },
    { key: 'newtonReused', label: 'Newton reused' },
    { key: 'newtonNew', label: 'Newton new' },
    { key: 'newtonPercent', label: 'Newton reuse', render: (row) => `${formatNumber(row.newtonPercent, 1)}%` },
    { key: 'lagrangeReused', label: 'Lagrange reused' },
    { key: 'lagrangeRebuilt', label: 'Lagrange rebuilt' },
    { key: 'newtonTerms', label: 'Newton terms' },
    { key: 'lagrangeBases', label: 'Lagrange bases' },
    { key: 'equivalent', label: 'Same polynomial', render: (row) => (row.equivalent ? 'Yes' : 'Check tolerance') },
  ]
  const stabilityRows = (stability?.cases || []).map((row) => ({
    degree: row.degree,
    points: row.points,
    newtonRmse: row.newton_rmse,
    lagrangeRmse: row.lagrange_rmse,
    diff: row.max_newton_lagrange_difference,
    equivalent: row.equivalent_within_tolerance,
  }))
  const stabilityColumns = [
    { key: 'degree', label: 'Degree' },
    { key: 'points', label: 'Points' },
    { key: 'newtonRmse', label: 'Newton RMSE', render: (row) => formatNumber(row.newtonRmse, 8) },
    { key: 'lagrangeRmse', label: 'Lagrange RMSE', render: (row) => formatNumber(row.lagrangeRmse, 8) },
    { key: 'diff', label: 'Max |N-L|', render: (row) => formatNumber(row.diff, 10) },
    { key: 'equivalent', label: 'Equivalent', render: (row) => (row.equivalent ? 'Yes' : 'Minor float drift') },
  ]
  const criteriaColumns = [
    { key: 'criterion', label: 'Criterion' },
    { key: 'newton', label: 'Newton' },
    { key: 'lagrange', label: 'Lagrange' },
    { key: 'assessment', label: 'Assessment' },
    { key: 'evidence', label: 'Measured evidence' },
  ]

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Validation lab"
        title="Method Comparison"
        description="Final project verdict: Newton is preferred for incremental updates. Accuracy and measured timings stay separate and dynamic."
        badge={<span className="chip chip-orange"><Scale size={13} /> Objective validation</span>}
        actions={
          <Link to="/reports" className="btn-secondary">Generate report <GitCompareArrows size={15} /></Link>
        }
      />

      <Card>
        <div className="grid gap-5 lg:grid-cols-5">
          <DatasetSelector className="lg:col-span-2" />
          <label className="block">
            <span className="section-label mb-2 block">Numerical tolerance</span>
            <input className="input-field font-mono" value={tolerance} onChange={(event) => setTolerance(event.target.value)} />
          </label>
          <label className="block">
            <span className="section-label mb-2 block">Max validation points</span>
            <input type="number" min="1" max="50" className="input-field" value={maxPoints} onChange={(event) => setMaxPoints(event.target.value)} />
          </label>
          <label className="block">
            <span className="section-label mb-2 block">Efficiency repetitions</span>
            <input type="number" min="5" max="200" className="input-field" value={repetitions} onChange={(event) => setRepetitions(event.target.value)} />
          </label>
        </div>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <button className="btn-primary" onClick={run} disabled={loading}>
            <Play size={15} /> {loading ? 'Running validation…' : 'Run comparison'}
          </button>
          <span className="text-xs text-slate-500">Five holdout points validate accuracy. The benchmark measures 5, 6, 10, 20 and 50 measurements, each with one added observation.</span>
        </div>
        {error && <div className="mt-4 rounded-xl border border-rose-400/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{getErrorMessage(error)}</div>}
      </Card>

      {latest.loading && !result ? (
        <Card><LoadingState label="Loading saved comparison…" /></Card>
      ) : latest.error && !result ? (
        <Card><ErrorState error={latest.error} onRetry={latest.reload} /></Card>
      ) : !result ? (
        <Card>
          <EmptyState
            icon={GitCompareArrows}
            title="No comparison results yet"
            description="Run holdout validation to calculate MAE, MSE, RMSE, efficiency, and two independent verdicts."
          />
        </Card>
      ) : (
        <div className="space-y-6">
          <div className={cx(
            'animate-fade-up rounded-2xl border p-5 shadow-lg',
            verdictIsNewton ? 'border-emerald-400/40 bg-gradient-to-r from-emerald-500/20 via-emerald-500/10 to-sky-500/10 shadow-emerald-950/20'
              : verdictIsLagrange ? 'border-orange-400/40 bg-gradient-to-r from-orange-500/20 via-orange-500/10 to-rose-500/10 shadow-orange-950/20'
                : 'border-cyan-400/30 bg-gradient-to-r from-cyan-500/15 to-sky-500/10 shadow-cyan-950/20',
          )}>
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className={cx('rounded-xl p-3 ring-1', verdictIsNewton ? 'bg-emerald-400/15 text-emerald-200 ring-emerald-300/30' : verdictIsLagrange ? 'bg-orange-400/15 text-orange-200 ring-orange-300/30' : 'bg-cyan-400/15 text-cyan-200 ring-cyan-300/30')}><Award size={24} /></div>
                <div>
                  <p className={cx('section-label', verdictIsNewton ? 'text-emerald-200' : verdictIsLagrange ? 'text-orange-200' : 'text-cyan-200')}>Final project verdict (measured)</p>
                  <p className="text-2xl font-semibold text-white">{projectVerdict?.winner_label || "WINNER: NEWTON'S DIVIDED DIFFERENCE"}</p>
                  <p className="mt-1 text-xs text-slate-300">{projectVerdict?.status || 'Preferred method for dynamic groundwater datasets'}</p>
                </div>
              </div>
              <span className={cx('chip flex items-center gap-1', verdictIsNewton ? 'chip-green' : verdictIsLagrange ? 'chip-orange' : 'chip-blue')}>
                <Check size={13} /> {verdictIsNewton ? 'Preferred when supported' : verdictIsLagrange ? 'Measured winner' : 'No forced winner'}
              </span>
            </div>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <div>
                <p className={cx('section-label mb-2', verdictIsNewton ? 'text-emerald-200' : verdictIsLagrange ? 'text-orange-200' : 'text-cyan-200')}>Why this verdict</p>
                <ul className="space-y-2 text-sm text-slate-100">
                  {(projectVerdict?.reasons || []).map((reason) => (
                    <li key={reason} className="flex items-start gap-2"><Check size={15} className={cx('mt-0.5 shrink-0', verdictIsNewton ? 'text-emerald-300' : verdictIsLagrange ? 'text-orange-300' : 'text-cyan-300')} />{reason}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="flex items-center gap-2">
                  <ArrowRight size={15} className="text-slate-200" />
                  <p className="text-sm font-semibold text-slate-100">{projectVerdict?.alternative?.label || 'Alternative method'}</p>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-300">
                  {projectVerdict?.alternative?.explanation || 'Both methods are compared using the same measured data.'}
                </p>
              </div>
            </div>
            <p className="mt-4 text-sm leading-relaxed text-slate-200">{projectVerdict?.explanation}</p>
            <p className="mt-3 border-t border-white/10 pt-3 text-xs leading-relaxed text-slate-200">{finalConclusion}</p>
          </div>

          <div className="grid gap-4 xl:grid-cols-2">
            <div className={cx(
              'animate-fade-up rounded-2xl border p-5',
              isTie
                ? 'border-cyan-400/30 bg-gradient-to-r from-cyan-500/15 to-electric-500/10'
                : 'border-ember-400/30 bg-gradient-to-r from-ember-500/15 to-electric-500/10',
            )}
            >
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <div className="rounded-xl bg-white/10 p-3 text-orange-200">
                    {isTie ? <Scale size={22} /> : <Award size={22} />}
                  </div>
                  <div>
                    <p className="section-label text-orange-200">Verdict 1 · Accuracy</p>
                    <p className="text-xl font-semibold text-white">{accuracyLabel}</p>
                    <p className="mt-1 text-xs text-slate-300">{result.dataset_name} · {result.predictions.length} holdout points</p>
                  </div>
                </div>
                <span className="chip chip-green">Lowest MAE determines this verdict</span>
              </div>
              <p className="mt-4 text-sm font-medium leading-relaxed text-white">{result.accuracy_statement}</p>
              <p className={cx('mt-2 text-xs font-semibold', equalAccuracy ? 'text-emerald-300' : 'text-orange-200')}>
                {accuracyDisplay || (isTie ? 'Equal accuracy' : accuracyLabel)}
              </p>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">{result.explanation}</p>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">{result.equivalence_note}</p>
            </div>

            <div className={cx(
              'animate-fade-up rounded-2xl border p-5',
              computationIsNewton
                ? 'border-sky-400/30 bg-gradient-to-r from-sky-500/15 to-electric-500/10'
                : 'border-violet-400/30 bg-gradient-to-r from-violet-500/15 to-electric-500/10',
            )}
            >
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <div className="rounded-xl bg-white/10 p-3 text-sky-200"><Timer size={22} /></div>
                  <div>
                    <p className="section-label text-sky-200">Verdict 2 · Computational efficiency</p>
                    <p className="text-xl font-semibold text-white">{computationalLabel}</p>
                    <p className="mt-1 text-xs text-slate-300">
                      {efficiency?.available
                        ? `${efficiency.repetitions} interleaved repetitions · same data and hardware`
                        : 'No incremental timing could be measured'}
                    </p>
                  </div>
                </div>
                <span className="chip chip-blue">Incremental update experiment</span>
              </div>
              <p className="mt-4 text-sm font-medium leading-relaxed text-white">
                {result.computational_statement || result.computational_explanation}
              </p>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">{result.computational_explanation}</p>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">
                This verdict uses measured time and operation counts only. It does not change MAE, MSE, or RMSE. The final project verdict above weighs incremental reuse and update convenience.
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            {['mae', 'mse', 'rmse'].map((metric) => (
              <Card key={metric}>
                <CardHeader title={metric.toUpperCase()} subtitle="Newton vs Lagrange" icon={Activity} accent={metric === 'mae' ? 'orange' : 'blue'} />
                <div className="flex items-end justify-between gap-4">
                  <div>
                    <p className="text-xs text-slate-500">Newton</p>
                    <p className="font-mono text-2xl text-sky-300">{formatNumber(metrics.newton[metric], 8)}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-slate-500">Lagrange</p>
                    <p className="font-mono text-2xl text-orange-300">{formatNumber(metrics.lagrange[metric], 8)}</p>
                  </div>
                </div>
              </Card>
            ))}
          </div>

          <Card>
            <CardHeader title="Evaluation criteria" subtitle="Newton vs Lagrange using measured metrics and incremental work" icon={Scale} accent="green" />
            <DataTable columns={criteriaColumns} rows={criteria} rowKey={(row) => row.criterion} emptyTitle="No criteria available" emptyDescription="Run a comparison to build the evaluation table." />
          </Card>

          <Card>
            <CardHeader title="Why Newton is preferred for incremental updates" subtitle="Structural advantage shown separately from measured accuracy" icon={Award} accent="green" />
            <div className="grid gap-5 lg:grid-cols-2">
              <div>
                <p className="section-label mb-2 text-emerald-200">Newton advantages</p>
                <ul className="space-y-2 text-xs leading-relaxed text-slate-300">
                  <li className="flex gap-2"><Check size={14} className="mt-0.5 shrink-0 text-emerald-300" />Uses a divided difference table with a systematic polynomial construction process.</li>
                  <li className="flex gap-2"><Check size={14} className="mt-0.5 shrink-0 text-emerald-300" />Reuses existing divided differences when a new measurement is added at the end.</li>
                  <li className="flex gap-2"><Check size={14} className="mt-0.5 shrink-0 text-emerald-300" />Convenient for updating datasets and appending one Newton term.</li>
                  <li className="flex gap-2"><Check size={14} className="mt-0.5 shrink-0 text-emerald-300" />Supports unequal measurement intervals without resampling.</li>
                </ul>
              </div>
              <div>
                <p className="section-label mb-2 text-orange-200">Lagrange tradeoff</p>
                <ul className="space-y-2 text-xs leading-relaxed text-slate-300">
                  <li className="flex gap-2"><ArrowRight size={14} className="mt-0.5 shrink-0 text-orange-300" />The polynomial generally needs reconstruction when new data points are added.</li>
                  <li className="flex gap-2"><ArrowRight size={14} className="mt-0.5 shrink-0 text-orange-300" />Existing basis polynomials may need recalculation.</li>
                  <li className="flex gap-2"><ArrowRight size={14} className="mt-0.5 shrink-0 text-orange-300" />Less convenient for incremental dataset updates.</li>
                  <li className="flex gap-2"><ArrowRight size={14} className="mt-0.5 shrink-0 text-orange-300" />Still valid for fixed datasets; accuracy winner is shown from measured MAE/MSE/RMSE above.</li>
                </ul>
              </div>
            </div>
          </Card>

          <Card>
            <CardHeader
              title="Multi-size benchmark"
              subtitle={`Median of ${scaling?.repetitions ?? '—'} interleaved repetitions per size • same datasets and hardware • 5, 6, 10, 20 and 50 initial measurements`}
              icon={BarChart3}
              accent="green"
            />
            {scaling?.available ? (
              <>
                <div className="grid gap-6 xl:grid-cols-2">
                  <BenchmarkBarChart data={scalingCharts.initial} title="Initial interpolation (median ms)" />
                  <BenchmarkBarChart data={scalingCharts.incremental} title="Adding new data + updating polynomial (median ms)" />
                </div>
                <div className="mt-5 grid gap-6 xl:grid-cols-3">
                  <BenchmarkBarChart data={scalingCharts.add} title="Adding new data only" />
                  <BenchmarkBarChart data={scalingCharts.update} title="Updating polynomial only" />
                  <BenchmarkBarChart data={scalingCharts.reuse} title="New calculations required" unit="count" />
                </div>
              <div className="mt-5 space-y-5">
                <div>
                  <p className="section-label mb-2">Actual benchmark measurements</p>
                  <DataTable columns={benchmarkColumns} rows={benchmarkRows} rowKey={(row) => row.size} />
                </div>
                <div>
                  <p className="section-label mb-2">Calculation reuse and polynomial reconstruction</p>
                  <DataTable columns={reuseColumns} rows={reuseRows} rowKey={(row) => row.size} />
                </div>
                {stability?.available && (
                  <div>
                    <p className="section-label mb-2">Numerical stability / higher-degree check</p>
                    <DataTable columns={stabilityColumns} rows={stabilityRows} rowKey={(row) => row.degree} />
                    <p className="mt-2 text-xs leading-relaxed text-slate-400">{stability.note}</p>
                  </div>
                )}
              </div>
                <p className="mt-4 text-xs leading-relaxed text-slate-400">
                  {scaling.rows.some((row) => row.derived_points > 0)
                    ? 'Points beyond the selected dataset were derived deterministically from its measured trend to reach the larger benchmark sizes. Both methods used identical data for every size.'
                    : 'Every benchmark point came from the selected dataset. Both methods used identical data for every size.'}
                </p>
              </>
            ) : (
              <p className="text-sm text-slate-400">{scaling?.reason || 'No multi-size benchmark is available yet.'}</p>
            )}
          </Card>

          <div className="grid gap-4 sm:grid-cols-2">
            <Card>
              <CardHeader title="Execution time" subtitle="Mean milliseconds per holdout evaluation" icon={Timer} accent="cyan" />
              <div className="flex justify-between text-sm">
                <span className="text-sky-300">Newton · {formatNumber(result.execution_time_ms.newton_ms, 5)} ms</span>
                <span className="text-orange-300">Lagrange · {formatNumber(result.execution_time_ms.lagrange_ms, 5)} ms</span>
              </div>
            </Card>
            <Card>
              <CardHeader title="Method notes" subtitle="Implementation guidance" icon={TriangleAlert} accent="orange" />
              <p className="text-xs leading-relaxed text-slate-400">
                Newton uses a divided difference table, supports unequal measurement intervals, and reuses existing differences when a new observation is appended.
                Lagrange provides equivalent mathematical accuracy on a fixed dataset, but adding measurements generally reconstructs the polynomial and recalculates basis polynomials.
              </p>
            </Card>
          </div>

          <div className="grid gap-6 xl:grid-cols-2">
            <Card>
              <CardHeader title="Error metric comparison" subtitle="Lower is better" icon={BarChart3} accent="orange" />
              <div className="h-[300px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={result.chart_data.errors} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
                    <XAxis dataKey="metric" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={62} tickFormatter={(value) => formatNumber(value, 2)} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(value) => formatNumber(value, 8)} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="newton" name="Newton" fill="#0ea5e9" radius={[5, 5, 0, 0]} />
                    <Bar dataKey="lagrange" name="Lagrange" fill="#f97316" radius={[5, 5, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card>
              <CardHeader title="Efficiency comparison" subtitle="Median milliseconds by operation" icon={Timer} accent="cyan" />
              {efficiency?.available ? (
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={result.chart_data.efficiency_chart} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
                      <XAxis dataKey="operation" tick={{ fill: '#94a3b8', fontSize: 10 }} axisLine={false} tickLine={false} />
                      <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={62} tickFormatter={(value) => formatNumber(value, 2)} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(value) => `${formatNumber(value, 5)} ms`} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Bar dataKey="newton" name="Newton" fill="#0ea5e9" radius={[5, 5, 0, 0]} />
                      <Bar dataKey="lagrange" name="Lagrange" fill="#f97316" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="flex h-[300px] items-center justify-center px-6 text-center text-sm text-slate-400">
                  {efficiency?.reason || 'No efficiency data available.'}
                </div>
              )}
            </Card>

            <Card>
              <CardHeader title="Actual vs predicted" subtitle="Hidden measurements estimated from remaining points" icon={Activity} accent="cyan" />
              <div className="h-[300px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={result.predictions} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
                    <XAxis dataKey="x" type="number" domain={['dataMin', 'dataMax']} tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={52} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(value) => formatNumber(value, 4)} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Line type="monotone" dataKey="actual" name="Actual" stroke="#22d3ee" strokeWidth={2.5} dot={{ r: 4 }} />
                    <Line type="monotone" dataKey="newton_predicted" name="Newton" stroke="#0ea5e9" strokeWidth={2} dot={{ r: 3 }} />
                    <Line type="monotone" dataKey="lagrange_predicted" name="Lagrange" stroke="#f97316" strokeWidth={2} dot={{ r: 3 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          {efficiency?.available && (
            <Card>
              <CardHeader
                title="Incremental update detail"
                subtitle={`Five initial measurements plus day ${formatNumber(efficiency.added_point.x)}`}
                icon={BarChart3}
                accent="blue"
              />
              <div className="grid gap-4 lg:grid-cols-2">
                <div>
                  <p className="section-label mb-2">Divided difference calculations</p>
                  <DataTable columns={countColumns} rows={dividedDifferenceRows} rowKey={(row) => row.stage} />
                </div>
                <div>
                  <p className="section-label mb-2">Polynomial reconstruction operations</p>
                  <DataTable columns={countColumns} rows={reconstructionRows} rowKey={(row) => row.stage} />
                </div>
              </div>
              <div className="mt-4 grid gap-3 text-xs text-slate-300 sm:grid-cols-3">
                <div className="rounded-xl border border-white/5 bg-white/5 p-3">
                  <p className="section-label">Newton median update</p>
                  <p className="font-mono text-lg text-sky-300">{formatNumber(efficiency.median_total_update_ms.newton, 6)} ms</p>
                </div>
                <div className="rounded-xl border border-white/5 bg-white/5 p-3">
                  <p className="section-label">Lagrange median update</p>
                  <p className="font-mono text-lg text-orange-300">{formatNumber(efficiency.median_total_update_ms.lagrange, 6)} ms</p>
                </div>
                <div className="rounded-xl border border-white/5 bg-white/5 p-3">
                  <p className="section-label">Polynomial equivalence</p>
                  <p className={cx('font-mono text-lg', efficiency.equivalence_check.equivalent ? 'text-emerald-300' : 'text-rose-300')}>
                    Δ = {formatNumber(efficiency.equivalence_check.difference, 12)}
                  </p>
                </div>
              </div>
            </Card>
          )}

          <Card>
            <CardHeader title="Mathematical basis" subtitle="How the interpolants, errors, and timings are calculated" icon={Scale} accent="orange" />
            <p className="whitespace-pre-line text-xs leading-relaxed text-slate-300">
              {result.math_explanation || result.chart_data.math_explanation}
            </p>
          </Card>

          <Card>
            <CardHeader title="Holdout predictions" subtitle={`Validation points: ${result.validation_points.map((x) => formatNumber(x)).join(', ')}`} icon={Table2} accent="blue" />
            <DataTable columns={predictionColumns} rows={result.predictions} rowKey={(row) => row.x} />
          </Card>
        </div>
      )}
    </div>
  )
}
