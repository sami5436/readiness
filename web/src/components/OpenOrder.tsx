import { useState } from 'react'
import type { OpenWorkOrder } from '../api/types'
import { useFinishRepair } from '../api/queries'
import { orderProgress, orderTitle, plural } from '../format'
import { IssuePartDialog } from './IssuePartDialog'

/** One open work order: what is wrong, what it waits for, and the next thing to do about it. */
export function OpenOrder({ order }: { order: OpenWorkOrder }) {
  const [isIssuing, setIsIssuing] = useState(false)
  const finish = useFinishRepair()
  const canIssue = order.stage === 'part in stock' || (order.stage === 'out of stock' && order.quantity_available > 0)
  const canFinish = order.stage === 'ready to install' || order.stage === 'part not identified'

  return (
    <div className="order">
      <div>
        <p className="order-title">{orderTitle(order)}</p>
        <p className="quiet">
          {order.condition && `${order.condition.toLowerCase()}, `}open {plural(order.days_open, 'day')},
          work order {order.number}
        </p>
      </div>
      <p className={`stage ${order.stage.replaceAll(' ', '-')}`}>{orderProgress(order)}</p>
      <div className="order-action">
        {canIssue && 
          <button className="plain" onClick={() => setIsIssuing(true)}>
            Issue part
          </button>
        }
        {canFinish && (
          <button
            className={order.stage === 'ready to install' ? '' : 'plain'}
            onClick={() => finish.mutate(order.number)}
            disabled={finish.isPending}
          >
            Finish repair
          </button>
        )}
      </div>
      {finish.isError && (
        <p className="problem" role="alert">
          {finish.error.message}
        </p>
      )}
      {isIssuing && <IssuePartDialog order={order} onClose={() => setIsIssuing(false)} />}
    </div>
  )
}
