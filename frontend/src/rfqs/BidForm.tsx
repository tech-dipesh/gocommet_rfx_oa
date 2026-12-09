import { useState } from "react"
import type { SubmitEvent } from "react"
import { api, errorOf } from "@/lib/api"
import { date, money, when } from "@/lib/format"
import type { BidResult, Rfq } from "@/rfqs/types"
import { Button, Field, Notice } from "@/ui"

const blank = { freight: "", origin: "", destination: "" }

export default function BidForm({ rfq, onPlaced }: { rfq: Rfq; onPlaced: () => void }) {
  const [charges, setCharges] = useState(blank)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [note, setNote] = useState<string>()
  const [sending, setSending] = useState(false)
  const total = Object.values(charges).reduce((sum, value) => sum + (Number(value) || 0), 0)
  const charge = (name: keyof typeof blank) => ({ name, value: charges[name], onChange: (e: { target: { value: string } }) => { setCharges({ ...charges, [name]: e.target.value }) } })
  const submit = async (e: SubmitEvent<HTMLFormElement>) => {
    e.preventDefault()
    const body = Object.fromEntries([...new FormData(e.currentTarget)].filter(([, value]) => value !== ""))
    setSending(true)
    try {
      const { data } = await api.post<BidResult>(`/rfqs/${rfq.id}/bids`, body)
      setErrors({})
      setCharges(blank)
      setNote(data.extended ? `Bid placed. The auction now closes at ${when(data.close_at)}.` : "Bid placed.")
      onPlaced()
    } catch (err) {
      const error = errorOf(err)
      setNote(undefined)
      setErrors(typeof error === "string" ? { form: error } : error)
    } finally {
      setSending(false)
    }
  }
  return <form aria-labelledby="bid" onSubmit={(e) => { void submit(e) }} className="flex flex-col gap-4">
    <h2 id="bid" className="font-heading text-xl font-bold text-black">Place a bid</h2>
    <Field label="Carrier name" name="carrier" placeholder="e.g. Konkan Cargo Movers" autoComplete="organization" error={errors.carrier} />
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
      <Field label="Freight" type="number" inputMode="decimal" min="0" step="0.01" placeholder="0.00" error={errors.freight} {...charge("freight")} />
      <Field label="Origin" type="number" inputMode="decimal" min="0" step="0.01" placeholder="0.00" error={errors.origin} {...charge("origin")} />
      <Field label="Destination" type="number" inputMode="decimal" min="0" step="0.01" placeholder="0.00" error={errors.destination} {...charge("destination")} />
    </div>


    
    <div className="grid grid-cols-2 gap-3">
      <Field label="Transit time (days)" name="transit_days" type="number" min="1" placeholder="5" error={errors.transit_days} />
      <Field label="Quote valid until" name="valid_until" type="date" defaultValue={rfq.pickup_date} min={rfq.pickup_date} error={errors.valid_until} />
    </div>
    <div className="flex items-baseline justify-between border-y border-line py-2">
      <span className="text-sm">Total</span>
      <span className="font-mono text-lg font-semibold text-black">{money(total)}</span>
    </div>


    
    {errors.total && <Notice danger>{errors.total}</Notice>}
    <p className="text-xs text-muted">Bidding again? Beat your last bid by at least {money(rfq.min_decrement)}. The quote must stay valid until pickup on {date(rfq.pickup_date)}.</p>
    {errors.form && <Notice danger>{errors.form}</Notice>}
    {note && <Notice>{note}</Notice>}
    <Button type="submit" disabled={sending} className="self-start">{sending ? "Placing bid..." : "Place bid"}</Button>
  </form>
}
