import { cx } from '../utils/format'

export function PageHeader({ eyebrow, title, description, actions, badge }) {
  return (
    <header className="mb-7 flex animate-fade-up flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
      <div className="max-w-3xl">
        {eyebrow && <p className="section-label mb-2 text-electric-400">{eyebrow}</p>}
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-semibold tracking-tight text-white sm:text-[28px]">{title}</h1>
          {badge}
        </div>
        {description && <p className="mt-2 text-sm leading-relaxed text-slate-400">{description}</p>}
      </div>
      {actions && <div className={cx('flex flex-wrap items-center gap-2')}>{actions}</div>}
    </header>
  )
}
