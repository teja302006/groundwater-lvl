import { Crosshair, ShieldAlert } from 'lucide-react'
import { DatasetSelector } from './DatasetSelector'
import { useApiResource } from '../hooks/useApiResource'
import { datasetsApi } from '../services/datasets'
import { formatNumber } from '../utils/format'

export function EstimationPointInput({
  value,
  onChange,
  datasetId,
  showDatasetSelector = true,
  showToggle = true,
  allowExtrapolation,
  onToggleExtrapolation,
  label = 'Estimation point',
}) {
  const { data: dataset } = useApiResource(
    () => (datasetId ? datasetsApi.get(datasetId) : Promise.resolve(null)),
    [datasetId],
  )

  return (
    <div className="space-y-4">
      {showDatasetSelector && <DatasetSelector />}
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className="section-label mb-2 flex items-center gap-1.5" htmlFor="estimation-x">
            <Crosshair size={13} className="text-cyan-400" /> {label} (days)
          </label>
          <input
            id="estimation-x"
            type="number"
            step="any"
            className="input-field font-mono"
            placeholder="e.g. 27.5"
            value={value}
            onChange={(event) => onChange(event.target.value)}
          />
        </div>
        <div>
          <label className="section-label mb-2 block" htmlFor="quick-point">
            Quick pick from measurements
          </label>
          <select
            id="quick-point"
            className="input-field"
            value=""
            onChange={(event) => event.target.value && onChange(event.target.value)}
            disabled={!dataset?.measurements?.length}
          >
            <option value="">Choose a known day…</option>
            {dataset?.measurements?.map((measurement) => (
              <option key={measurement.id} value={measurement.time_position}>
                Day {formatNumber(measurement.time_position)} · level {formatNumber(measurement.level)} m
              </option>
            ))}
          </select>
        </div>
      </div>
      {showToggle && (
        <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-white/10 bg-white/[0.03] px-3.5 py-3">
          <input
            type="checkbox"
            className="mt-0.5 h-4 w-4 accent-orange-500"
            checked={Boolean(allowExtrapolation)}
            onChange={(event) => onToggleExtrapolation?.(event.target.checked)}
          />
          <span>
            <span className="flex items-center gap-1.5 text-sm font-medium text-slate-200">
              <ShieldAlert size={14} className="text-ember-400" /> Allow extrapolation
            </span>
            <span className="mt-0.5 block text-xs text-slate-500">
              Estimates outside the measured range are blocked unless this is enabled, and are always labelled as extrapolation.
            </span>
          </span>
        </label>
      )}
    </div>
  )
}
