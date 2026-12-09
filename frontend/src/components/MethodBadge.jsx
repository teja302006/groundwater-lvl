import { cx } from '../utils/format'

export function ClassificationBadge({ value }) {
  const extrapolation = value === 'extrapolation'
  return (
    <span className={cx('chip', extrapolation ? 'chip-orange' : 'chip-green')}>
      {extrapolation ? 'Extrapolation' : 'Interpolation'}
    </span>
  )
}

