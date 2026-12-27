import type { Status } from '../api/types'
import { STATUS_LABEL } from '../format'

/**
 * The symbols from US military aircraft maintenance forms.
 * A cross means the aircraft may not fly. A diagonal means it flies with a known defect.
 * An empty box means no open defects.
 */
export function StatusMark({ status }: { status: Status }) {
  return (
    <svg className={`mark ${status.replace(' ', '-')}`} viewBox="0 0 20 20" role="img">
      <title>{STATUS_LABEL[status]}</title>
      <rect x="1" y="1" width="18" height="18" />
      {status !== 'mission capable' && <path d="M4 16 16 4" />}
      {status === 'down' && <path d="M4 4 16 16" />}
    </svg>
  )
}
