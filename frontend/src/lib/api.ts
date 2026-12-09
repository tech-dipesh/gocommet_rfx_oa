import axios from "axios"
import { useEffect, useState } from "react"

export type ApiError = string | Record<string, string>

export const api = axios.create({ baseURL: import.meta.env.VITE_API, timeout: 15000 })

export const errorOf = (err: unknown): ApiError => axios.isAxiosError<{ error?: ApiError }>(err) ? err.response?.data.error ?? "Can't reach the server right now, try again" : "Something went wrong"

export const firstError = (error: ApiError) => typeof error === "string" ? error : Object.values(error)[0] ?? "Something went wrong"

export function useFetchData<T>(url: string, every = 0) {
  const [result, setResult] = useState<{ url: string; data: T }>()
  const [error, setError] = useState<string>()
  const [tick, setTick] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const timer = setTimeout(() => { controller.abort(); setError("The request timed out, retrying") }, 15000)


    
    const load = async () => {
      try {
        const { data } = await api.get<T>(url, { signal: controller.signal })
        setResult({ url, data })
        setError(undefined)
      } catch (err) {
        if (!axios.isCancel(err)) setError(firstError(errorOf(err)))
      } finally {
        clearTimeout(timer)
      }
    }
    void load()
    return () => { clearTimeout(timer); controller.abort() }
  }, [url, tick])
  useEffect(() => {
    if (!every) return
    const id = setInterval(() => { setTick((n) => n + 1) }, every)
    return () => { clearInterval(id) }
  }, [every])
  const data = result?.url === url ? result.data : undefined
  return { data, error, loading: !data && !error, reload: () => { setTick((n) => n + 1) } }
}
