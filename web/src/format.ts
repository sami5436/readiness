import type { OpenWorkOrder, Status } from './api/types'

const wholeNumber = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 })
const oneDecimal = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

export const formatWhole = (value: number) => wholeNumber.format(value)
export const formatHours = (value: number) => oneDecimal.format(value)

/** "2026-01-15" becomes "15 Jan 2026". The date is read as UTC so no time zone can shift it. */
export function formatDate(iso: string, parts: 'full' | 'month' = 'full'): string {
  const date = new Date(`${iso}T00:00:00Z`)
  const month = date.toLocaleString('en-US', { month: 'short', timeZone: 'UTC' })
  return parts === 'month' ? month : `${date.getUTCDate()} ${month} ${date.getUTCFullYear()}`
}

export const plural = (count: number, one: string, many = `${one}s`) =>
  `${formatWhole(count)} ${count === 1 ? one : many}`

export const STATUS_LABEL: Record<Status, string> = {
  down: 'Grounded',
  degraded: 'Flies with a defect',
  'mission capable': 'Mission capable',
}

/** Name the inspection the way crews say it. "100HR" becomes "100 hour inspection". */
export const inspectionName = (code: string) => `${code.replace('HR', '')} hour inspection`

export function orderTitle(order: OpenWorkOrder): string {
  if (order.stage === 'in inspection') return inspectionName(order.work_type)
  return order.part_name ?? `“${order.part_text}”`
}

/** Say what an open order is waiting for, in words the officer would use. */
export function orderProgress(order: OpenWorkOrder): string {
  const missing = order.quantity_needed - order.quantity_issued
  switch (order.stage) {
    case 'in inspection':
      return 'Inspection under way'
    case 'part not identified':
      return 'No catalog part matches this name'
    case 'ready to install':
      return 'Part issued, ready to install'
    case 'part in stock':
      return `Needs ${missing}, ${order.quantity_available} in stock`
    case 'out of stock':
      return `Needs ${missing}, ${order.quantity_available || 'none'} in stock`
  }
}

/** "hours_lost" becomes "Hours lost". */
export const columnLabel = (name: string) =>
  name.charAt(0).toUpperCase() + name.slice(1).replaceAll('_', ' ')

/** Show one value from an answer whose columns are not known ahead of time. */
export function formatCell(
  value: string | number | boolean | null,
  column: string,
  decimal = false,
): string {
  if (value === null) return 'Not recorded'
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (typeof value === 'number') {
    // A work order number is a name, so it gets no comma.
    if (/number|year/.test(column)) return String(value)
    return decimal || !Number.isInteger(value) ? formatHours(value) : formatWhole(value)
  }
  return /^\d{4}-\d{2}-\d{2}$/.test(value) ? formatDate(value) : value
}
