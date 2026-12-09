import { useState } from 'react'
import { Eye, History as HistoryIcon, Trash2 } from 'lucide-react'
import { Card, CardHeader } from '../components/Card'
import { DataTable } from '../components/DataTable'
import { EmptyState, ErrorState, LoadingState } from '../components/Feedback'
import { Modal } from '../components/Modal'
import { PageHeader } from '../components/PageHeader'
import { useToast } from '../context/ToastContext'
import { useApiResource, useDebounce } from '../hooks/useApiResource'
import { historyApi } from '../services/history'
import { getErrorMessage } from '../services/api'
import { formatDateTime, formatNumber } from '../utils/format'

export function HistoryPage() {
  const { notify } = useToast()
  const history = useApiResource(() => historyApi.list(), [])
  const [kind, setKind] = useState('all')
  const [query, setQuery] = useState('')
  const [detail, setDetail] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const debouncedQuery = useDebounce(query)

  const rows = (history.data ?? []).filter((item) => {
    if (kind !== 'all' && item.kind !== kind) return false
    const text = `${item.dataset_name} ${item.method} ${item.comparison_result || ''}`.toLowerCase()
    return !debouncedQuery || text.includes(debouncedQuery.toLowerCase())
  })

  const open = async (item) => {
    setDetailLoading(true)
    try {
      const response = await historyApi.detail(item.kind, item.id)
      setDetail(response)
    } catch (error) {
      notify(getErrorMessage(error), 'error')
    } finally {
      setDetailLoading(false)
    }
  }

  const remove = async (item) => {
    if (!window.confirm(`Delete this ${item.kind} record?`)) return
    try {
      await historyApi.remove(item.kind, item.id)
      notify('History record deleted.', 'success')
      history.reload()
      if (detail?.item.id === item.id && detail?.item.kind === item.kind) setDetail(null)
    } catch (error) {
      notify(getErrorMessage(error), 'error')
    }
  }

  const columns = [
    { key: 'kind', label: 'Type', render: (row) => <span className={`chip ${row.kind === 'comparison' ? 'chip-orange' : 'chip-blue'}`}>{row.kind}</span> },
    { key: 'created_at', label: 'Date', render: (row) => formatDateTime(row.created_at) },
    { key: 'dataset_name', label: 'Dataset' },
    { key: 'method', label: 'Method', render: (row) => <span className="font-mono text-xs text-slate-300">{row.method}</span> },
    { key: 'estimation_point', label: 'Point', render: (row) => (row.estimation_point == null ? '—' : formatNumber(row.estimation_point)) },
    { key: 'estimated_result', label: 'Result', render: (row) => (row.estimated_result == null ? '—' : `${formatNumber(row.estimated_result, 5)} m`) },
    { key: 'comparison_result', label: 'Comparison', render: (row) => row.comparison_result || '—' },
    {
      key: 'actions',
      label: 'Actions',
      align: 'right',
      render: (row) => (
        <div className="flex justify-end gap-1.5">
          <button className="rounded-lg border border-white/10 p-1.5 text-slate-300 hover:border-cyan-400/40 hover:text-cyan-300" onClick={() => open(row)} aria-label="Open record"><Eye size={14} /></button>
          <button className="btn-danger" onClick={() => remove(row)} aria-label="Delete record"><Trash2 size={13} /></button>
        </div>
      ),
    },
  ]

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Persistence"
        title="Calculation History"
        description="Every estimation and comparison is stored in SQLite. Open a record to inspect the full calculation payload."
        badge={<span className="chip">{history.data?.length ?? 0} records</span>}
      />

      <Card>
        <CardHeader title="Saved records" subtitle="Newest first" icon={HistoryIcon} accent="blue" />
        <div className="mb-4 grid gap-3 sm:grid-cols-3">
          <select className="input-field" value={kind} onChange={(event) => setKind(event.target.value)}>
            <option value="all">All record types</option>
            <option value="calculation">Calculations</option>
            <option value="comparison">Comparisons</option>
          </select>
          <input className="input-field sm:col-span-2" placeholder="Search dataset or method…" value={query} onChange={(event) => setQuery(event.target.value)} />
        </div>
        {history.loading ? (
          <LoadingState />
        ) : history.error ? (
          <ErrorState error={history.error} onRetry={history.reload} />
        ) : (
          <DataTable columns={columns} rows={rows} rowKey={(row) => `${row.kind}-${row.id}`} emptyTitle="No history records" emptyDescription="Run an estimation or comparison to create saved records." />
        )}
      </Card>

      <Modal
        open={Boolean(detail || detailLoading)}
        onClose={() => setDetail(null)}
        title={detail ? `${detail.item.kind === 'comparison' ? 'Comparison' : 'Calculation'} #${detail.item.id}` : 'Loading record'}
        subtitle={detail ? `${detail.item.dataset_name} · ${formatDateTime(detail.item.created_at)}` : undefined}
        width="max-w-3xl"
      >
        {detailLoading ? (
          <LoadingState />
        ) : detail && (
          <div className="space-y-5">
            {detail.item.kind === 'calculation' ? (
              <>
                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
                    <p className="section-label">Method</p><p className="mt-1 text-sm text-slate-100">{detail.item.method}</p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
                    <p className="section-label">Point</p><p className="mt-1 font-mono text-sm text-sky-200">{formatNumber(detail.data.input.x)}</p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
                    <p className="section-label">Estimate</p><p className="mt-1 font-mono text-sm text-cyan-200">{formatNumber(detail.data.result.estimate, 6)} m</p>
                  </div>
                </div>
                <div>
                  <p className="section-label mb-2">Equation</p>
                  <div className="formula-box">{detail.data.equation}</div>
                </div>
                <div>
                  <p className="section-label mb-2">Calculation terms</p>
                  <div className="max-h-64 overflow-auto rounded-xl border border-white/10">
                    <table className="data-table">
                      <thead><tr><th>Term</th><th>Coefficient</th><th>Contribution</th><th>Running total</th></tr></thead>
                      <tbody>
                        {(detail.data.result.steps ?? []).map((step, index) => (
                          <tr key={index}>
                            <td>{index + 1}</td>
                            <td className="font-mono">{formatNumber(step.coefficient ?? step.yi, 6)}</td>
                            <td className="font-mono">{formatNumber(step.contribution, 6)}</td>
                            <td className="font-mono">{formatNumber(step.cumulative, 6)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            ) : (
              <>
                <div className="grid gap-3 sm:grid-cols-3">
                  {['mae', 'mse', 'rmse'].map((metric) => (
                    <div key={metric} className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
                      <p className="section-label uppercase">{metric}</p>
                      <p className="mt-1 text-xs text-sky-300">Newton {formatNumber(detail.data.metrics.newton[metric], 6)}</p>
                      <p className="text-xs text-orange-300">Lagrange {formatNumber(detail.data.metrics.lagrange[metric], 6)}</p>
                    </div>
                  ))}
                </div>
                <p className="rounded-xl border border-ember-400/25 bg-ember-500/10 px-3 py-2 text-sm text-orange-200">
                  Winner: {detail.data.winner === 'tie' ? 'Effectively equal' : detail.data.winner}
                </p>
                <div className="max-h-72 overflow-auto rounded-xl border border-white/10">
                  <table className="data-table">
                    <thead><tr><th>Day</th><th>Actual</th><th>Newton</th><th>Lagrange</th></tr></thead>
                    <tbody>
                      {(detail.data.predictions ?? []).map((row) => (
                        <tr key={row.x}>
                          <td>{formatNumber(row.x)}</td>
                          <td>{formatNumber(row.actual)}</td>
                          <td className="text-sky-200">{formatNumber(row.newton_predicted)}</td>
                          <td className="text-orange-200">{formatNumber(row.lagrange_predicted)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
