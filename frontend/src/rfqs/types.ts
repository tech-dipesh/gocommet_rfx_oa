export type Status = "scheduled" | "active" | "closed" | "force_closed"
export type Trigger = "bid" | "rank_change" | "l1_change"

export interface Rfq {
  id: string
  ref: string
  name: string
  start_at: string
  original_close: string
  close_at: string
  forced_close_at: string
  pickup_date: string
  trigger_window: number
  extension: number
  trigger: Trigger
  min_decrement: number
  status: Status
}

export interface Listed extends Rfq { lowest: number | null }

export interface Ranked {
  id: string
  carrier: string
  freight: number
  origin: number
  destination: number
  total: number
  transit_days: number
  valid_until: string
  rank: number
}

export interface Entry { kind: "bid" | "extended" | "capped" | "closed" | "force_closed"; message: string; created_at: string }

export interface Detail { rfq: Rfq; ranking: Ranked[]; logs: Entry[] }

export interface BidResult { extended: boolean; close_at: string; ranking: Ranked[] }
