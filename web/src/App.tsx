import { useEffect } from 'react'
import { NavLink, Outlet, Route, Routes, useLocation } from 'react-router'
import { useFleet, useResetDemo } from './api/queries'
import { formatDate } from './format'
import { AircraftPage } from './pages/AircraftPage'
import { AskPage } from './pages/AskPage'
import { DowntimePage } from './pages/DowntimePage'
import { FleetPage } from './pages/FleetPage'
import { GapsPage } from './pages/GapsPage'
import { NotFoundPage } from './pages/NotFoundPage'

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<FleetPage />} />
        <Route path="aircraft/:tail" element={<AircraftPage />} />
        <Route path="downtime" element={<DowntimePage />} />
        <Route path="ask" element={<AskPage />} />
        <Route path="gaps" element={<GapsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

function Layout() {
  const { pathname } = useLocation()
  const asOf = useFleet().data?.as_of
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <header className="placard">
        <NavLink to="/" className="wordmark">
          Readiness
        </NavLink>
        <nav aria-label="Main">
          <NavLink to="/">Status board</NavLink>
          <NavLink to="/downtime">Downtime</NavLink>
          <NavLink to="/ask">Ask</NavLink>
          <NavLink to="/gaps">Data gaps</NavLink>
        </nav>
        <p className="as-of">{asOf && <>As of {formatDate(asOf)}</>}</p>
      </header>
      <main id="main">
        <Outlet />
      </main>
      <Footer />
    </>
  )
}

function Footer() {
  const reset = useResetDemo()
  return (
    <footer>
      <p>A demo with a fictional squadron and generated records.</p>
      <button className="link" onClick={() => reset.mutate(undefined)} disabled={reset.isPending}>
        Reset demo data
      </button>
      <span role="status">{reset.isSuccess && 'Demo data reset.'}</span>
    </footer>
  )
}
