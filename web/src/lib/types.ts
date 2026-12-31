export type Lang = 'en' | 'bn'
export type CropId = 'rice' | 'potato' | 'tomato' | 'maize' | 'brinjal' | 'chilli' | 'jute' | 'wheat' | 'mango'

export interface Said {
  en: string
  bn: string
}

export interface Entry {
  id: string
  crop: CropId
  name: Said
  cause: { name: string; kind: string }
  looks: Said[]
  do: Said[]
  weather: Said
  lookalikes: { id: string; tell: Said }[]
  source: { name: string; url: string; checked: string | null }
  art: string
}

export interface Opinion {
  by: 'model' | 'gemini'
  answer: string
  score: number
  others: string[]
  seen: string[]
}

export type Status =
  | 'agree'
  | 'healthy'
  | 'disagree'
  | 'one_opinion'
  | 'unsure'
  | 'not_leaf'
  | 'retake'
  | 'wrong_crop'

export interface Verdict {
  status: Status
  answer: string | null
  opinions: Opinion[]
  detail: string | null
  missing: string[]
}

export interface Day {
  date: string
  low: number
  high: number
  mean: number
  humidity: number
  wet_hours: number
  rain: number
}

export interface Risk {
  disease: string
  dates: string[]
  rule: string
  level: 'high' | 'watch' | 'low'
}

export interface Answer {
  state: 'answered' | 'passages' | 'not_covered'
  text: string | null
  passages: { ref: string; disease: string; kind: string }[]
}
