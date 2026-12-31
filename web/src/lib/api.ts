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

/* An id this browser keeps for itself, so the server can count one person's
   photos without counting by address. Mobile operators here put thousands of
   subscribers behind one address; counting by that would let a few people use
   up everyone else's share. It is a random number and nothing else — not a
   login, not tied to a person, and clearing site data makes a new one. */
const VISITOR = 'cg.visitor'

function visitor(): string {
  try {
    const kept = localStorage.getItem(VISITOR)
    if (kept) return kept
    const made = crypto.randomUUID().replace(/-/g, '')
    localStorage.setItem(VISITOR, made)
    return made
  } catch {
    return '' // private mode, or storage is full: the server falls back to the address
  }
}

const mine = (): HeadersInit => {
  const id = visitor()
  return id ? { 'x-cg-visitor': id } : {}
}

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
  return send<Verdict>('/api/look', { method: 'POST', body: form, signal, headers: mine() })
}

export const weather = (crop: CropId, lat: number, lon: number) =>
  send<{ days: Day[]; risks: Risk[] }>(`/api/weather?crop=${crop}&lat=${lat}&lon=${lon}`)

export const ask = (question: string, lang: Lang, crop: CropId | null) =>
  send<Answer>('/api/ask', {
    method: 'POST',
    headers: { 'content-type': 'application/json', ...mine() },
    body: JSON.stringify({ question, lang, crop }),
  })
