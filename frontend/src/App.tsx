import { NavLink, Outlet } from "react-router"

const link = ({ isActive }: { isActive: boolean }) => `rounded-sm py-1.5 text-sm pointer-coarse:py-3 ${isActive ? "font-semibold text-black" : "text-muted"}`

export default function App() {
  return <div className="flex min-h-dvh flex-col md:flex-row">
    <nav aria-label="Main" className="flex shrink-0 items-center gap-5 border-b border-line px-4 py-3 md:w-44 md:flex-col md:items-start md:gap-1 md:border-r md:border-b-0 md:px-5 md:py-6">
      <span className="font-heading text-lg font-bold text-black md:mb-4">RFQ Auctions</span>
      <NavLink to="/" end className={link}>Auctions</NavLink>
      <NavLink to="/rfqs/new" className={link}>New RFQ</NavLink>
    </nav>
    <main className="min-w-0 flex-1 px-4 py-6 md:px-10 md:py-8">
      <Outlet />
    </main>
  </div>
}
