import type { DataGaps } from '../api/types'
import { useDataGaps } from '../api/queries'
import { Loaded } from '../components/Loaded'
import { formatHours, formatWhole, plural } from '../format'

export function GapsPage() {
  return <Loaded query={useDataGaps()}>{(gaps) => <Gaps {...gaps} />}</Loaded>
}

function Gaps(gaps: DataGaps) {
  const nameCount = gaps.unresolved_part_names.reduce((sum, name) => sum + name.times_seen, 0)
  return (
    <>
      <title>Data gaps | Readiness</title>
      <div className="headline">
        <h1>What the records cannot tell you</h1>
      </div>
      <p className="lede">
        These entries could not be matched, so they are missing from the other pages. Fix them in the
        system they came from.
      </p>

      <section>
        <h2>Open work with no known aircraft</h2>
        <table className="wide">
          <thead>
            <tr>
              <th>Work order</th>
              <th>Aircraft, as written</th>
              <th>Part</th>
              <th>Impact</th>
              <th>Opened</th>
            </tr>
          </thead>
          <tbody>
            {gaps.unplaced_open_work_orders.map((order) => (
              <tr key={order.work_order}>
                <td>{order.work_order}</td>
                <td>
                  <mark>{order.aircraft_text || 'blank'}</mark>
                </td>
                <td>{order.part_text}</td>
                <td>{order.impact.toUpperCase().startsWith('N') ? 'Grounds it' : 'Flies with a defect'}</td>
                <td>{order.opened}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section>
        <h2>Flights with no known aircraft</h2>
        <p>
          {plural(gaps.unplaced_flights, 'flight')} and {formatHours(gaps.unplaced_flight_hours)}{' '}
          hours belong to an aircraft nobody can name. The log has{' '}
          {formatHours(gaps.loaded_flight_hours)} other hours. An aircraft with a missing flight will
          reach its next inspection sooner than this app says.
        </p>
      </section>

      <section>
        <h2>Downtime with weak evidence</h2>
        <p>
          {plural(gaps.estimated_downtime_orders, 'repair')} had no downtime recorded, so it is
          estimated from the open and close dates.
          {gaps.unknown_downtime_orders > 0 &&
            ` ${formatWhole(gaps.unknown_downtime_orders)} had no close date either, and count as nothing.`}
        </p>
      </section>

      <section>
        <h2>Part names nobody could match</h2>
        <p className="lede">
          {nameCount} entries use these names. Their downtime appears as “Part not identified”.
        </p>
        <ul className="names">
          {gaps.unresolved_part_names.map((name) => (
            <li key={name.text}>
              {name.text}
              {name.times_seen > 1 && <b> ×{name.times_seen}</b>}
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
