import { useMemo, useState } from 'react'
import { Activity, BarChart3, LineChart as LineChartIcon, ScanLine } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceDot,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardHeader } from '../components/Card'
import { EmptyState, ErrorState, LoadingState } from '../components/Feedback'
import { PageHeader } from '../components/PageHeader'
import { EstimationPointInput } from '../components/EstimationPointInput'
import { useWorkspace } from '../context/WorkspaceContext'
import { useApiResource } from '../hooks/useApiResource'
import { visualizationApi } from '../services/visualization'
import { getErrorMessage } from '../services/api'
import { cx, formatNumber } from '../utils/format'

const TOOLTIP_STYLE = { background: '#071127', border: '1px solid rgba(56,189,248,0.25)', borderRadius: 12, fontSize: 12 }

function Toggle({ label, checked, onChange, color }) {
  return (
    <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-slate-300">
      <input type="checkbox" className="h-3.5 w-3.5" style={{ accentColor: color }} checked={checked} onChange={(event) => onChange(event.target.checked)} />
      {label}
    </label>
  )
}

export function VisualizationPage() {
  const { selectedDatasetId, estimationX, setEstimationX, allowExtrapolation, setAllowExtrapolation } = useWorkspace()
  const [showActual, setShowActual] = useState(true)
  const [showNewton, setShowNewton] = useState(true)
  const [showLagrange, setShowLagrange] = useState(true)
  const [showEstimate, setShowEstimate] = useState(true)

  const chart = useApiResource(
    () =>
      selectedDatasetId
        ? visualizationApi.data({
            dataset_id: selectedDatasetId,
            x: estimationX === '' ? undefined : Number(estimationX),
            allow_extrapolation: allowExtrapolation,
          })
        : Promise.resolve(null),
    [selectedDatasetId, estimationX, allowExtrapolation],
  )

  const merged = useMemo(() => {
    if (!chart.data) return []
    const map = new Map()
    chart.data.curves?.forEach((curve) => {
      curve.points.forEach((point) => {
        const key = point.x.toFixed(6)
        const entry = map.get(key) ?? { x: point.x }
        entry[curve.name.includes('Newton') ? 'newton' : 'lagrange'] = point.level
        map.set(key, entry)
      })
    })
    chart.data.actual?.forEach((point) => {
      const key = point.x.toFixed(6)
      const entry = map.get(key) ?? { x: point.x }
      entry.actual = point.level
      entry.label = point.label
      map.set(key, entry)
    })
    return [...map.values()].sort((a, b) => a.x - b.x)
  }, [chart.data])

  const estimate = chart.data?.estimated_point
  const showEstimateMarkers =
    showEstimate && estimate && (allowExtrapolation || estimate.classification !== 'extrapolation')
  const estimateBars = estimate
    ? [
        { method: 'Newton', value: estimate.newton },
        { method: 'Lagrange', value: estimate.lagrange },
      ]
    : []

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Visual analytics"
        title="Visualization"
        description="Interactive charts driven by live backend data: measurements, polynomial curves, estimates, and validation errors."
        badge={<span className="chip chip-cyan"><ScanLine size={13} /> Recharts</span>}
      />

      <Card>
        <EstimationPointInput
          value={estimationX}
          onChange={setEstimationX}
          datasetId={selectedDatasetId}
          allowExtrapolation={allowExtrapolation}
          onToggleExtrapolation={setAllowExtrapolation}
        />
        <div className="mt-5 flex flex-wrap gap-2">
          <Toggle label="Actual measurements" checked={showActual} onChange={setShowActual} color="#22d3ee" />
          <Toggle label="Newton curve" checked={showNewton} onChange={setShowNewton} color="#0ea5e9" />
          <Toggle label="Lagrange curve" checked={showLagrange} onChange={setShowLagrange} color="#f97316" />
          <Toggle label="Estimated marker" checked={showEstimate} onChange={setShowEstimate} color="#fbbf24" />
        </div>
        {chart.error && <div className="mt-4 rounded-xl border border-rose-400/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{getErrorMessage(chart.error)}</div>}
      </Card>

      {!selectedDatasetId ? (
        <Card><EmptyState icon={LineChartIcon} title="Select a dataset" description="Charts appear once a dataset with at least two measurements is selected." /></Card>
      ) : chart.loading ? (
        <Card><LoadingState label="Generating chart data…" /></Card>
      ) : chart.error ? (
        <Card><ErrorState error={chart.error} onRetry={chart.reload} /></Card>
      ) : !chart.data ? null : (
        <div className="space-y-6">
          <Card>
            <CardHeader
              title="Groundwater level vs time"
              subtitle={`${chart.data.dataset_name} · ${chart.data.unit} · ${merged.length} plotted points`}
              icon={LineChartIcon}
              accent="blue"
            />
            <div className="h-[400px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={merged} margin={{ top: 10, right: 16, left: -10, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="x" type="number" domain={['dataMin', 'dataMax']} tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} label={{ value: 'Time position (days)', fill: '#64748b', fontSize: 11, position: 'insideBottom', offset: -4 }} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={56} tickFormatter={(value) => formatNumber(value, 1)} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(value, name) => [formatNumber(value, 4), name]} labelFormatter={(value) => `Day ${formatNumber(value)}`} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  {showActual && <Line type="monotone" dataKey="actual" name="Actual" stroke="#22d3ee" strokeWidth={2.5} dot={{ r: 4, fill: '#22d3ee' }} connectNulls />}
                  {showNewton && <Line type="monotone" dataKey="newton" name="Newton" stroke="#0ea5e9" strokeWidth={2} dot={false} />}
                  {showLagrange && <Line type="monotone" dataKey="lagrange" name="Lagrange" stroke="#f97316" strokeWidth={2} strokeDasharray="5 4" dot={false} />}
                  {showEstimateMarkers && (
                    <>
                      <ReferenceLine x={estimate.x} stroke="#fbbf24" strokeDasharray="4 4" label={{ value: `x = ${formatNumber(estimate.x)}`, fill: '#fbbf24', fontSize: 11 }} />
                      <ReferenceDot x={estimate.x} y={estimate.newton} r={6} fill="#0ea5e9" stroke="#fff" />
                      <ReferenceDot x={estimate.x} y={estimate.lagrange} r={6} fill="#f97316" stroke="#fff" />
                    </>
                  )}
                </LineChart>
              </ResponsiveContainer>
            </div>
            {estimate && (
              <p className="mt-3 text-xs text-slate-400">
                At day {formatNumber(estimate.x)}: Newton <span className="text-sky-300">{formatNumber(estimate.newton, 4)}</span> m ·
                Lagrange <span className="text-orange-300">{formatNumber(estimate.lagrange, 4)}</span> m ·
                <span className={cx('ml-1', estimate.classification === 'extrapolation' ? 'text-orange-300' : 'text-emerald-300')}>
                  {estimate.classification}
                </span>
              </p>
            )}
          </Card>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader title="Validation error metrics" subtitle="From the latest saved comparison" icon={BarChart3} accent="orange" />
              {chart.data.error_metrics.length ? (
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chart.data.error_metrics} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
                      <XAxis dataKey="metric" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} />
                      <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={60} tickFormatter={(value) => formatNumber(value, 2)} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(value) => formatNumber(value, 8)} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Bar dataKey="newton" name="Newton" fill="#0ea5e9" radius={[5, 5, 0, 0]} />
                      <Bar dataKey="lagrange" name="Lagrange" fill="#f97316" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyState icon={Activity} title="No comparison metrics" description="Run Method Comparison to populate this chart." />
              )}
            </Card>

            <Card>
              <CardHeader title="Estimated value markers" subtitle="Both methods at the selected point" icon={Activity} accent="cyan" />
              {estimateBars.length ? (
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={estimateBars} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
                      <XAxis dataKey="method" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} />
                      <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={56} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(value) => `${formatNumber(value, 6)} m`} />
                      <Bar dataKey="value" name="Estimated level" fill="#22d3ee" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyState icon={Activity} title="No estimation point" description="Enter a time position to display estimated markers." />
              )}
            </Card>
          </div>

          <Card>
            <CardHeader
              title="Holdout: actual vs predicted"
              subtitle={chart.data.validation_strategy || 'Run Method Comparison to populate this chart'}
              icon={ScanLine}
              accent="orange"
            />
            {chart.data.actual_vs_predicted?.length ? (
              <div className="h-[320px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chart.data.actual_vs_predicted} margin={{ top: 10, right: 16, left: -10, bottom: 8 }}>
                    <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
                    <XAxis dataKey="x" type="number" domain={['dataMin', 'dataMax']} tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} label={{ value: 'Hidden measurement position (days)', fill: '#64748b', fontSize: 11, position: 'insideBottom', offset: -4 }} />
                    <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={56} tickFormatter={(value) => formatNumber(value, 1)} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(value, name) => [formatNumber(value, 5), name]} labelFormatter={(value) => `Day ${formatNumber(value)}`} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Line type="monotone" dataKey="actual" name="Actual (held out)" stroke="#22d3ee" strokeWidth={2.5} dot={{ r: 4, fill: '#22d3ee' }} />
                    <Line type="monotone" dataKey="newton_predicted" name="Newton predicted" stroke="#0ea5e9" strokeWidth={2} dot={{ r: 3 }} />
                    <Line type="monotone" dataKey="lagrange_predicted" name="Lagrange predicted" stroke="#f97316" strokeWidth={2} strokeDasharray="5 4" dot={{ r: 3 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyState icon={ScanLine} title="No holdout predictions" description="Run Method Comparison to see actual versus predicted validation points." />
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
