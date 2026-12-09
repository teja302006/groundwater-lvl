import { Link } from 'react-router-dom'
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  Database,
  FileBarChart2,
  GitCompareArrows,
  History,
  Layers3,
  Sigma,
  Waves,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardHeader } from '../components/Card'
import { EmptyState, ErrorState, LoadingState } from '../components/Feedback'
import { PageHeader } from '../components/PageHeader'
import { StatCard } from '../components/StatCard'
import { useApiResource } from '../hooks/useApiResource'
import { dashboardApi } from '../services/dashboard'
import { formatDateTime, formatNumber } from '../utils/format'

const QUICK_LINKS = [
  { to: '/data', label: 'Data Management', description: 'Add, edit, import measurements', icon: Database, accent: 'text-sky-300' },
  { to: '/newton', label: 'Newton Method', description: 'Divided difference table', icon: Sigma, accent: 'text-cyan-300' },
  { to: '/lagrange', label: 'Lagrange Method', description: 'Basis polynomial construction', icon: Layers3, accent: 'text-violet-300' },
  { to: '/estimation', label: 'Estimation', description: 'Predict levels at any time', icon: Waves, accent: 'text-sky-300' },
  { to: '/comparison', label: 'Comparison', description: 'Holdout MAE, MSE, RMSE', icon: GitCompareArrows, accent: 'text-orange-300' },
  { to: '/reports', label: 'Reports', description: 'Download PDF and CSV', icon: FileBarChart2, accent: 'text-emerald-300' },
]

export function Dashboard() {
  const { data, loading, error, reload } = useApiResource(() => dashboardApi.stats(), [])

  if (loading) return <LoadingState label="Loading database statistics…" />
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return null

  const latest = data.latest_measurement
  const hasSamples = data.trend.some((point) => point.dataset.toLowerCase().includes('sample'))

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Scientific dashboard"
        title="Groundwater Intelligence"
        description="Live statistics and calculation activity computed directly from the SQLite database."
        badge={<span className="chip chip-green"><span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Live database</span>}
        actions={
          <Link to="/estimation" className="btn-primary">
            <Waves size={16} /> New estimation
          </Link>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard label="Groundwater records" value={data.total_records} hint="Across all datasets" icon={Database} accent="blue" />
        <StatCard label="Datasets" value={data.total_datasets} hint="Stored data collections" icon={Layers3} accent="cyan" />
        <StatCard label="Calculations" value={data.total_calculations} hint="Saved interpolation runs" icon={Sigma} accent="violet" />
        <StatCard label="Average level" value={formatNumber(data.average_level, 2)} hint="Mean of all measurements" icon={Activity} accent="green" />
        <StatCard
          label="Latest measurement"
          value={latest ? `${formatNumber(latest.level, 2)} m` : '—'}
          hint={latest ? `Day ${formatNumber(latest.time_position)} · ${latest.dataset_name}` : 'No measurements'}
          icon={Waves}
          accent="orange"
        />
      </div>

      {hasSamples && (
        <div className="rounded-xl border border-ember-400/25 bg-ember-500/10 px-4 py-3 text-xs text-orange-200">
          One or more datasets are labelled illustrative sample data and must not be treated as field measurements.
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader
            title="Groundwater level trend"
            subtitle="All stored measurements ordered by time position"
            icon={BarChart3}
            accent="cyan"
            action={<Link to="/visualization" className="btn-secondary text-xs"><ArrowUpRight size={14} /> Advanced charts</Link>}
          />
          {data.trend.length ? (
            <div className="h-[320px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.trend} margin={{ top: 8, right: 12, left: -10, bottom: 4 }}>
                  <defs>
                    <linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.45} />
                      <stop offset="100%" stopColor="#2563eb" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="label" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} width={50} />
                  <Tooltip
                    contentStyle={{ background: '#071127', border: '1px solid rgba(56,189,248,0.25)', borderRadius: 12 }}
                    labelStyle={{ color: '#e2e8f0' }}
                    formatter={(value, name, item) => [
                      `${formatNumber(value)} ${item.payload.unit || ''}`,
                      'Groundwater level',
                    ]}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Area type="monotone" dataKey="level" name="Measured level" stroke="#22d3ee" strokeWidth={2.5} fill="url(#trendFill)" dot={{ r: 3, fill: '#0ea5e9' }} activeDot={{ r: 6 }} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState title="No measurements yet" description="Add measurements or load the illustrative sample dataset." action={<Link to="/data" className="btn-primary">Go to Data Management</Link>} />
          )}
        </Card>

        <Card>
          <CardHeader title="Recent activity" subtitle="Latest saved calculations and comparisons" icon={History} accent="orange" />
          {data.recent_history.length ? (
            <div className="space-y-2.5">
              {data.recent_history.map((item) => (
                <Link
                  key={`${item.kind}-${item.id}`}
                  to="/history"
                  className="flex items-center justify-between gap-3 rounded-xl border border-white/[0.07] bg-white/[0.025] px-3 py-2.5 transition hover:border-electric-400/30 hover:bg-white/[0.05]"
                >
                  <div className="min-w-0">
                    <p className="truncate text-xs font-medium text-slate-200">{item.dataset_name}</p>
                    <p className="truncate text-[11px] text-slate-500">{item.method} · {formatDateTime(item.created_at)}</p>
                  </div>
                  <span className={`chip shrink-0 ${item.kind === 'comparison' ? 'chip-orange' : 'chip-blue'}`}>
                    {item.kind === 'comparison'
                      ? item.comparison_result
                      : `${formatNumber(item.estimated_result, 2)} m`}
                  </span>
                </Link>
              ))}
            </div>
          ) : (
            <EmptyState title="No saved calculations" description="Run an estimation or comparison to build history." />
          )}
        </Card>
      </div>

      <Card>
        <CardHeader title="Quick navigation" subtitle="Every module is connected to the live backend" icon={ArrowUpRight} accent="blue" />
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {QUICK_LINKS.map((link) => (
            <Link key={link.to} to={link.to} className="glass-card-hover group flex items-center gap-3 rounded-xl border border-white/10 bg-white/[0.03] p-4">
              <link.icon size={20} className={link.accent} />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-slate-100">{link.label}</p>
                <p className="truncate text-xs text-slate-500">{link.description}</p>
              </div>
              <ArrowUpRight size={16} className="text-slate-600 transition group-hover:text-cyan-300" />
            </Link>
          ))}
        </div>
      </Card>
    </div>
  )
}
