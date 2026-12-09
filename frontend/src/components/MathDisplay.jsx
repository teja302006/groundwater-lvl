import { useState } from 'react'
import { Check, ChevronDown, Copy, Sigma } from 'lucide-react'
import { formatNumber } from '../utils/format'
import { cx } from '../utils/format'
import { useToast } from '../context/ToastContext'

export function FormulaBlock({ label, value }) {
  const [copied, setCopied] = useState(false)
  const { notify } = useToast()

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
      notify('Equation copied to clipboard.', 'success')
    } catch {
      notify('Clipboard is unavailable in this browser.', 'error')
    }
  }

  return (
    <div>
      {label && <p className="section-label mb-2">{label}</p>}
      <div className="relative">
        <div className="formula-box pr-11">{value}</div>
        <button
          type="button"
          onClick={copy}
          className="absolute right-2 top-2 rounded-lg border border-white/10 bg-white/[0.06] p-1.5 text-slate-400 transition hover:text-white"
          aria-label="Copy equation"
        >
          {copied ? <Check size={14} className="text-emerald-300" /> : <Copy size={14} />}
        </button>
      </div>
    </div>
  )
}

function StepRows({ step }) {
  const rows = []
  if (step.order !== undefined) rows.push(['Order', `k = ${step.order}`])
  if (step.coefficient !== undefined) rows.push(['Coefficient', formatNumber(step.coefficient, 8)])
  if (step.factor) rows.push(['Factor', step.factor])
  if (step.factor_value !== undefined) rows.push(['Factor value', formatNumber(step.factor_value, 8)])
  if (step.substitution) rows.push(['Substitution', step.substitution])
  if (step.basis_value !== undefined && step.substitution === undefined) rows.push(['Basis value', formatNumber(step.basis_value, 8)])
  if (step.contribution !== undefined) rows.push(['Term contribution', formatNumber(step.contribution, 8)])
  if (step.cumulative !== undefined) rows.push(['Running total', formatNumber(step.cumulative, 8)])
  return (
    <div className="grid gap-1.5 sm:grid-cols-2">
      {rows.map(([key, value]) => (
        <div key={key} className="flex justify-between gap-3 rounded-lg bg-white/[0.03] px-2.5 py-1.5 text-xs">
          <span className="text-slate-500">{key}</span>
          <span className="text-right font-mono text-slate-200">{value}</span>
        </div>
      ))}
    </div>
  )
}

export function StepsList({ steps, title = 'Step-by-step calculation' }) {
  const [open, setOpen] = useState(false)
  if (!steps?.length) return null
  return (
    <div className="overflow-hidden rounded-xl border border-white/10 bg-navy-950/40">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        className="flex w-full items-center justify-between px-4 py-3 text-left transition hover:bg-white/[0.04]"
      >
        <span className="flex items-center gap-2 text-sm font-medium text-slate-200">
          <Sigma size={16} className="text-cyan-400" /> {title}
          <span className="chip">{steps.length} terms</span>
        </span>
        <ChevronDown size={16} className={cx('text-slate-400 transition-transform', open && 'rotate-180')} />
      </button>
      {open && (
        <div className="space-y-3 border-t border-white/10 p-4">
          {steps.map((step, index) => (
            <div key={index} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
              <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-electric-400">Term {index + 1}</p>
              <StepRows step={step} />
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
