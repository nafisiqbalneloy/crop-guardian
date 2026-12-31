/* A fake backend, for showing the app without running a server.
 *
 * This file is only reachable when VITE_DEMO is set at build time. A normal
 * build never imports it, so nothing here can be served to a farmer by
 * accident. It exists so the interface can be clicked through on its own.
 *
 * Every answer below is canned. The point is to show the screens, not to
 * diagnose anything: each photo you send walks to the next verdict, so you
 * can see agree, disagree, unsure, healthy and one-opinion in turn.
 */
import { CROPS, forCrop } from './guide'
import { PAIRED } from './guide'
import type { CropId } from './types'

const SEEN: Record<string, { en: string[]; bn: string[] }> = {
  spots: {
    en: ['Round brown spots with rings inside', 'Lower leaves are worst'],
    bn: ['গোল বাদামি দাগ, ভেতরে চাকার মতো রেখা', 'নিচের পাতাগুলোই বেশি নষ্ট'],
  },
  wet: {
    en: ['Dark wet patches with no clear edge', 'White fuzz under the leaf'],
    bn: ['কালচে ভেজা দাগ, ধার স্পষ্ট নয়', 'পাতার নিচে সাদা ছাতা'],
  },
  fine: {
    en: ['Even green colour', 'No spots, holes or curling'],
    bn: ['সমান সবুজ রং', 'দাগ, ফুটো বা কোঁকড়ানো নেই'],
  },
  vague: {
    en: ['Some brown near the leaf edge', 'The photo is a little soft'],
    bn: ['পাতার কিনারায় কিছু বাদামি ভাব', 'ছবিটা একটু ঘোলা'],
  },
}

let turn = 0

function verdict(crop: CropId, lang: 'en' | 'bn') {
  const ids = forCrop(crop).map((e) => e.id)
  const a = ids[0] ?? 'unknown'
  const b = ids[1] ?? a
  const two = PAIRED.includes(crop)
  const say = (k: keyof typeof SEEN) => SEEN[k]![lang]

  // One opinion only, for the six crops the leaf model does not cover. Walks
  // through that crop's diseases photo by photo; it always named the first
  // one before, so every rice leaf in the demo came back as blast.
  if (!two) {
    const pick = ids[turn++ % ids.length] ?? a
    const next = ids.find((x) => x !== pick) ?? pick
    return {
      status: 'one_opinion', answer: pick, detail: null, missing: ['model'],
      opinions: [{ by: 'gemini', answer: pick, score: 0.74, others: [next], seen: say('spots') }],
    }
  }

  const step = turn++ % 4
  if (step === 0) {
    return {
      status: 'agree', answer: a, detail: null, missing: [],
      opinions: [
        { by: 'model', answer: a, score: 0.84, others: [], seen: [] },
        { by: 'gemini', answer: a, score: 0.79, others: [b], seen: say('wet') },
      ],
    }
  }
  if (step === 1) {
    return {
      status: 'disagree', answer: null, detail: null, missing: [],
      opinions: [
        { by: 'model', answer: a, score: 0.61, others: [b], seen: [] },
        { by: 'gemini', answer: b, score: 0.68, others: [], seen: say('spots') },
      ],
    }
  }
  if (step === 2) {
    return {
      status: 'unsure', answer: null, detail: null, missing: [],
      opinions: [
        { by: 'model', answer: 'unknown', score: 0.33, others: [a, b], seen: [] },
        { by: 'gemini', answer: 'unknown', score: 0, others: [], seen: say('vague') },
      ],
    }
  }
  return {
    status: 'healthy', answer: 'healthy', detail: null, missing: [],
    opinions: [
      { by: 'model', answer: 'healthy', score: 0.9, others: [], seen: [] },
      { by: 'gemini', answer: 'healthy', score: 0.86, others: [], seen: say('fine') },
    ],
  }
}

function days() {
  const out = []
  const t0 = new Date()
  for (let i = 0; i < 8; i++) {
    const d = new Date(t0.getTime() + i * 86400000)
    out.push({
      date: d.toISOString().slice(0, 10),
      low: 13 + (i % 4), high: 25 + (i % 5), mean: 18 + (i % 5),
      humidity: 76 + ((i * 5) % 18),
      wet_hours: [11, 14, 8, 15, 5, 12, 4, 9][i]!,
      rain: [0, 3.1, 0, 7.4, 0, 1.6, 0, 0][i]!,
    })
  }
  return out
}

export function fakeBackend(): void {
  const real = window.fetch.bind(window)
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
    if (!url.includes('/api/')) return real(input, init)
    await new Promise((r) => setTimeout(r, 700)) // so the waiting state is visible
    const json = (body: unknown) =>
      new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } })

    if (url.includes('/api/look')) {
      const form = init?.body as FormData
      const crop = (form?.get('crop') as CropId) ?? 'potato'
      const lang = (form?.get('lang') as 'en' | 'bn') ?? 'en'
      return json(verdict(CROPS.includes(crop) ? crop : 'potato', lang))
    }
    if (url.includes('/api/weather')) {
      const crop = (new URL(url, location.href).searchParams.get('crop') ?? 'potato') as CropId
      const ids = forCrop(crop).map((e) => e.id)
      return json({
        days: days(),
        risks: ids.slice(0, 2).map((id, i) => ({
          disease: id, rule: i ? 'ais' : 'hutton',
          dates: i ? ['a'] : ['a', 'b', 'c'], level: i ? 'watch' : 'high',
        })),
      })
    }
    if (url.includes('/api/ask')) {
      const sent = JSON.parse(String(init?.body ?? '{}')) as { crop?: CropId; lang?: 'en' | 'bn' }
      const id = forCrop(sent.crop ?? 'potato')[0]?.id
      if (!id) return json({ state: 'not_covered', text: null, passages: [] })
      return json({ state: 'passages', text: null, passages: [
        { ref: `${id}/looks`, disease: id, kind: 'looks' },
        { ref: `${id}/do`, disease: id, kind: 'do' },
      ] })
    }
    return json({ error: 'not_found' })
  }
}
