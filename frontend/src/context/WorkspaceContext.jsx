import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { datasetsApi } from '../services/datasets'

const WorkspaceContext = createContext(null)

export function WorkspaceProvider({ children }) {
  const [datasets, setDatasets] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedDatasetId, setSelectedDatasetIdState] = useState(() => {
    const stored = window.localStorage.getItem('gw_selected_dataset')
    return stored ? Number(stored) : ''
  })
  const [estimationX, setEstimationX] = useState(() => {
    const stored = window.localStorage.getItem('gw_estimation_x')
    return stored ?? ''
  })
  const [allowExtrapolation, setAllowExtrapolation] = useState(false)

  const refreshDatasets = useCallback(async () => {
    setLoading(true)
    try {
      const list = await datasetsApi.list()
      setDatasets(list)
      setSelectedDatasetIdState((previous) => {
        const exists = list.some((dataset) => dataset.id === Number(previous))
        const next = exists ? Number(previous) : (list[0]?.id ?? '')
        if (next) window.localStorage.setItem('gw_selected_dataset', String(next))
        else window.localStorage.removeItem('gw_selected_dataset')
        return next
      })
      return list
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshDatasets().catch(() => setLoading(false))
  }, [refreshDatasets])

  const setSelectedDatasetId = useCallback((id) => {
    const next = id === '' || id === null || id === undefined ? '' : Number(id)
    setSelectedDatasetIdState(next)
    if (next) window.localStorage.setItem('gw_selected_dataset', String(next))
    else window.localStorage.removeItem('gw_selected_dataset')
  }, [])

  const updateEstimationX = useCallback((value) => {
    setEstimationX(value)
    if (value === '' || value === null || value === undefined) window.localStorage.removeItem('gw_estimation_x')
    else window.localStorage.setItem('gw_estimation_x', String(value))
  }, [])

  const selectedDataset = useMemo(
    () => datasets.find((dataset) => dataset.id === Number(selectedDatasetId)) ?? null,
    [datasets, selectedDatasetId],
  )

  const value = useMemo(
    () => ({
      datasets,
      loading,
      refreshDatasets,
      selectedDatasetId,
      selectedDataset,
      setSelectedDatasetId,
      estimationX,
      setEstimationX: updateEstimationX,
      allowExtrapolation,
      setAllowExtrapolation,
    }),
    [
      datasets,
      loading,
      refreshDatasets,
      selectedDatasetId,
      selectedDataset,
      setSelectedDatasetId,
      estimationX,
      updateEstimationX,
      allowExtrapolation,
    ],
  )

  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>
}

export function useWorkspace() {
  const context = useContext(WorkspaceContext)
  if (!context) throw new Error('useWorkspace must be used inside WorkspaceProvider')
  return context
}
