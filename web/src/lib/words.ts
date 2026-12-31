import type { CropId, Lang } from './types'

/** Every word the farmer reads, in both languages. Disease names live in the guide. */
const WORDS = {
  app: ['Crop Guardian', 'ক্রপ গার্ডিয়ান'],
  tagline: ['Photograph a sick leaf. Get a careful answer.', 'অসুস্থ পাতার ছবি তুলুন। যত্ন নিয়ে উত্তর পান।'],
  back: ['Back', 'ফিরে যান'],
  check: ['Check a plant', 'গাছ দেখান'],
  guide: ['Diseases', 'রোগ'],
  field: ['My field', 'আমার জমি'],
  ask: ['Ask', 'প্রশ্ন'],

  step1: ['Which crop?', 'কোন ফসল?'],
  step2: ['Photograph one leaf', 'একটি পাতার ছবি তুলুন'],
  step3: ['Send it', 'পাঠান'],
  twoChecks: ['two checks', 'দুই পরীক্ষা'],
  photoHow: [
    'Fill the frame with one leaf, in daylight, with the marks showing.',
    'দিনের আলোয় একটি পাতা পুরো ফ্রেমে নিন, যেন দাগগুলো দেখা যায়।',
  ],
  take: ['Take a photo', 'ছবি তুলুন'],
  choose: ['Choose a photo', 'ছবি বাছুন'],
  again: ['Another photo', 'অন্য ছবি'],
  send: ['Check this leaf', 'এই পাতা দেখান'],
  pickCrop: ['Choose the crop first', 'আগে ফসল বাছুন'],
  pickPhoto: ['Add a photo', 'একটি ছবি দিন'],
  working: ['Looking at your leaf', 'আপনার পাতা দেখা হচ্ছে'],
  // The question box has no leaf in it, so it does not borrow the line above.
  searching: ['Looking for an answer', 'উত্তর খোঁজা হচ্ছে'],
  tellApart: ['How to tell them apart', 'কোনটা, বুঝবেন যেভাবে'],
  footWhat: [
    'Two checks look at your photo on their own. You see what each one said — and when they do not agree, you see that too.',
    'দুটি পরীক্ষা আলাদাভাবে আপনার ছবিটি দেখে। কে কী বলল, দুটোই আপনি দেখবেন — আর একমত না হলে সেটাও বলা হবে।',
  ],
  footNoDose: [
    'No pesticide or dose is named here. Ask your upazila agriculture officer before spraying anything.',
    'এখানে কোনো ওষুধ বা মাত্রা বলা হয় না। কিছু স্প্রে করার আগে উপজেলা কৃষি কর্মকর্তার পরামর্শ নিন।',
  ],
  footBy: ['Made by Nafis Iqbal Neloy', 'বানিয়েছেন নাফিস ইকবাল নিলয়'],
  footCode: ['Source code', 'সোর্স কোড'],
  goLook: ['Look at the leaf again for this one sign.', 'এই একটা জিনিস দেখতে আবার পাতাটা দেখুন।'],
  // Nor does the weather page: no leaf there either.
  fetchingWeather: ['Getting the forecast', 'আবহাওয়ার খবর আনা হচ্ছে'],
  wait: ['This takes a few seconds.', 'কয়েক সেকেন্ড সময় লাগবে।'],
  cancel: ['Cancel', 'বাতিল'],

  // verdict
  agree: ['Both checks agree', 'দুই পরীক্ষাই একমত'],
  agreeOne: ['One check, so look again yourself', 'একটি পরীক্ষা, তাই নিজেও মিলিয়ে দেখুন'],
  healthy: ['This leaf looks healthy', 'পাতাটি সুস্থ মনে হচ্ছে'],
  healthyBody: [
    'No signs of disease in this photo. Keep watching the plant.',
    'এই ছবিতে রোগের লক্ষণ নেই। গাছটি নজরে রাখুন।',
  ],
  disagree: ['The two checks do not agree', 'দুই পরীক্ষা একমত নয়'],
  disagreeBody: [
    'Both answers are below. Compare them with your leaf, and ask your agriculture officer.',
    'দুটো উত্তরই নিচে আছে। আপনার পাতার সঙ্গে মিলিয়ে দেখুন, আর কৃষি কর্মকর্তাকে জিজ্ঞেস করুন।',
  ],
  unsure: ['We could not tell', 'আমরা বুঝতে পারিনি'],
  unsureBody: [
    'Nothing here matched well enough to name. Try a closer photo in daylight, or show the leaf to your agriculture officer.',
    'নাম বলার মতো যথেষ্ট কিছু মেলেনি। দিনের আলোয় আরও কাছ থেকে ছবি তুলুন, বা কৃষি কর্মকর্তাকে পাতাটি দেখান।',
  ],
  notLeaf: ['No crop leaf in this photo', 'এই ছবিতে ফসলের পাতা নেই'],
  notLeafBody: ['Photograph one leaf of the plant, filling the frame.', 'গাছের একটি পাতা পুরো ফ্রেমে নিয়ে ছবি তুলুন।'],
  retake: ['Please take the photo again', 'আবার ছবি তুলুন'],
  dark: ['It is too dark. Try again in daylight.', 'ছবিটি বেশি অন্ধকার। দিনের আলোয় আবার তুলুন।'],
  blurry: ['It is blurred. Hold still and try again.', 'ছবিটি ঝাপসা। হাত স্থির রেখে আবার তুলুন।'],
  far: ['The leaf is too far away. Come closer.', 'পাতাটি অনেক দূরে। কাছে এসে তুলুন।'],
  wrongCrop: ['That does not look like the crop you chose', 'আপনি যে ফসল বাছলেন, এটি সেটি মনে হচ্ছে না'],
  wrongCropBody: [
    'Check your choice, or photograph the crop you picked.',
    'আপনার বাছাই মিলিয়ে দেখুন, বা বাছাই করা ফসলেরই ছবি তুলুন।',
  ],
  looksLike: ['It looks like', 'এটি মনে হচ্ছে'],
  changeCrop: ['Change the crop', 'ফসল বদলান'],

  modelSaid: ['Leaf model', 'পাতার মডেল'],
  geminiSaid: ['Gemini', 'জেমিনাই'],
  couldNot: ['could not say', 'বলতে পারেনি'],
  saw: ['It saw', 'যা দেখা গেছে'],
  mightAlso: ['Might also be', 'এটিও হতে পারে'],
  geminiOff: ['The second check is not running right now.', 'দ্বিতীয় পরীক্ষাটি এখন চলছে না।'],
  modelOff: ['The leaf model does not cover this crop yet.', 'পাতার মডেল এখনো এই ফসলটি শেখেনি।'],

  // guide entry
  marks: ['What it looks like', 'যেভাবে দেখায়'],
  todo: ['What to do now', 'এখন কী করবেন'],
  whenWx: ['When it spreads', 'কখন ছড়ায়'],
  mixup: ['Easy to mix up with', 'যার সঙ্গে গুলিয়ে যায়'],
  cause: ['Caused by', 'কারণ'],
  from: ['From', 'তথ্যসূত্র'],
  checkedOn: ['Source opened and checked on', 'সূত্র খুলে মিলিয়ে দেখা হয়েছে'],
  notChecked: ['Written from this source. Not yet re-checked against a Bangladesh source.', 'এই সূত্র থেকে লেখা। বাংলাদেশি সূত্রে এখনো মিলিয়ে দেখা হয়নি।'],
  noMedicine: [
    'No medicine or dose is given here. Ask your local agriculture officer before spraying anything.',
    'এখানে কোনো ওষুধ বা মাত্রা দেওয়া হয়নি। কিছু স্প্রে করার আগে স্থানীয় কৃষি কর্মকর্তার পরামর্শ নিন।',
  ],
  readMore: ['Read about this disease', 'এই রোগ সম্পর্কে পড়ুন'],

  // weather
  whereField: ['Where is your field?', 'আপনার জমি কোথায়?'],
  useGps: ['Use my location', 'আমার অবস্থান নিন'],
  orPick: ['or choose a district', 'অথবা জেলা বাছুন'],
  weatherFor: ['Weather helps these diseases', 'আবহাওয়া যেসব রোগকে সাহায্য করছে'],
  wxNote: [
    'Weather only says conditions are right. It does not mean your plants are sick.',
    'আবহাওয়া শুধু বলে পরিবেশ অনুকূল। এর মানে এই নয় যে আপনার গাছ আক্রান্ত।',
  ],
  high: ['High', 'বেশি'],
  watch: ['Watch', 'নজর রাখুন'],
  low: ['Low', 'কম'],
  wetHours: ['hours of wet leaves', 'ঘণ্টা পাতা ভেজা'],
  next7: ['The next days', 'আগামী কয়েক দিন'],
  byRule: ['Rule', 'নিয়ম'],

  // ask
  askTitle: ['Ask about a crop disease', 'ফসলের রোগ নিয়ে প্রশ্ন করুন'],
  askField: ['Your question', 'আপনার প্রশ্ন'],
  askHow: [
    'Answers come only from the disease guide in this app.',
    'উত্তর শুধু এই অ্যাপের রোগের তালিকা থেকেই আসে।',
  ],
  askPlaceholder: ['For example: how do I stop late blight?', 'যেমন: নাবি ধসা কীভাবে ঠেকাব?'],
  askGo: ['Ask', 'জিজ্ঞেস করুন'],
  anyCrop: ['Any crop', 'যেকোনো ফসল'],
  notCovered: [
    'The guide does not cover that. Try naming a crop and what you see on the leaf.',
    'এই প্রশ্নটি তালিকায় নেই। ফসলের নাম আর পাতায় যা দেখছেন তা লিখে দেখুন।',
  ],
  fromGuide: ['Read it in the guide', 'তালিকায় পড়ুন'],

  // errors
  offline: ['No connection. Check your internet and try again.', 'সংযোগ নেই। ইন্টারনেট দেখে আবার চেষ্টা করুন।'],
  tooBig: ['That photo is too large. Take one with the camera instead.', 'ছবিটি অনেক বড়। ক্যামেরা দিয়ে তুলুন।'],
  notPhoto: ['That file is not a photo.', 'ফাইলটি ছবি নয়।'],
  tooSmall: ['That photo is too small to read.', 'ছবিটি এত ছোট যে পড়া যাচ্ছে না।'],
  tooMany: ['Too many checks just now. Wait a few minutes.', 'একটু বেশি পরীক্ষা হয়েছে। কয়েক মিনিট পর চেষ্টা করুন।'],
  wxDown: ['Weather is not available right now.', 'আবহাওয়ার তথ্য এখন পাওয়া যাচ্ছে না।'],
  wentWrong: ['Something went wrong. Try again.', 'কিছু একটা ভুল হয়েছে। আবার চেষ্টা করুন।'],
  noGps: ['Your phone did not share a location.', 'আপনার ফোন অবস্থান জানায়নি।'],
  outside: ['That place is outside Bangladesh.', 'জায়গাটি বাংলাদেশের বাইরে।'],
} as const

