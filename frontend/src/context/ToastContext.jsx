import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import { AlertTriangle, CheckCircle2, Info, X } from 'lucide-react'

const ToastContext = createContext(null)

const STYLES = {
  success: { icon: CheckCircle2, color: 'text-emerald-300', border: 'border-emerald-400/30' },
  error: { icon: AlertTriangle, color: 'text-rose-300', border: 'border-rose-400/30' },
  info: { icon: Info, color: 'text-sky-300', border: 'border-sky-400/30' },
}

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const dismiss = useCallback((id) => setToasts((list) => list.filter((toast) => toast.id !== id)), [])

  const notify = useCallback(
    (message, type = 'info') => {
      const id = `${Date.now()}-${Math.random().toString(16).slice(2)}`
      setToasts((list) => [...list, { id, message, type }])
      window.setTimeout(() => dismiss(id), 5000)
    },
    [dismiss],
  )

  const value = useMemo(() => ({ notify, dismiss }), [notify, dismiss])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed right-4 top-4 z-[100] flex w-[min(360px,calc(100vw-2rem))] flex-col gap-2">
        {toasts.map((toast) => {
          const style = STYLES[toast.type] || STYLES.info
          const Icon = style.icon
          return (
            <div
              key={toast.id}
              className={`pointer-events-auto flex animate-slide-in items-start gap-3 rounded-xl border ${style.border} bg-navy-900/95 px-4 py-3 shadow-glass backdrop-blur-xl`}
            >
              <Icon size={17} className={`mt-0.5 shrink-0 ${style.color}`} />
              <p className="flex-1 text-sm leading-snug text-slate-200">{toast.message}</p>
              <button
                type="button"
                onClick={() => dismiss(toast.id)}
                className="text-slate-500 transition hover:text-white"
                aria-label="Dismiss notification"
              >
                <X size={15} />
              </button>
            </div>
          )
        })}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const context = useContext(ToastContext)
  if (!context) throw new Error('useToast must be used inside ToastProvider')
  return context
}
