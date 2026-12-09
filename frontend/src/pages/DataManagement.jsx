import { useMemo, useState } from 'react'
import {
  Database,
  Download,
  FileSpreadsheet,
  FileUp,
  Pencil,
  Plus,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react'
import { Card, CardHeader } from '../components/Card'
import { DataTable } from '../components/DataTable'
import { EmptyState, ErrorState, LoadingState } from '../components/Feedback'
import { Modal } from '../components/Modal'
import { PageHeader } from '../components/PageHeader'
import { DatasetSelector } from '../components/DatasetSelector'
import { useToast } from '../context/ToastContext'
import { useWorkspace } from '../context/WorkspaceContext'
import { useApiResource, useDebounce } from '../hooks/useApiResource'
import { datasetsApi } from '../services/datasets'
import { getErrorMessage } from '../services/api'
import { formatNumber } from '../utils/format'

function Field({ label, children, hint }) {
  return (
    <label className="block">
      <span className="section-label mb-1.5 block">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-[11px] text-slate-500">{hint}</span>}
    </label>
  )
}

function DatasetForm({ onSubmit, onCancel }) {
  const [form, setForm] = useState({ name: '', unit: 'metres', location: '', description: '', lines: '' })
  const [error, setError] = useState('')
  const update = (key) => (event) => setForm((previous) => ({ ...previous, [key]: event.target.value }))

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (!form.name.trim()) return setError('Dataset name is required.')
    try {
      const measurements = form.lines
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)
        .map((line, index) => {
          const parts = line.split(/[,\t;]/).map((part) => part.trim())
          const timePosition = Number(parts[0])
          const level = Number(parts[1])
          if (parts.length < 2 || !Number.isFinite(timePosition) || !Number.isFinite(level)) {
            throw new Error(`Line ${index + 1} must be "day,level" with numeric values.`)
          }
          return {
            time_position: timePosition,
            level,
            date_time: parts[2] || `Day ${parts[0]}`,
            unit: form.unit || 'metres',
            location: form.location || null,
          }
        })
      await onSubmit({
        name: form.name.trim(),
        unit: form.unit.trim() || 'metres',
        location: form.location.trim() || null,
        description: form.description.trim() || null,
        measurements,
      })
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Dataset name *">
          <input className="input-field" value={form.name} onChange={update('name')} placeholder="e.g. Observation Well 04" />
        </Field>
        <Field label="Measurement unit">
          <input className="input-field" value={form.unit} onChange={update('unit')} placeholder="metres" />
        </Field>
      </div>
      <Field label="Location / well">
        <input className="input-field" value={form.location} onChange={update('location')} placeholder="Optional site name" />
      </Field>
      <Field label="Description">
        <textarea className="input-field min-h-[70px]" value={form.description} onChange={update('description')} placeholder="Optional context" />
      </Field>
      <Field label="Initial measurements (optional)" hint="One per line: day,level,optional-date. Unequal intervals are supported.">
        <textarea
          className="input-field min-h-[110px] font-mono text-xs"
          value={form.lines}
          onChange={update('lines')}
          placeholder={'0,10,Day 0\n15,12,Day 15\n35,15,Day 35'}
        />
      </Field>
      {error && <p className="rounded-lg border border-rose-400/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">{error}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" className="btn-secondary" onClick={onCancel}>Cancel</button>
        <button type="submit" className="btn-primary"><Plus size={15} /> Create dataset</button>
      </div>
    </form>
  )
}

function MeasurementForm({ measurement, defaultUnit, onSubmit, onCancel }) {
  const [form, setForm] = useState({
    time_position: measurement?.time_position ?? '',
    date_time: measurement?.date_time ?? '',
    level: measurement?.level ?? '',
    unit: measurement?.unit ?? defaultUnit ?? 'metres',
    location: measurement?.location ?? '',
  })
  const [error, setError] = useState('')
  const update = (key) => (event) => setForm((previous) => ({ ...previous, [key]: event.target.value }))

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    const timePosition = Number(form.time_position)
    const level = Number(form.level)
    if (!Number.isFinite(timePosition) || !Number.isFinite(level)) {
      return setError('Time position and groundwater level must be valid numbers.')
    }
    try {
      await onSubmit({
        time_position: timePosition,
        level,
        date_time: form.date_time.trim() || null,
        unit: form.unit.trim() || defaultUnit || 'metres',
        location: form.location.trim() || null,
      })
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Time position (days) *">
          <input type="number" step="any" className="input-field" value={form.time_position} onChange={update('time_position')} required />
        </Field>
        <Field label="Groundwater level *">
          <input type="number" step="any" className="input-field" value={form.level} onChange={update('level')} required />
        </Field>
        <Field label="Date / label">
          <input className="input-field" value={form.date_time} onChange={update('date_time')} placeholder="e.g. 2026-01-15 or Day 15" />
        </Field>
        <Field label="Unit">
          <input className="input-field" value={form.unit} onChange={update('unit')} />
        </Field>
      </div>
      <Field label="Location / well">
        <input className="input-field" value={form.location} onChange={update('location')} placeholder="Optional" />
      </Field>
      {error && <p className="rounded-lg border border-rose-400/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">{error}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" className="btn-secondary" onClick={onCancel}>Cancel</button>
        <button type="submit" className="btn-primary">{measurement ? 'Save changes' : 'Add measurement'}</button>
      </div>
    </form>
  )
}

function UploadForm({ kind, onSubmit, onCancel }) {
  const [file, setFile] = useState(null)
  const [name, setName] = useState('')
  const [unit, setUnit] = useState('metres')
  const [error, setError] = useState('')

  const submit = async (event) => {
    event.preventDefault()
    if (!file) return setError('Choose a file to upload.')
    const formData = new FormData()
    formData.append('file', file)
    formData.append('name', name.trim() || file.name.replace(/\.[^.]+$/, ''))
    formData.append('unit', unit.trim() || 'metres')
    try {
      await onSubmit(formData)
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="rounded-xl border border-dashed border-electric-400/30 bg-electric-500/[0.06] p-5 text-center">
        <UploadCloud size={26} className="mx-auto text-electric-400" />
        <p className="mt-2 text-sm text-slate-200">{kind === 'csv' ? 'CSV' : 'Excel'} dataset import</p>
        <p className="mt-1 text-xs text-slate-500">Columns: time_position (or day), level, date_time, unit, location</p>
        <input
          type="file"
          accept={kind === 'csv' ? '.csv,text/csv' : '.xlsx,.xls'}
          className="mt-3 block w-full text-xs text-slate-300 file:mr-3 file:rounded-lg file:border-0 file:bg-electric-600 file:px-3 file:py-2 file:text-white"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Dataset name">
          <input className="input-field" value={name} onChange={(event) => setName(event.target.value)} placeholder="Defaults to file name" />
        </Field>
        <Field label="Unit">
          <input className="input-field" value={unit} onChange={(event) => setUnit(event.target.value)} />
        </Field>
      </div>
      {error && <p className="rounded-lg border border-rose-400/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">{error}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" className="btn-secondary" onClick={onCancel}>Cancel</button>
        <button type="submit" className="btn-primary"><FileUp size={15} /> Import dataset</button>
      </div>
    </form>
  )
}

export function DataManagement() {
  const { notify } = useToast()
  const { datasets, selectedDatasetId, setSelectedDatasetId, refreshDatasets } = useWorkspace()
  const [query, setQuery] = useState('')
  const [unitFilter, setUnitFilter] = useState('')
  const [minLevel, setMinLevel] = useState('')
  const [maxLevel, setMaxLevel] = useState('')
  const [modal, setModal] = useState(null)
  const [editing, setEditing] = useState(null)
  const [busy, setBusy] = useState(false)
  const debouncedQuery = useDebounce(query)

  const detail = useApiResource(
    () => (selectedDatasetId ? datasetsApi.get(selectedDatasetId) : Promise.resolve(null)),
    [selectedDatasetId],
  )

  const measurements = detail.data?.measurements ?? []
  const units = useMemo(() => [...new Set(measurements.map((item) => item.unit))].filter(Boolean), [measurements])

  const filtered = measurements.filter((item) => {
    const text = `${item.date_time || ''} ${item.location || ''} ${item.unit || ''}`.toLowerCase()
    if (debouncedQuery && !text.includes(debouncedQuery.toLowerCase())) return false
    if (unitFilter && item.unit !== unitFilter) return false
    if (minLevel !== '' && item.level < Number(minLevel)) return false
    if (maxLevel !== '' && item.level > Number(maxLevel)) return false
    return true
  })

  const run = async (task, successMessage) => {
    setBusy(true)
    try {
      const result = await task()
      if (successMessage) notify(successMessage, 'success')
      return result
    } catch (error) {
      notify(getErrorMessage(error), 'error')
      return null
    } finally {
      setBusy(false)
    }
  }

  const handleCreateDataset = async (payload) => {
    const created = await run(() => datasetsApi.create(payload), 'Dataset created.')
    if (!created) return
    await refreshDatasets()
    setSelectedDatasetId(created.id)
    setModal(null)
  }

  const handleMeasurementSubmit = async (payload) => {
    const result = editing
      ? await run(() => datasetsApi.updateMeasurement(editing.id, payload), 'Measurement updated.')
      : await run(() => datasetsApi.addMeasurement(selectedDatasetId, payload), 'Measurement added.')
    if (!result) return
    detail.reload()
    refreshDatasets()
    setModal(null)
    setEditing(null)
  }

  const handleDeleteMeasurement = async (measurement) => {
    if (!window.confirm(`Delete measurement at day ${formatNumber(measurement.time_position)}?`)) return
    const result = await run(() => datasetsApi.removeMeasurement(measurement.id), 'Measurement deleted.')
    if (!result) return
    detail.reload()
    refreshDatasets()
  }

  const handleUpload = async (formData) => {
    const kind = modal.kind
    const result = await run(
      () => (kind === 'csv' ? datasetsApi.uploadCsv(formData) : datasetsApi.uploadExcel(formData)),
      'Dataset imported.',
    )
    if (!result) return
    await refreshDatasets()
    setSelectedDatasetId(result.dataset.id)
    if (result.warnings?.length) notify(result.warnings.join(' '), 'info')
    setModal(null)
  }

  const handleSample = async () => {
    const created = await run(() => datasetsApi.createSample(), 'Illustrative sample dataset loaded.')
    if (!created) return
    await refreshDatasets()
    setSelectedDatasetId(created.id)
  }

  const handleDownload = async () => {
    if (!selectedDatasetId) return
    const blob = await run(() => datasetsApi.downloadCsv(selectedDatasetId))
    if (!blob) return
    const url = window.URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'groundwater_dataset.csv'
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    window.setTimeout(() => window.URL.revokeObjectURL(url), 1000)
  }

  const handleDeleteDataset = async () => {
    if (!window.confirm('Delete this dataset and all of its measurements, calculations, and comparisons?')) return
    setBusy(true)
    try {
      await datasetsApi.remove(selectedDatasetId)
      notify('Dataset deleted.', 'success')
      await refreshDatasets()
      setSelectedDatasetId('')
    } catch (error) {
      notify(getErrorMessage(error), 'error')
    } finally {
      setBusy(false)
    }
  }

  const columns = [
    { key: 'date_time', label: 'Date / label', render: (row) => row.date_time || '—' },
    { key: 'time_position', label: 'Day', render: (row) => <span className="font-mono text-sky-200">{formatNumber(row.time_position)}</span> },
    { key: 'level', label: 'Level', render: (row) => <span className="font-mono font-semibold text-cyan-200">{formatNumber(row.level)}</span> },
    { key: 'unit', label: 'Unit' },
    { key: 'location', label: 'Location', render: (row) => row.location || '—' },
    {
      key: 'actions',
      label: 'Actions',
      align: 'right',
      render: (row) => (
        <div className="flex justify-end gap-1.5">
          <button type="button" className="rounded-lg border border-white/10 p-1.5 text-slate-300 hover:border-cyan-400/40 hover:text-cyan-300" onClick={() => { setEditing(row); setModal({ type: 'measurement' }) }} aria-label="Edit measurement">
            <Pencil size={14} />
          </button>
          <button type="button" className="btn-danger" onClick={() => handleDeleteMeasurement(row)} aria-label="Delete measurement">
            <Trash2 size={13} />
          </button>
        </div>
      ),
    },
  ]

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Data layer"
        title="Data Management"
        description="Create datasets, capture unequal-interval measurements, import files, and export clean CSV data."
        badge={<span className="chip">{datasets.length} datasets</span>}
        actions={
          <>
            <button className="btn-secondary" onClick={() => setModal({ type: 'dataset' })}><Database size={15} /> New dataset</button>
            <button className="btn-secondary" onClick={handleSample}><Sparkles size={15} /> Load sample</button>
          </>
        }
      />

      <Card>
        <div className="grid gap-4 lg:grid-cols-4">
          <DatasetSelector className="lg:col-span-2" />
          <div className="flex items-end gap-2 lg:col-span-2">
            <button className="btn-secondary flex-1" onClick={() => setModal({ type: 'upload', kind: 'csv' })}><FileUp size={15} /> CSV</button>
            <button className="btn-secondary flex-1" onClick={() => setModal({ type: 'upload', kind: 'excel' })}><FileSpreadsheet size={15} /> Excel</button>
            <button className="btn-secondary" onClick={handleDownload} disabled={!selectedDatasetId} aria-label="Download CSV"><Download size={15} /></button>
            <button className="btn-danger" onClick={handleDeleteDataset} disabled={!selectedDatasetId} aria-label="Delete dataset"><Trash2 size={15} /></button>
          </div>
        </div>
      </Card>

      {detail.data?.is_sample && (
        <div className="rounded-xl border border-ember-400/30 bg-ember-500/10 px-4 py-3 text-xs text-orange-200">
          <strong>Illustrative sample data:</strong> day 0 = 10 m, day 15 = 12 m, day 35 = 15 m, day 60 = 19 m, day 90 = 24 m. This dataset is for demonstration only.
        </div>
      )}

      <Card>
        <CardHeader
          title="Measurements"
          subtitle={detail.data ? `${detail.data.name} · ${measurements.length} records` : 'Select a dataset to view records'}
          icon={Database}
          accent="cyan"
          action={
            <button className="btn-primary" onClick={() => { setEditing(null); setModal({ type: 'measurement' }) }} disabled={!selectedDatasetId}>
              <Plus size={15} /> Add measurement
            </button>
          }
        />
        {!selectedDatasetId ? (
          <EmptyState title="No dataset selected" description="Create a dataset or load the illustrative sample dataset to begin." />
        ) : detail.loading ? (
          <LoadingState />
        ) : detail.error ? (
          <ErrorState error={detail.error} onRetry={detail.reload} />
        ) : (
          <>
            <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <input className="input-field" placeholder="Search label, location, unit…" value={query} onChange={(event) => setQuery(event.target.value)} />
              <select className="input-field" value={unitFilter} onChange={(event) => setUnitFilter(event.target.value)}>
                <option value="">All units</option>
                {units.map((unit) => <option key={unit} value={unit}>{unit}</option>)}
              </select>
              <input type="number" step="any" className="input-field" placeholder="Min level" value={minLevel} onChange={(event) => setMinLevel(event.target.value)} />
              <input type="number" step="any" className="input-field" placeholder="Max level" value={maxLevel} onChange={(event) => setMaxLevel(event.target.value)} />
            </div>
            <DataTable columns={columns} rows={filtered} rowKey={(row) => row.id} emptyTitle="No matching measurements" emptyDescription="Adjust filters or add a new measurement." />
            {filtered.length > 0 && <p className="mt-3 text-right text-xs text-slate-500">Showing {filtered.length} of {measurements.length} records</p>}
          </>
        )}
      </Card>

      <Modal open={modal?.type === 'dataset'} onClose={() => setModal(null)} title="Create dataset" subtitle="Add metadata and optional initial measurements" width="max-w-2xl">
        <DatasetForm onSubmit={handleCreateDataset} onCancel={() => setModal(null)} />
      </Modal>
      <Modal open={modal?.type === 'measurement'} onClose={() => setModal(null)} title={editing ? 'Edit measurement' : 'Add measurement'} subtitle="Each time position must be unique within a dataset">
        <MeasurementForm measurement={editing} defaultUnit={detail.data?.unit} onSubmit={handleMeasurementSubmit} onCancel={() => setModal(null)} />
      </Modal>
      <Modal open={modal?.type === 'upload'} onClose={() => setModal(null)} title={`Import ${modal?.kind === 'csv' ? 'CSV' : 'Excel'} dataset`} subtitle="Rows are validated before storage">
        <UploadForm kind={modal?.kind} onSubmit={handleUpload} onCancel={() => setModal(null)} />
      </Modal>
    </div>
  )
}
