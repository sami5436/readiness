import { Link } from 'react-router'
import type { RecurringFailure } from '../api/types'
import { formatDate, formatWhole } from '../format'

export function RepeatFailures(props: { failures: RecurringFailure[]; showAircraft: boolean }) {
  const { failures, showAircraft } = props
  return (
    <table>
      <thead>
        <tr>
          {showAircraft && <th>Aircraft</th>}
          <th>Part</th>
          <th className="number">Failures</th>
          <th className="number">Hours lost</th>
          <th className="optional">Last failed</th>
        </tr>
      </thead>
      <tbody>
        {failures.map((failure) => (
          <tr key={failure.tail + failure.part_number}>
            {showAircraft && (
              <td>
                <Link to={`/aircraft/${failure.tail}`}>{failure.tail}</Link>
              </td>
            )}
            <td>{failure.part_name}</td>
            <td className="number">{failure.failures}</td>
            <td className="number">{formatWhole(failure.hours_lost)}</td>
            <td className="optional">{formatDate(failure.last_failed_on)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
