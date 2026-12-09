import { Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './layouts/AppLayout'
import { Dashboard } from './pages/Dashboard'
import { DataManagement } from './pages/DataManagement'
import { NewtonPage } from './pages/NewtonPage'
import { LagrangePage } from './pages/LagrangePage'
import { EstimationPage } from './pages/EstimationPage'
import { ComparisonPage } from './pages/ComparisonPage'
import { VisualizationPage } from './pages/VisualizationPage'
import { ReportsPage } from './pages/ReportsPage'
import { HistoryPage } from './pages/HistoryPage'

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="data" element={<DataManagement />} />
        <Route path="newton" element={<NewtonPage />} />
        <Route path="lagrange" element={<LagrangePage />} />
        <Route path="estimation" element={<EstimationPage />} />
        <Route path="comparison" element={<ComparisonPage />} />
        <Route path="visualization" element={<VisualizationPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="history" element={<HistoryPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
