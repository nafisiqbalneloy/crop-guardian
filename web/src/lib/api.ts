import type { Answer, CropId, Day, Lang, Risk, Verdict } from './types'

export class ApiError extends Error {
  constructor(
    readonly code: string,
    readonly status = 0,
  ) {
    super(code)
  }
}

const BASE = import.meta.env.VITE_API_BASE ?? ''

async function send<T>(path: string, init?: RequestInit): Promise<T> {
  let r: Response
  try {
    r = await fetch(BASE + path, init)
  } catch {
    throw new ApiError('offline')
  }
  if (!r.ok) {
    const body = (await r.json().catch(() => null)) as { error?: string } | null
    throw new ApiError(body?.error ?? `http_${r.status}`, r.status)
  }
  return (await r.json()) as T
}

export const look = (photo: File, crop: CropId, lang: Lang, signal?: AbortSignal) => {
  const form = new FormData()
  form.append('photo', photo)
  form.append('crop', crop)
  form.append('lang', lang)
  return send<Verdict>('/api/look', { method: 'POST', body: form, signal })
}

export const weather = (crop: CropId, lat: number, lon: number) =>
  send<{ days: Day[]; risks: Risk[] }>(`/api/weather?crop=${crop}&lat=${lat}&lon=${lon}`)

export const ask = (question: string, lang: Lang, crop: CropId | null) =>
  send<Answer>('/api/ask', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ question, lang, crop }),
  })
