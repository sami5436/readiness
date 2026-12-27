import { Link } from 'react-router'
import type { AircraftSummary, Status } from '../api/types'
import { STATUS_LABEL } from '../format'
import { StatusMark } from './StatusMark'

const ORDER: Status[] = ['down', 'degraded', 'mission capable']

/** Every aircraft in one block, in tail order, like a walk down the parking ramp. */
export function Ramp({ aircraft }: { aircraft: AircraftSummary[] }) {
  return (
    <figure className="ramp">
      <ol>
        {aircraft.map(({ tail, status }) => (
          <li key={tail}>
            <Link to={`/aircraft/${tail}`} aria-label={`${tail}, ${STATUS_LABEL[status]}`}>
              <StatusMark status={status} />
              <span>{tail.replace('RD-', '')}</span>
            </Link>
          </li>
        ))}
      </ol>
      <figcaption>
        {ORDER.map((status) => (
          <span key={status}>
            <StatusMark status={status} />
            <b>{aircraft.filter((one) => one.status === status).length}</b> {STATUS_LABEL[status]}
          </span>
        ))}
      </figcaption>
    </figure>
  )
}
