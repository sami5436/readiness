import { useState } from 'react'
import { useParams } from 'react-router'
import type { AircraftDetail, HistoryEvent, InspectionDue } from '../api/types'
import { useAircraft } from '../api/queries'
import { FlightHoursChart } from '../components/FlightHoursChart'
import { Loaded } from '../components/Loaded'
import { OpenOrder } from '../components/OpenOrder'
import { RepeatFailures } from '../components/RepeatFailures'
import { StatusMark } from '../components/StatusMark'
import { formatDate, formatHours, formatWhole, inspectionName, STATUS_LABEL } from '../format'

const FIRST_EVENTS = 8

export function AircraftPage() {
  const { tail = '' } = useParams()
  // The key gives each aircraft its own state, such as whether its history is expanded.
  return (
    <Loaded query={useAircraft(tail)}>{(aircraft) => <Aircraft key={tail} {...aircraft} />}</Loaded>
  )
}

function Aircraft(aircraft: AircraftDetail) {
  return (
    <>
      <title>{`${aircraft.tail} | Readiness`}</title>
      <div className="headline aircraft-head">
        <StatusMark status={aircraft.status} />
        <h1>{aircraft.tail}</h1>
        <p>{STATUS_LABEL[aircraft.status]}</p>
      </div>
      <dl className="facts">
        <Fact name="Type" value={aircraft.variant} />
        <Fact name="Base" value={aircraft.base} />
        <Fact name="Serial" value={aircraft.serial} />
        <Fact name="Flight hours" value={formatHours(aircraft.total_hours)} />
        {aircraft.delivered_on && (
          <Fact name="Delivered" value={formatDate(aircraft.delivered_on)} />
        )}
      </dl>

      <section>
        <h2>Open work</h2>
        {aircraft.open_work_orders.length === 0 && <p className="empty">No open work orders.</p>}
        {aircraft.open_work_orders.map((order) => (
          <OpenOrder key={order.number} order={order} />
        ))}
      </section>

      <div className="pair">
        <section>
          <h2>Next inspections</h2>
          {aircraft.inspections.map((inspection) => (
            <InspectionGauge key={inspection.type} {...inspection} />
          ))}
        </section>
        <section>
          <h2>Flight hours by month</h2>
          <FlightHoursChart months={aircraft.monthly_hours} />
        </section>
      </div>

      {aircraft.recurring_failures.length > 0 && (
        <section>
          <h2>Parts that keep failing</h2>
          <RepeatFailures failures={aircraft.recurring_failures} showAircraft={false} />
        </section>
      )}
      <History events={aircraft.history} />
    </>
  )
}

function Fact({ name, value }: { name: string; value: string }) {
  return (
    <div>
      <dt>{name}</dt>
      <dd>{value}</dd>
    </div>
  )
}

function InspectionGauge({ type, hours_left }: InspectionDue) {
  const interval = Number.parseInt(type)
  const used = Math.min(Math.max(1 - hours_left / interval, 0), 1)
  return (
    <div className="gauge">
      <p>
        {inspectionName(type)}
        <b>{hours_left > 0 ? `${formatHours(hours_left)} hours left` : 'Overdue'}</b>
      </p>
      <div className="track">
        <div style={{ width: `${used * 100}%` }} />
      </div>
    </div>
  )
}

function History({ events }: { events: HistoryEvent[] }) {
  const [showAll, setShowAll] = useState(false)
  const shown = showAll ? events : events.slice(0, FIRST_EVENTS)
  return (
    <section>
      <h2>Maintenance history</h2>
      <ol className="history">
        {shown.map((event) => (
          <li key={event.work_order_number} className={event.kind}>
            <time dateTime={event.opened_on}>{formatDate(event.opened_on)}</time>
            <div>
              <p className="order-title">
                {event.kind === 'inspection' ? inspectionName(event.title) : event.title}
              </p>
              <p className="quiet">
                {event.condition && `${event.condition.toLowerCase()}, `}
                {event.closed_on ? `closed ${formatDate(event.closed_on)}` : 'close date not recorded'}
                , work order {event.work_order_number}
              </p>
            </div>
            <p className="number">{lostTime(event)}</p>
          </li>
        ))}
      </ol>
      {events.length > FIRST_EVENTS && !showAll && (
        <button className="plain" onClick={() => setShowAll(true)}>
          Show all {events.length} jobs
        </button>
      )}
    </section>
  )
}

function lostTime(event: HistoryEvent): string {
  if (event.impact === 'PMC') return 'Kept flying'
  if (event.hours_down === null) return 'Hours not recorded'
  return `${event.hours_down_is_estimate ? 'About ' : ''}${formatWhole(event.hours_down)} hours down`
}
