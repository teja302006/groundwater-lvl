import { Link } from 'react-router-dom'
import { DatabaseZap, Layers3 } from 'lucide-react'
import { useWorkspace } from '../context/WorkspaceContext'

export function DatasetSelector({ label = 'Dataset', onChange, className = '' }) {
  const { datasets, loading, selectedDatasetId, setSelectedDatasetId, selectedDataset } = useWorkspace()

  const handleChange = (event) => {
    const id = event.target.value
    setSelectedDatasetId(id)
    onChange?.(id)
  }

  return (
    <div className={className}>
      <label className="section-label mb-2 block" htmlFor="dataset-selector">
        {label}
      </label>
      <div className="relative">
        <Layers3 size={16} className="pointer-events-none absolute left-3 top-3 text-electric-400" />
        <select
          id="dataset-selector"
          className="input-field appearance-none pl-9"
          value={selectedDatasetId}
          onChange={handleChange}
          disabled={loading}
        >
          <option value="">{loading ? 'Loading datasets…' : 'Select a dataset'}</option>
          {datasets.map((dataset) => (
            <option key={dataset.id} value={dataset.id}>
              {dataset.name} · {dataset.measurement_count} readings
            </option>
          ))}
        </select>
      </div>
      {selectedDataset && (
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <span className="chip chip-blue">Unit: {selectedDataset.unit}</span>
          <span className="chip">Measurements: {selectedDataset.measurement_count}</span>
          {selectedDataset.is_sample && <span className="chip chip-orange">Illustrative sample data</span>}
        </div>
      )}
      {!loading && datasets.length === 0 && (
        <p className="mt-2 text-xs text-slate-400">
          No datasets yet.{' '}
          <Link to="/data" className="inline-flex items-center gap-1 text-sky-300 hover:text-sky-200">
            <DatabaseZap size={13} /> Add measurements or load the sample dataset
          </Link>
        </p>
      )}
    </div>
  )
}
