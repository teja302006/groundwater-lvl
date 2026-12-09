import { cx } from '../utils/format'
import { EmptyState } from './Feedback'

export function DataTable({ columns, rows, emptyTitle = 'No records to display', emptyDescription, rowKey, className = '' }) {
  if (!rows?.length) return <EmptyState title={emptyTitle} description={emptyDescription} />
  return (
    <div className={cx('max-h-[560px] overflow-auto rounded-xl border border-white/10', className)}>
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key} className={cx(column.align === 'right' && 'text-right')}>
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={rowKey ? rowKey(row) : row.id ?? index}>
              {columns.map((column) => (
                <td key={column.key} className={cx(column.align === 'right' && 'text-right')}>
                  {column.render ? column.render(row) : row[column.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
