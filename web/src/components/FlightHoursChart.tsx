import type { MonthlyHours } from '../api/types'
import { formatDate, formatHours } from '../format'

/** One column per month. Every column carries its value, so no hover is needed to read it. */
export function FlightHoursChart({ months }: { months: MonthlyHours[] }) {
  const highest = Math.max(...months.map((month) => month.hours), 1)
  return (
    <ol className="columns">
      {months.map(({ month, hours }) => (
        <li key={month}>
          <span className="column-value">{formatHours(hours)}</span>
          <span className="column" style={{ height: `${(hours / highest) * 100}%` }} />
          <span className="column-label">{formatDate(month, 'month')}</span>
        </li>
      ))}
    </ol>
  )
}