export type Key = keyof typeof WORDS

export const CROP_NAME: Record<CropId, [string, string]> = {
  rice: ['Rice', 'ধান'],
  potato: ['Potato', 'আলু'],
  tomato: ['Tomato', 'টমেটো'],
  maize: ['Maize', 'ভুট্টা'],
  brinjal: ['Brinjal', 'বেগুন'],
  chilli: ['Chilli', 'মরিচ'],
  jute: ['Jute', 'পাট'],
  wheat: ['Wheat', 'গম'],
  mango: ['Mango', 'আম'],
}

export const DISTRICTS: { en: string; bn: string; lat: number; lon: number }[] = [
  { en: 'Dhaka', bn: 'ঢাকা', lat: 23.81, lon: 90.41 },
  { en: 'Tangail', bn: 'টাঙ্গাইল', lat: 24.25, lon: 89.92 },
  { en: 'Mymensingh', bn: 'ময়মনসিংহ', lat: 24.75, lon: 90.41 },
  { en: 'Rangpur', bn: 'রংপুর', lat: 25.75, lon: 89.25 },
  { en: 'Dinajpur', bn: 'দিনাজপুর', lat: 25.63, lon: 88.64 },
  { en: 'Bogura', bn: 'বগুড়া', lat: 24.85, lon: 89.37 },
  { en: 'Rajshahi', bn: 'রাজশাহী', lat: 24.37, lon: 88.6 },
  { en: 'Jashore', bn: 'যশোর', lat: 23.17, lon: 89.21 },
  { en: 'Kushtia', bn: 'কুষ্টিয়া', lat: 23.9, lon: 89.12 },
  { en: 'Khulna', bn: 'খুলনা', lat: 22.82, lon: 89.55 },
  { en: 'Barishal', bn: 'বরিশাল', lat: 22.7, lon: 90.37 },
  { en: 'Cumilla', bn: 'কুমিল্লা', lat: 23.46, lon: 91.18 },
  { en: 'Chattogram', bn: 'চট্টগ্রাম', lat: 22.36, lon: 91.78 },
  { en: 'Sylhet', bn: 'সিলেট', lat: 24.9, lon: 91.87 },
]

