import { useEffect, useRef, useState } from 'react'
import type { OpenWorkOrder, StockBin } from '../api/types'
import { useIssuePart, useStockForOrder } from '../api/queries'
import { formatDate, orderTitle, plural } from '../format'
import { Loaded } from './Loaded'

export function IssuePartDialog(props: { order: OpenWorkOrder; onClose: () => void }) {
  const { order, onClose } = props
  const dialog = useRef<HTMLDialogElement>(null)
  const stock = useStockForOrder(order.number)
  // showModal traps focus and closes on Escape, which a plain element would not do.
  useEffect(() => {
    dialog.current?.showModal()
  }, [])

  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="issue-title">
      <h2 id="issue-title">Issue {orderTitle(order)}</h2>
      <p className="quiet">
        To {order.tail}, work order {order.number}
      </p>
      <Loaded query={stock}>
        {(bins) => (
          <IssueForm
            order={order}
            bins={bins.filter((bin) => bin.available > 0)}
            onDone={() => dialog.current?.close()}
          />
        )}
      </Loaded>
    </dialog>
  )
}

function IssueForm(props: { order: OpenWorkOrder; bins: StockBin[]; onDone: () => void }) {
  const { order, bins, onDone } = props
  const issue = useIssuePart(order.number)
  const [binName, setBinName] = useState(bins[0]?.bin)
  // One ID per open dialog. A double click sends the same ID, and the API counts it once.
  const [requestId] = useState(() => crypto.randomUUID())
  const bin = bins.find((one) => one.bin === binName)
  if (!bin) return <p>Nobody has any left. Close this and check the board again.</p>

  const quantity = Math.min(order.quantity_needed - order.quantity_issued, bin.available)
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        issue.mutate({ request_id: requestId, bin: bin.bin, quantity }, { onSuccess: onDone })
      }}
    >
      <fieldset>
        <legend>Take from</legend>
        {bins.map((one) => (
          <label key={one.bin}>
            <input
              type="radio"
              name="bin"
              checked={one.bin === bin.bin}
              onChange={() => setBinName(one.bin)}
            />
            <b>Bin {one.bin}</b>
            <span>{one.available} left</span>
            <span className="quiet">
              {one.counted_on && `counted ${formatDate(one.counted_on)}`}
            </span>
          </label>
        ))}
      </fieldset>
      {issue.isError && (
        <p className="problem" role="alert">
          {issue.error.message}
        </p>
      )}
      <div className="dialog-actions">
        <button type="button" className="plain" onClick={onDone}>
          Cancel
        </button>
        <button type="submit" disabled={issue.isPending}>
          Issue {plural(quantity, 'part')}
        </button>
      </div>
    </form>
  )
}
