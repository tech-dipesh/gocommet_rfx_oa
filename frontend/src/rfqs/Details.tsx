import { Link, useParams } from "react-router"
import { useFetchData } from "@/lib/api"
import { amount, date, minutesBetween, money, timeLeft, triggerLabel, when } from "@/lib/format"
import BidForm from "@/rfqs/BidForm"
import type { Detail, Rfq } from "@/rfqs/types"
import { Notice, StatusText } from "@/ui"

const cell = "whitespace-nowrap px-3 py-2"
const kindTone = { bid: "text-muted", extended: "text-accent", capped: "text-accent", closed: "text-black", force_closed: "text-black" }

function countdown(rfq: Rfq) {
  if (rfq.status === "scheduled") return `Opens ${when(rfq.start_at)}`
  return rfq.status === "active" ? `${timeLeft(rfq.close_at)} left` : "Ended"
}

export default function Details() {
  const { id = "" } = useParams()
  const { data, error, loading, reload } = useFetchData<Detail>(`/rfqs/${id}`, 5000)
  if (loading) return <Notice>Loading auction...</Notice>
  if (!data) return <div className="flex flex-col gap-2"><Notice danger>{error}</Notice><Link to="/" className="text-sm text-accent">Back to auctions</Link></div>
  const { rfq, ranking, logs } = data
  const extended = minutesBetween(rfq.original_close, rfq.close_at)
  const [l1] = ranking
  const ended = rfq.status === "closed" || rfq.status === "force_closed"
  const facts = [
    { label: "Current close", value: when(rfq.close_at), note: extended > 0 ? `extended by ${String(extended)} min` : "not extended" },
    { label: "Forced close", value: when(rfq.forced_close_at), note: countdown(rfq) },
    { label: "Lowest bid", value: l1 ? money(l1.total) : "No bids", note: l1 ? `L1, ${l1.carrier}` : "no L1" },
    { label: "Pickup", value: date(rfq.pickup_date), note: `${String(ranking.length)} carrier${ranking.length === 1 ? "" : "s"} bidding` },
  ]
  const settings: [string, string][] = [
    ["Trigger", triggerLabel[rfq.trigger]],
    ["Trigger window (X)", `${String(rfq.trigger_window)} min`],
    ["Extension (Y)", `${String(rfq.extension)} min`],
    ["Minimum decrement", money(rfq.min_decrement)],
    ["Bid start", when(rfq.start_at)],
    ["Original close", when(rfq.original_close)],
  ]
  return <article className="flex max-w-6xl flex-col gap-6">
    <Link to="/" className="self-start text-sm text-accent">Back to auctions</Link>
    <header className="flex flex-col gap-1">
      <div className="flex flex-wrap items-center gap-3">
        <span className="font-mono text-sm text-black">{rfq.ref}</span>
        <StatusText status={rfq.status} />
        {error && <Notice danger>{error}</Notice>}
      </div>
      <h1 className="font-heading text-3xl font-bold text-black">{rfq.name}</h1>
    </header>
    <dl className="grid grid-cols-2 gap-x-6 gap-y-4 lg:grid-cols-4">
      {facts.map((fact) => <div key={fact.label} className="flex flex-col">
        <dt className="text-xs text-muted">{fact.label}</dt>
        <dd className="font-mono text-base text-black">{fact.value}</dd>
        <dd className="text-xs text-muted">{fact.note}</dd>
      </div>)}
    </dl>

    
    <section aria-labelledby="ranking" className="flex flex-col gap-2">
      <h2 id="ranking" className="font-heading text-xl font-bold text-black">Ranking</h2>
      {ranking.length === 0 && <Notice>{ended ? "No bids were placed, so there's no L1." : "No bids yet."}</Notice>}
      {ranking.length > 0 && <div className="overflow-x-auto">
        <table className="w-full min-w-180 border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-ink text-xs text-muted">
              <th className={`${cell} font-medium`}>Rank</th>
              <th className={`${cell} font-medium`}>Carrier</th>
              <th className={`${cell} text-right font-medium`}>Freight (₹)</th>
              <th className={`${cell} text-right font-medium`}>Origin (₹)</th>
              <th className={`${cell} text-right font-medium`}>Destination (₹)</th>
              <th className={`${cell} text-right font-medium`}>Total</th>
              <th className={`${cell} font-medium`}>Transit</th>
              <th className={`${cell} font-medium`}>Valid until</th>
            </tr>
          </thead>
          <tbody className="font-mono">
            {ranking.map((bid) => <tr key={bid.id} className="border-b border-line">
              <td className={`${cell} ${bid.rank === 1 ? "font-semibold text-accent" : ""}`}>L{bid.rank}</td>
              <td className={`${cell} font-body text-black`}>{bid.carrier}</td>
              <td className={`${cell} text-right`}>{amount(bid.freight)}</td>
              <td className={`${cell} text-right`}>{amount(bid.origin)}</td>
              <td className={`${cell} text-right`}>{amount(bid.destination)}</td>
              <td className={`${cell} text-right font-semibold text-black`}>{money(bid.total)}</td>
              <td className={cell}>{bid.transit_days} d</td>
              <td className={cell}>{date(bid.valid_until)}</td>
            </tr>)}
          </tbody>
        </table>
      </div>}
    </section>


    
    <div className="grid gap-10 lg:grid-cols-5">
      <section aria-labelledby="activity" className="flex min-w-0 flex-col gap-2 lg:col-span-3">
        <h2 id="activity" className="font-heading text-xl font-bold text-black">Activity</h2>
        <ol className="flex flex-col">
          {logs.map((entry) => <li key={`${entry.created_at}-${entry.kind}`} className="flex gap-3 border-b border-line py-2 text-sm">
            <span className="w-20 shrink-0 font-mono text-xs text-muted">{when(entry.created_at).split(", ")[1]}</span>
            <span className={kindTone[entry.kind]}>{entry.message}</span>
          </li>)}
        </ol>
      </section>
      <div className="flex flex-col gap-10 lg:col-span-2">
        {rfq.status === "active" && <BidForm rfq={rfq} onPlaced={reload} />}
        {rfq.status === "scheduled" && <Notice>Bidding opens at {when(rfq.start_at)}.</Notice>}
        {ended && <Notice>Bidding is closed. {l1 ? `${l1.carrier} finished L1 at ${money(l1.total)}.` : "No carrier placed a bid."}</Notice>}
        <section aria-labelledby="settings" className="flex flex-col gap-2">
          <h2 id="settings" className="font-heading text-xl font-bold text-black">Settings</h2>
          <dl className="grid grid-cols-[1fr_auto] gap-x-4 gap-y-1 text-sm">
            {settings.flatMap(([label, value]) => [
              <dt key={`${label}-t`} className="text-muted">{label}</dt>,
              <dd key={`${label}-d`} className="text-right font-mono text-black">{value}</dd>,
            ])}
          </dl>
        </section>
      </div>
    </div>
  </article>
}
