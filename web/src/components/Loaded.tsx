import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'

/** Show a loading line, a problem with a way to retry, or the content once it arrives. */
export function Loaded<T>(props: { query: UseQueryResult<T>; children: (data: T) => ReactNode }) {
  const { query, children } = props
  if (query.data !== undefined) return children(query.data)
  if (query.isError) {
    return (
      <div className="problem" role="alert">
        <p>{query.error.message}</p>
        <button onClick={() => query.refetch()}>Try again</button>
      </div>
    )
  }
  return <p className="loading">Loading…</p>
}
