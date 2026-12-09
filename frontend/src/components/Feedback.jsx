import { AlertCircle, Inbox, LoaderCircle, RefreshCw } from 'lucide-react'
import { getErrorMessage } from '../services/api'

export function LoadingState({ label = 'Loading data…' }) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-center">
      <LoaderCircle size={26} className="animate-spin text-electric-400" />
      <p className="text-sm text-slate-400">{label}</p>
    </div>
  )
}

export function ErrorState({ error, onRetry }) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-center">
      <AlertCircle size={28} className="text-rose-400" />
      <p className="max-w-md text-sm text-rose-200">{getErrorMessage(error)}</p>
      {onRetry && (
        <button type="button" className="btn-secondary" onClick={onRetry}>
          <RefreshCw size={15} /> Retry
        </button>
      )}
    </div>
  )
}

export function EmptyState({ icon: Icon = Inbox, title, description, action }) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 px-4 text-center">
      <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
        <Icon size={26} className="text-slate-400" />
      </div>
      <div>
        <p className="text-sm font-medium text-slate-200">{title}</p>
        {description && <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-slate-500">{description}</p>}
      </div>
      {action}
    </div>
  )
}
