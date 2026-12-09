import type { Status, Trigger } from "@/rfqs/types"

const zone = "Asia/Kolkata"
const inr = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" })
const plain = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const stamp = new Intl.DateTimeFormat("en-GB", { timeZone: zone, day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", hour12: true })
const day = new Intl.DateTimeFormat("en-GB", { timeZone: zone, day: "2-digit", month: "short", year: "numeric" })



const local = new Intl.DateTimeFormat("sv-SE", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })

export const statusLabel: Record<Status, string> = { scheduled: "Scheduled", active: "Active", closed: "Closed", force_closed: "Force Closed" }
export const triggerLabel: Record<Trigger, string> = { bid: "Bid received", rank_change: "Any rank change", l1_change: "L1 change" }

export const money = (value: number) => inr.format(value)
export const amount = (value: number) => plain.format(value)
export const when = (iso: string) => stamp.format(new Date(iso)).replace(/am|pm/, (part) => part.toUpperCase())
export const date = (value: string) => day.format(new Date(`${value}T00:00:00+05:30`))
export const minutesBetween = (from: string, to: string) => Math.round((Date.parse(to) - Date.parse(from)) / 60000)

export function timeLeft(close: string) {
  const minutes = Math.max(0, Math.ceil((Date.parse(close) - Date.now()) / 60000))
  return minutes >= 60 ? `${String(Math.floor(minutes / 60))} h ${String(minutes % 60)} min` : `${String(minutes)} min`
}

export const istInput = (minutes: number) => local.format(Date.now() + minutes * 60000).replace(" ", "T")
export const istDate = (days: number) => istInput(days * 1440).slice(0, 10)
export const toIso = (value: string) => `${value}:00+05:30`
