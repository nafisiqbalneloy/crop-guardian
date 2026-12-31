import raw from '../../../guide/diseases.json'
import type { CropId, Entry } from './types'

export const GUIDE = raw as Entry[]
export const byId = new Map(GUIDE.map((e) => [e.id, e]))
export const forCrop = (crop: CropId) => GUIDE.filter((e) => e.crop === crop)

/** Crops the leaf model was trained on get two independent opinions. */
export const PAIRED: CropId[] = ['potato', 'tomato', 'maize']

export const CROPS: CropId[] = ['rice', 'potato', 'tomato', 'maize', 'brinjal', 'chilli', 'jute', 'wheat', 'mango']
