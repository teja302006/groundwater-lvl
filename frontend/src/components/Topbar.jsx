import { Link, useLocation } from 'react-router-dom'
import { BookOpen, ChevronRight, Menu } from 'lucide-react'
import { useWorkspace } from '../context/WorkspaceContext'
import { API_BASE_URL } from '../services/api'

const TITLES = {
  '/': 'Overview',
  '/data': 'Data Management',
  '/newton': 'Newton Interpolation',
  '/lagrange': 'Lagrange Interpolation',
  '/estimation': 'Groundwater Estimation',
  '/comparison': 'Method Comparison',
  '/visualization': 'Visualization',
  '/reports': 'Report Generation',
  '/history': 'Calculation History',
}

export function Topbar({ onMenuClick }) {
  const location = useLocation()
  const { selectedDataset } = useWorkspace()
  const section = TITLES[location.pathname] || 'Workspace'

  return (
    <header className="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-white/[0.07] bg-navy-950/70 px-4 py-3.5 backdrop-blur-xl sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          className="rounded-lg border border-white/10 p-2 text-slate-300 transition hover:text-white lg:hidden"
          aria-label="Open navigation"
        >
          <Menu size={18} />
        </button>
        <div className="flex min-w-0 items-center gap-2 text-sm">
          <span className="hidden text-slate-500 sm:inline">Workspace</span>
          <ChevronRight size={14} className="hidden text-slate-600 sm:inline" />
          <span className="truncate font-medium text-slate-200">{section}</span>
        </div>
      </div>
      <div className="flex items-center gap-2">
        {selectedDataset && (
          <span className="hidden max-w-[220px] truncate rounded-full border border-electric-400/20 bg-electric-500/10 px-3 py-1.5 text-xs text-sky-200 md:inline">
            {selectedDataset.name}
          </span>
        )}
        <Link
          to="/comparison"
          className="hidden rounded-xl border border-ember-400/25 bg-ember-500/10 px-3 py-1.5 text-xs font-medium text-orange-200 transition hover:bg-ember-500/20 sm:inline-flex"
        >
          Compare methods
        </Link>
        <a
          href={`${API_BASE_URL}/docs`}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 px-3 py-1.5 text-xs text-slate-300 transition hover:text-white"
        >
          <BookOpen size={14} /> API
        </a>
      </div>
    </header>
  )
}
