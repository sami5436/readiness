import { Link, useSearchParams } from 'react-router'
import type { AircraftSummary, Fleet } from '../api/types'
import { useFleet } from '../api/queries'
import { Loaded } from '../components/Loaded'
import { OpenOrder } from '../components/OpenOrder'
import { Ramp } from '../components/Ramp'
import { StatusMark } from '../components/StatusMark'
import { formatHours, inspectionName, plural } from '../format'

const DUE_SOON_HOURS = 15

export function FleetPage() {
  return <Loaded query={useFleet()}>{(fleet) => <Board fleet={fleet} />}</Loaded>
}

function Board({ fleet }: { fleet: Fleet }) {
  // The base lives in the address, so a filtered board can be shared as a link.
  const [params, setParams] = useSearchParams()
  const base = params.get('base')
  const bases = [...new Set(fleet.aircraft.map((one) => one.base))].sort()
  const shown = fleet.aircraft.filter((one) => !base || one.base === base)
  const capable = shown.filter((one) => one.status === 'mission capable').length

  return (
    <>
      <title>Status board | Readiness</title>
      <div className="headline">
        <h1>
          <em>{capable}</em> of {shown.length} aircraft are mission capable
        </h1>
        <label>
          Base{' '}
          <select
            value={base ?? ''}
            onChange={(event) => setParams(event.target.value ? { base: event.target.value } : {})}
          >
            <option value="">Both bases</option>
            {bases.map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </label>
      </div>
      <Ramp aircraft={shown} />
      {fleet.unplaced_open_work_orders > 0 && (
        <p className="notice">
          {plural(fleet.unplaced_open_work_orders, 'open work order')} cannot be tied to an aircraft,
          so one aircraft may be worse than it looks here. <Link to="/gaps">See the data gaps</Link>
        </p>
      )}
      <Problems title="Grounded" aircraft={shown.filter((one) => one.status === 'down')} />
      <Problems
        title="Flies with a defect"
        aircraft={shown.filter((one) => one.status === 'degraded')}
      />
      <InspectionsDue aircraft={shown} />
    </>
  )
}

function Problems({ title, aircraft }: { title: string; aircraft: AircraftSummary[] }) {
  return (
    <section>
      <h2>{title}</h2>
      {aircraft.length === 0 && <p className="empty">None right now.</p>}
      {aircraft.map((one) => (
        <article className="problem-row" key={one.tail}>
          <Link className="tail" to={`/aircraft/${one.tail}`}>
            <StatusMark status={one.status} />
            {one.tail}
          </Link>
          <div>
            {one.next_inspection && one.next_inspection.hours_left <= 0 && (
              <p className="order-title">{inspectionName(one.next_inspection.type)} overdue</p>
            )}
            {one.open_work_orders.map((order) => (
              <OpenOrder key={order.number} order={order} />
            ))}
          </div>
        </article>
      ))}
    </section>
  )
}

function InspectionsDue({ aircraft }: { aircraft: AircraftSummary[] }) {
  const due = aircraft
    .flatMap((one) => {
      const next = one.next_inspection
      const isUnderWay = one.open_work_orders.some((order) => order.work_type === next?.type)
      return next && !isUnderWay && next.hours_left <= DUE_SOON_HOURS ? [{ tail: one.tail, next }] : []
    })
    .sort((a, b) => a.next.hours_left - b.next.hours_left)

  return (
    <section>
      <h2>Inspections due within {DUE_SOON_HOURS} flight hours</h2>
      {due.length === 0 ? (
        <p className="empty">None right now.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Aircraft</th>
              <th>Inspection</th>
              <th className="number">Hours left</th>
            </tr>
          </thead>
          <tbody>
            {due.map(({ tail, next }) => (
              <tr key={tail}>
                <td>
                  <Link to={`/aircraft/${tail}`}>{tail}</Link>
                </td>
                <td>{inspectionName(next.type)}</td>
                <td className="number">{formatHours(next.hours_left)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
