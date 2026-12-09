import { isRouteErrorResponse, Link, useRouteError } from "react-router"

export default function Errorpage() {
  const error = useRouteError()
  const missing = isRouteErrorResponse(error) && error.status === 404
  return <div className="flex min-h-dvh flex-col items-start gap-3 px-6 py-10">
    <h1 className="font-heading text-3xl font-bold text-black">{missing ? "Page not found" : "Something broke"}</h1>
    <p className="text-sm text-muted">{missing ? "That page doesn't exist." : "Reload the page, and if it keeps happening, check that the API is running."}</p>
    <Link to="/" className="text-sm font-medium text-accent">Back to auctions</Link>
  </div>
}
