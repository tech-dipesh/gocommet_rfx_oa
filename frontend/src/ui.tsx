import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react"
import { statusLabel } from "@/lib/format"
import type { Status } from "@/rfqs/types"

export const buttonClass = "inline-flex h-9 items-center justify-center rounded-sm bg-accent px-4 text-sm font-semibold text-white disabled:bg-muted pointer-coarse:h-11"

const tone: Record<Status, string> = { active: "font-semibold text-accent", scheduled: "text-muted", closed: "text-ink", force_closed: "font-semibold text-black" }

export function Button({ className = "", ...props }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className={`${buttonClass} ${className}`} {...props} />
}

export function Field({ label, error, hint, ...props }: InputHTMLAttributes<HTMLInputElement> & { label: string; error?: string; hint?: string }) {
  return <label className="flex flex-col gap-1 text-sm font-medium text-ink">
    {label}
    <input aria-invalid={!!error} className={`h-10 w-full rounded-sm border bg-white px-3 text-base font-normal text-black ${error ? "border-danger" : "border-line"}`} {...props} />
    {error && <span className="font-normal text-danger">{error}</span>}
    {hint && !error && <span className="font-normal text-muted">{hint}</span>}
  </label>
}

export const StatusText = ({ status }: { status: Status }) => <span className={`text-sm ${tone[status]}`}>{statusLabel[status]}</span>

export const Notice = ({ children, danger = false }: { children: ReactNode; danger?: boolean }) => <p role={danger ? "alert" : "status"} className={`text-sm ${danger ? "text-danger" : "text-muted"}`}>{children}</p>