export const pick = (key: Key, lang: Lang): string => WORDS[key][lang === 'bn' ? 1 : 0]
export const cropName = (crop: CropId, lang: Lang): string => CROP_NAME[crop][lang === 'bn' ? 1 : 0]

/** Bangla digits, so numbers match the script around them. */
const BN = '০১২৩৪৫৬৭৮৯'
export const num = (n: number | string, lang: Lang): string =>
  lang === 'bn' ? String(n).replace(/[0-9]/g, (d) => BN[+d] as string) : String(n)

/* Each weather rule is named after where its numbers come from, so a farmer
   or an extension officer can go and check them. */
export const RULE_NAME: Record<string, { en: string; bn: string }> = {
  hutton: { en: 'Hutton criteria', bn: 'হাটন মানদণ্ড' },
  ais: { en: 'Agricultural Information Service, Bangladesh', bn: 'কৃষি তথ্য সার্ভিস, বাংলাদেশ' },
  yoshino: { en: 'Yoshino, rice blast research', bn: 'ইয়োশিনো, ধান ব্লাস্ট গবেষণা' },
  bamis: { en: 'BAMIS, Bangladesh', bn: 'বামিস, বাংলাদেশ' },
  unl: { en: 'University of Nebraska-Lincoln', bn: 'ইউনিভার্সিটি অব নেব্রাস্কা-লিংকন' },
  nhb: { en: 'National Horticulture Board, India', bn: 'ন্যাশনাল হর্টিকালচার বোর্ড, ভারত' },
  literature: { en: 'published wheat blast studies', bn: 'প্রকাশিত গম ব্লাস্ট গবেষণা' },
}

export const ruleName = (id: string, lang: Lang) => RULE_NAME[id]?.[lang] ?? id
