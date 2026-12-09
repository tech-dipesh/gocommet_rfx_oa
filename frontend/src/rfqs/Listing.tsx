import { Link } from "react-router"
import { useFetchData } from "@/lib/api"
import { minutesBetween, money, when } from "@/lib/format"
import type { Listed } from "@/rfqs/types"
import { buttonClass, Notice, StatusText } from "@/ui"

const cell = "px-3 py-2 align-top"

export default function Listing() {
  const { data, error, loading } = useFetchData<Listed[]>("/rfqs", 5000)
  return <section className="flex max-w-6xl flex-col gap-5">
    <header className="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="font-heading text-3xl font-bold text-black">Auctions</h1>
        <p className="text-sm text-muted">Times are in IST. The list refreshes every 5 seconds.</p>
      </div>
      <Link to="/rfqs/new" className={buttonClass}>New RFQ</Link>
    </header>


    
    {loading && <Notice>Loading auctions...</Notice>}
    {error && <Notice danger>{error}</Notice>}
    {data?.length === 0 && <Notice>No auctions yet. Create the first RFQ to get started.</Notice>}
    {!!data?.length && <div className="overflow-x-auto">
      <table className="w-full min-w-180 border-collapse text-left text-sm">


        
        <thead>
          <tr className="border-b border-ink text-xs text-muted">
            <th className={`${cell} font-medium`}>RFQ</th>
            <th className={`${cell} text-right font-medium`}>Lowest bid</th>
            <th className={`${cell} font-medium`}>Current close</th>
            <th className={`${cell} font-medium`}>Forced close</th>
            <th className={`${cell} font-medium`}>Status</th>
          </tr>
        </thead>
        <tbody>
          {data.map((rfq) => {
            const extended = minutesBetween(rfq.original_close, rfq.close_at)
            return <tr key={rfq.id} className="border-b border-line">
              <td className={cell}>
                <Link to={`/rfqs/${rfq.id}`} className="flex flex-col">
                  <span className="font-mono text-xs text-accent">{rfq.ref}</span>
                  <span className="text-base text-black">{rfq.name}</span>
                </Link>
              </td>


              
              <td className={`${cell} text-right font-mono`}>{rfq.lowest === null ? <span className="font-body text-muted">No bids</span> : <span className="text-black">{money(rfq.lowest)}</span>}</td>
              <td className={`${cell} font-mono`}>{when(rfq.close_at)}{extended > 0 && <span className="ml-2 text-xs text-accent">+{extended} min</span>}</td>
              <td className={`${cell} font-mono`}>{when(rfq.forced_close_at)}</td>
              <td className={cell}><StatusText status={rfq.status} /></td>
            </tr>
          })}
        </tbody>
      </table>
    </div>}
  </section>
}
