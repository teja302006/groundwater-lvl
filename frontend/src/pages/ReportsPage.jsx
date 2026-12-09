import { useEffect, useState } from 'react'
import { FileBarChart2, FileSpreadsheet, FileText, Info, ShieldCheck } from 'lucide-react'
import { Card, CardHeader } from '../components/Card'
import { DatasetSelector } from '../components/DatasetSelector'
import { EmptyState, ErrorState, LoadingState } from '../components/Feedback'
import { PageHeader } from '../components/PageHeader'
import { useToast } from '../context/ToastContext'
import { useWorkspace } from '../context/WorkspaceContext'
import { useApiResource } from '../hooks/useApiResource'
import { datasetsApi } from '../services/datasets'
import { historyApi } from '../services/history'
import { reportsApi } from '../services/reports'
import { getErrorMessage } from '../services/api'
import { formatNumber } from '../utils/format'

export function ReportsPage() {
  const { notify } = useToast()
  const { selectedDatasetId, selectedDataset } = useWorkspace()
  const [estimationId, setEstimationId] = useState('')
  const [comparisonId, setComparisonId] = useState('')
  const [busy, setBusy] = useState(null)

  const history = useApiResource(() => historyApi.list(), [])
  const detail = useApiResource(
    () => (selectedDatasetId ? datasetsApi.get(selectedDatasetId) : Promise.resolve(null)),
    [selectedDatasetId],
  )

  const calculations = (history.data ?? []).filter(
    (item) => item.kind === 'calculation' && item.dataset_id === Number(selectedDatasetId),
  )
  const comparisons = (history.data ?? []).filter(
    (item) => item.kind === 'comparison' && item.dataset_id === Number(selectedDatasetId),
  )

  useEffect(() => {
    setEstimationId('')
    setComparisonId('')
  }, [selectedDatasetId])

  const download = async (kind) => {
    if (!selectedDatasetId) return notify('Select a dataset first.', 'error')
    setBusy(kind)
    try {
      const params = {
        dataset_id: Number(selectedDatasetId),
        estimation_id: estimationId ? Number(estimationId) : undefined,
        comparison_id: comparisonId ? Number(comparisonId) : undefined,
      }
      if (kind === 'pdf') await reportsApi.pdf(params)
      else await reportsApi.csv(params)
      notify(`${kind.toUpperCase()} report downloaded.`, 'success')
    } catch (error) {
      notify(getErrorMessage(error), 'error')
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Reporting"
        title="Report Generation"
        description="Generate PDF and CSV reports containing real measurements, equations, estimates, validation metrics, and graphs."
        badge={<span className="chip chip-green"><ShieldCheck size={13} /> Database-backed</span>}
      />

      <Card>
        <DatasetSelector />
        <div className="mt-5 grid gap-4 lg:grid-cols-2">
          <label className="block">
            <span className="section-label mb-2 block">Calculation to include (optional)</span>
            <select className="input-field" value={estimationId} onChange={(event) => setEstimationId(event.target.value)}>
              <option value="">Latest available calculation</option>
              {calculations.map((item) => (
                <option key={item.id} value={item.id}>
                  #{item.id} · {item.method} · day {formatNumber(item.estimation_point)} · {formatNumber(item.estimated_result)} m
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="section-label mb-2 block">Comparison to include (optional)</span>
            <select className="input-field" value={comparisonId} onChange={(event) => setComparisonId(event.target.value)}>
              <option value="">Latest available comparison</option>
              {comparisons.map((item) => (
                <option key={item.id} value={item.id}>
                  #{item.id} · {item.comparison_result} · {new Date(item.created_at).toLocaleDateString()}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="mt-5 flex flex-wrap gap-3">
          <button className="btn-primary" onClick={() => download('pdf')} disabled={!selectedDatasetId || Boolean(busy)}>
            <FileText size={15} /> {busy === 'pdf' ? 'Building PDF…' : 'Download PDF report'}
          </button>
          <button className="btn-secondary" onClick={() => download('csv')} disabled={!selectedDatasetId || Boolean(busy)}>
            <FileSpreadsheet size={15} /> {busy === 'csv' ? 'Building CSV…' : 'Download CSV report'}
          </button>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Report contents" subtitle="Every value is recomputed or read from the database" icon={FileBarChart2} accent="blue" />
          <ul className="space-y-2.5 text-sm text-slate-300">
            {[
              'Dataset details and measurement table',
              'Newton divided difference table and coefficients',
              'Lagrange basis functions and substitutions',
              'Estimated groundwater levels',
              'MAE, MSE, RMSE, execution time, winner, and explanation',
              'Interpolation and validation graphs',
              'Conclusion and data provenance note',
            ].map((item) => (
              <li key={item} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-cyan-400" /> {item}
              </li>
            ))}
          </ul>
        </Card>

        <Card>
          <CardHeader title="Selected inputs" subtitle="Preview before downloading" icon={Info} accent="cyan" />
          {!selectedDatasetId ? (
            <EmptyState title="No dataset selected" description="Choose a dataset above to preview report inputs." />
          ) : detail.loading ? (
            <LoadingState />
          ) : detail.error ? (
            <ErrorState error={detail.error} onRetry={detail.reload} />
          ) : (
            <div className="space-y-3 text-sm">
              <div className="flex justify-between border-b border-white/[0.07] pb-2">
                <span className="text-slate-500">Dataset</span>
                <span className="text-slate-200">{detail.data?.name}</span>
              </div>
              <div className="flex justify-between border-b border-white/[0.07] pb-2">
                <span className="text-slate-500">Measurements</span>
                <span className="text-slate-200">{detail.data?.measurements?.length ?? 0}</span>
              </div>
              <div className="flex justify-between border-b border-white/[0.07] pb-2">
                <span className="text-slate-500">Unit</span>
                <span className="text-slate-200">{detail.data?.unit}</span>
              </div>
              <div className="flex justify-between border-b border-white/[0.07] pb-2">
                <span className="text-slate-500">Calculation</span>
                <span className="text-slate-200">{estimationId ? `#${estimationId}` : 'Latest'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Comparison</span>
                <span className="text-slate-200">{comparisonId ? `#${comparisonId}` : 'Latest'}</span>
              </div>
              {selectedDataset?.is_sample && (
                <p className="rounded-lg border border-ember-400/25 bg-ember-500/10 px-3 py-2 text-xs text-orange-200">
                  Illustrative sample data will be marked as such in the PDF.
                </p>
              )}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
