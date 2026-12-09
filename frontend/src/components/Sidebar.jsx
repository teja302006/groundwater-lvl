import { NavLink } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  Database,
  FileBarChart2,
  FunctionSquare,
  History,
  GitCompareArrows,
  Sigma,
  Waves,
  X,
} from 'lucide-react'
import { useApiResource } from '../hooks/useApiResource'
import { healthApi } from '../services/dashboard'
import { cx } from '../utils/format'

const NAVIGATION = [
  { to: '/', label: 'Dashboard', icon: Activity, description: 'Overview' },
  { to: '/data', label: 'Data Management', icon: Database, description: 'Measurements & uploads' },
  { to: '/newton', label: 'Newton Interpolation', icon: Sigma, description: 'Divided differences' },
  { to: '/lagrange', label: 'Lagrange Interpolation', icon: FunctionSquare, description: 'Basis polynomials' },
  { to: '/estimation', label: 'Groundwater Estimation', icon: Waves, description: 'Estimate levels' },
  { to: '/comparison', label: 'Method Comparison', icon: GitCompareArrows, description: 'Holdout validation' },
  { to: '/visualization', label: 'Visualization', icon: BarChart3, description: 'Interactive charts' },
  { to: '/reports', label: 'Report Generation', icon: FileBarChart2, description: 'PDF & CSV' },
  { to: '/history', label: 'Calculation History', icon: History, description: 'Saved records' },
]

export function Sidebar({ open, onClose }) {
  const { data: health } = useApiResource(() => healthApi.check(), [])

  return (
    <>
      {open && (
        <button
          type="button"
          aria-label="Close navigation"
          className="fixed inset-0 z-30 bg-navy-950/80 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={cx(
          'fixed inset-y-0 left-0 z-40 flex w-[264px] flex-col border-r border-white/10 bg-navy-950/90 backdrop-blur-2xl transition-transform duration-300 lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-5">
          <div className="flex items-center gap-3">
            <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-electric-500 to-cyan-400 shadow-glow">
              <Waves size={21} className="text-navy-950" />
            </div>
            <div>
              <p className="text-sm font-bold tracking-wide text-white">AQUIFER LAB</p>
              <p className="text-[10px] uppercase tracking-[0.16em] text-slate-500">Numerical hydrogeology</p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="text-slate-400 lg:hidden" aria-label="Close sidebar">
            <X size={18} />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAVIGATION.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                cx(
                  'group flex items-center gap-3 rounded-xl px-3 py-2.5 transition-all duration-200',
                  isActive
                    ? 'bg-gradient-to-r from-electric-600/25 to-cyan-500/10 text-white ring-1 ring-electric-400/30 shadow-glow'
                    : 'text-slate-400 hover:bg-white/[0.05] hover:text-slate-100',
                )
              }
            >
              {({ isActive }) => (
                <>
                  <item.icon size={18} className={isActive ? 'text-cyan-300' : 'text-slate-500 group-hover:text-electric-400'} />
                  <span className="min-w-0">
                    <span className="block truncate text-[13px] font-medium">{item.label}</span>
                    <span className="block truncate text-[10px] text-slate-500">{item.description}</span>
                  </span>
                </>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-white/10 px-5 py-4">
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-500">Backend API</span>
            <span className="flex items-center gap-1.5">
              <span
                className={cx(
                  'h-2 w-2 rounded-full',
                  health?.status === 'ok' ? 'animate-pulse-soft bg-emerald-400' : 'bg-rose-400',
                )}
              />
              <span className={health?.status === 'ok' ? 'text-emerald-300' : 'text-rose-300'}>
                {health?.status === 'ok' ? 'Online' : 'Offline'}
              </span>
            </span>
          </div>
          <p className="mt-2 text-[10px] text-slate-600">v1.0.0 · Newton / Lagrange engine</p>
        </div>
      </aside>
    </>
  )
}
