import { useState } from "react"
import type { SubmitEvent } from "react"
import { Link, useNavigate } from "react-router"
import { api, errorOf } from "@/lib/api"
import { istDate, istInput, toIso, triggerLabel } from "@/lib/format"
import type { Rfq, Trigger } from "@/rfqs/types"
import { Button, Field, Notice } from "@/ui"

const triggers: { value: Trigger; line: string }[] = [
  { value: "bid", line: "Any bid inside the window extends it." },
  { value: "rank_change", line: "Extends when a ranked carrier gets pushed down." },
  { value: "l1_change", line: "Extends only when the lowest bidder changes." },
]
const stamps = ["start_at", "close_at", "forced_close_at"]

export default function Create() {
  const navigate = useNavigate()
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [sending, setSending] = useState(false)
  const [rule, setRule] = useState({ x: "10", y: "5" })
  const submit = async (e: SubmitEvent<HTMLFormElement>) => {
    e.preventDefault()
    const entries = [...new FormData(e.currentTarget)].filter(([, value]) => value !== "")
    const body = Object.fromEntries(entries.map(([key, value]) => [key, stamps.includes(key) && typeof value === "string" ? toIso(value) : value]))
    setSending(true)


    
    try {
      const { data } = await api.post<Rfq>("/rfqs", body)
      void navigate(`/rfqs/${data.id}`)
    } catch (err) {
      const error = errorOf(err)
      setErrors(typeof error === "string" ? { form: error } : error)
      setSending(false)
    }
  }
  return <section className="flex max-w-2xl flex-col gap-6">
    <header>
      <h1 className="font-heading text-3xl font-bold text-black">New RFQ</h1>
      <p className="text-sm text-muted">Times are in IST.</p>
    </header>
    <form onSubmit={(e) => { void submit(e) }} className="flex flex-col gap-5" noValidate>
      <Field label="RFQ name" name="name" placeholder="e.g. Mumbai to Delhi, 22ft FTL" hint="It gets an ID like RFQ-1007 when you save." error={errors.name} />


      
      <div className="grid gap-3 sm:grid-cols-3">
        <Field label="Bid start" name="start_at" type="datetime-local" defaultValue={istInput(2)} error={errors.start_at} />
        <Field label="Bid close" name="close_at" type="datetime-local" defaultValue={istInput(32)} error={errors.close_at} />
        <Field label="Forced close" name="forced_close_at" type="datetime-local" defaultValue={istInput(47)} error={errors.forced_close_at} />
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <Field label="Pickup date" name="pickup_date" type="date" defaultValue={istDate(3)} error={errors.pickup_date} />
        <Field label="Trigger window (X min)" name="trigger_window" type="number" min="1" value={rule.x} onChange={(e) => { setRule({ ...rule, x: e.target.value }) }} error={errors.trigger_window} />
        <Field label="Extension (Y min)" name="extension" type="number" min="1" value={rule.y} onChange={(e) => { setRule({ ...rule, y: e.target.value }) }} error={errors.extension} />
      </div>
      <Field label="Minimum decrement (₹)" name="min_decrement" type="number" min="0" step="0.01" defaultValue="0" hint="How much lower a carrier's next bid has to be." error={errors.min_decrement} />
      <fieldset className="flex flex-col gap-2">
        <legend className="mb-1 text-sm font-medium">What extends the auction</legend>
        {triggers.map((option) => <label key={option.value} className="flex items-start gap-3 py-1 text-sm">
          <input type="radio" name="trigger" value={option.value} defaultChecked={option.value === "bid"} className="mt-1 size-4 accent-accent" />
          <span><span className="font-medium text-black">{triggerLabel[option.value]}</span> <span className="text-muted">{option.line}</span></span>
        </label>)}
        {errors.trigger && <Notice danger>{errors.trigger}</Notice>}
      </fieldset>

      
      <p className="text-sm text-muted">A qualifying bid in the last {rule.x || "X"} min pushes the close out by {rule.y || "Y"} min. It never goes past the forced close.</p>
      {(errors.form ?? errors.body) && <Notice danger>{errors.form ?? errors.body}</Notice>}
      <div className="flex items-center gap-4">
        <Button type="submit" disabled={sending}>{sending ? "Creating..." : "Create RFQ"}</Button>
        <Link to="/" className="text-sm text-muted">Cancel</Link>
      </div>
    </form>
  </section>
}
