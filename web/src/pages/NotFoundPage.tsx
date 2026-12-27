import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <>
      <title>Page not found | Readiness</title>
      <div className="headline">
        <h1>There is no page here</h1>
      </div>
      <p>
        <Link to="/">Go to the status board</Link>
      </p>
    </>
  )
}
