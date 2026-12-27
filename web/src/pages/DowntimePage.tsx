import { useSearchParams } from 'react-router'
import type { DowntimeDriver } from '../api/types'
import { type DowntimeGrouping, useDowntime } from '../api/queries'
import { Loaded } from '../components/Loaded'
import { RepeatFailures } from '../components/RepeatFailures'
import { formatWhole } from '../format'

const GROUPINGS: Record<DowntimeGrouping, string> = {
  part: 'Part',
  condition: 'Failure type',
  base: 'Base',
}
const ROWS_SHOWN = 12

const isGrouping = (text: string | null): text is DowntimeGrouping => text !== null && text in GROUPINGS

export function DowntimePage() {
  const [params, setParams] = useSearchParams()
  const requested = params.get('by')
  const by = isGrouping(requested) ? requested : 'part'

  return (
    <Loaded query={useDowntime(by)}>
      {({ total_hours, drivers, recurring_failures }) => (
        <>
          <title>Downtime | Readiness</title>
          <div className="headline">
            <h1>
              Failures have cost <em>{formatWhole(total_hours)}</em> hours on the ground
            </h1>
          </div>
          <p className="lede">
            Since 1 Jan 2025. Counts finished repairs that kept an aircraft from flying. Inspections
            are not included.
          </p>
          <section>
            <h2>Hours lost by {GROUPINGS[by].toLowerCase()}</h2>
            <div className="choices" role="group" aria-label="Group hours by">
              {Object.entries(GROUPINGS).map(([key, label]) => (
                <button
                  key={key}
                  aria-pressed={key === by}
                  onClick={() => setParams(key === 'part' ? {} : { by: key })}
                >
                  {label}
                </button>
              ))}
            </div>
            <DriverTable heading={GROUPINGS[by]} drivers={drivers} />
          </section>
          <section>
            <h2>Parts that keep failing on the same aircraft</h2>
            <p className="lede">Three or more failures of one part. Fixing the cause may save the most time.</p>
            <RepeatFailures failures={recurring_failures} showAircraft />
          </section>
        </>
      )}
    </Loaded>
  )
}

/** A table with a bar in each row, so the ranking can be both seen and read. */
function DriverTable({ heading, drivers }: { heading: string; drivers: DowntimeDriver[] }) {
  const highest = Math.max(...drivers.map((driver) => driver.hours_lost), 1)
  const hidden = drivers.slice(ROWS_SHOWN)
  const hiddenHours = hidden.reduce((sum, driver) => sum + driver.hours_lost, 0)
  return (
    <table className="drivers">
      <thead>
        <tr>
          <th>{heading}</th>
          <th className="number">Hours lost</th>
          <th className="bar-cell">
            <span className="visually-hidden">Share of the highest</span>
          </th>
          <th className="number optional">Repairs</th>
          <th className="number optional">Aircraft</th>
        </tr>
      </thead>
      <tbody>
        {drivers.slice(0, ROWS_SHOWN).map((driver) => (
          <tr key={driver.label} className={driver.label.startsWith('Part not') ? 'unknown' : ''}>
            <td>{driver.label}</td>
            <td className="number">{formatWhole(driver.hours_lost)}</td>
            <td className="bar-cell">
              <div className="bar" style={{ width: `${(driver.hours_lost / highest) * 100}%` }} />
            </td>
            <td className="number optional">{driver.work_orders}</td>
            <td className="number optional">{driver.aircraft}</td>
          </tr>
        ))}
      </tbody>
      {hidden.length > 0 && (
        <tfoot>
          <tr>
            <td>{hidden.length} others</td>
            <td className="number">{formatWhole(hiddenHours)}</td>
            <td className="bar-cell" />
            <td className="optional" />
            <td className="optional" />
          </tr>
        </tfoot>
      )}
    </table>
  )
}
