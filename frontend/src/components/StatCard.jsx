import { cx } from '../utils/format'

const ACCENTS = {
  blue: { text: 'text-sky-300', bg: 'bg-electric-500/15', ring: 'ring-electric-400/25' },
  cyan: { text: 'text-cyan-300', bg: 'bg-cyan-500/15', ring: 'ring-cyan-400/25' },
  orange: { text: 'text-orange-300', bg: 'bg-ember-500/15', ring: 'ring-ember-400/25' },
  green: { text: 'text-emerald-300', bg: 'bg-emerald-500/15', ring: 'ring-emerald-400/25' },
  violet: { text: 'text-violet-300', bg: 'bg-violet-500/15', ring: 'ring-violet-400/25' },
}

export function StatCard({ label, value, hint, icon: Icon, accent = 'blue', trend }) {
  const style = ACCENTS[accent] || ACCENTS.blue
  return (
    <div className="glass-card glass-card-hover animate-fade-up p-4">
      <div className="flex items-start justify-between gap-3">
        <div className={cx('rounded-xl p-2.5 ring-1', style.bg, style.ring)}>
          {Icon && <Icon size={18} className={style.text} />}
        </div>
        {trend && <span className={cx('chip', style.ring)}>{trend}</span>}
      </div>
      <p className="mt-4 text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-400">{label}</p>
      <p className="mt-1 truncate text-2xl font-semibold text-white">{value}</p>
      {hint && <p className="mt-1 truncate text-xs text-slate-500">{hint}</p>}
    </div>
  )
}
