import { cx } from '../utils/format'

export function Card({ children, className = '', ...props }) {
  return (
    <section className={cx('glass-card p-5', className)} {...props}>
      {children}
    </section>
  )
}

const ACCENTS = {
  blue: 'from-electric-500/25 to-transparent text-sky-300',
  cyan: 'from-cyan-400/25 to-transparent text-cyan-300',
  orange: 'from-ember-500/25 to-transparent text-orange-300',
  green: 'from-emerald-400/25 to-transparent text-emerald-300',
}

export function CardHeader({ title, subtitle, action, icon: Icon, accent = 'blue', className = '' }) {
  return (
    <div className={cx('mb-5 flex flex-wrap items-start justify-between gap-3', className)}>
      <div className="flex items-start gap-3">
        {Icon && (
          <div className={cx('rounded-xl bg-gradient-to-br p-2.5 ring-1 ring-white/10', ACCENTS[accent] || ACCENTS.blue)}>
            <Icon size={18} />
          </div>
        )}
        <div>
          <h2 className="text-base font-semibold text-white">{title}</h2>
          {subtitle && <p className="mt-1 text-xs text-slate-400">{subtitle}</p>}
        </div>
      </div>
      {action}
    </div>
  )
}
