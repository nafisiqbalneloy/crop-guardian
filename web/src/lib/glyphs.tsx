import type { CropId } from './types'

/* Plain line glyphs, drawn for this app. One stroke weight, no fill, no brand marks.
   They are there to be recognised at a glance in sunlight, not admired. */

const S = {
  viewBox: '0 0 40 40',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 2,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
} as const

export const CROP_GLYPH: Record<CropId, JSX.Element> = {
  /* rice: a panicle bending over under the weight of the grain */
  rice: (
    <svg {...S} aria-hidden="true">
      <path d="M11 36c0-12 2-20 7-25" />
      <path d="M18 11c5-3 9-1 11 3-5 3-9 2-11-3ZM16 17c5-3 10-1 12 3-5 3-10 2-12-3ZM14 23c5-3 10-1 12 3-5 3-10 2-12-3Z" />
    </svg>
  ),
  potato: (
    <svg {...S} aria-hidden="true">
      <path d="M9 22c0-7 6-12 13-12s10 4 10 9-5 12-13 12S9 28 9 22Z" />
      <circle cx="17" cy="20" r="1.4" />
      <circle cx="24" cy="25" r="1.4" />
      <circle cx="25" cy="17" r="1.4" />
    </svg>
  ),
  tomato: (
    <svg {...S} aria-hidden="true">
      <circle cx="20" cy="24" r="11" />
      <path d="M20 13V9M20 13l-6-4M20 13l6-4M20 13l-7 1M20 13l7 1" />
    </svg>
  ),
  maize: (
    <svg {...S} aria-hidden="true">
      <path d="M20 35V13c0-3 2-6 5-7 0 10-2 14-5 17Z" />
      <path d="M20 31c-3-3-6-8-6-16 3 1 6 4 6 8" />
      <path d="M17 19h6M17 24h6M17 29h4" />
    </svg>
  ),
  /* brinjal: a fat upright body under a wide spiky calyx */
  brinjal: (
    <svg {...S} aria-hidden="true">
      <path d="M20 35c-6 0-10-5-10-11 0-6 4-10 10-10s10 4 10 10c0 6-4 11-10 11Z" />
      <path d="M13 14c3-2 11-2 14 0" />
      <path d="M20 14V7M20 12l-6-3M20 12l6-3" />
    </svg>
  ),
  /* chilli: a long slim pod, curved, tapering to a point */
  chilli: (
    <svg {...S} aria-hidden="true">
      <path d="M25 13c2 8-1 16-7 20-5 3-9 0-8-5 1-6 7-12 15-15Z" />
      <path d="M25 13l1-5M26 8c-2-2-5-2-7 0" />
    </svg>
  ),
  /* jute: one tall bare stem, broad leaves low down, a seed pod on top */
  jute: (
    <svg {...S} aria-hidden="true">
      <path d="M20 36V14" />
      <circle cx="20" cy="10" r="3.5" />
      <path d="M20 22c-4 0-8-2-10-6 5-1 9 1 10 6ZM20 29c4 0 8-2 10-6-5-1-9 1-10 6Z" />
    </svg>
  ),
  wheat: (
    <svg {...S} aria-hidden="true">
      <path d="M20 36V12" />
      <path d="M20 12c-3 1-5 4-5 7 3-1 5-4 5-7ZM20 12c3 1 5 4 5 7-3-1-5-4-5-7ZM20 21c-3 1-5 4-5 7 3-1 5-4 5-7ZM20 21c3 1 5 4 5 7-3-1-5-4-5-7Z" />
    </svg>
  ),
  /* mango: a lopsided fruit with its beak low on the left, on a short stem */
  mango: (
    <svg {...S} aria-hidden="true">
      <path d="M24 14c6 3 8 11 4 16-4 6-13 7-17 3-3-4-1-10 4-15 3-3 6-5 9-4Z" />
      <path d="M11 33c-2-1-3-3-3-5" />
      <path d="M24 14l2-5M26 9c-2-1-5-1-7 1" />
    </svg>
  ),
}

/* Marks a disease leaves, drawn as a flat panel at the head of a guide entry. */
export function DiseaseArt({ art }: { art: string }) {
  const leaf = <path d="M12 86C12 44 34 16 88 16c0 42-22 70-76 70Z" fill="#DDE3D7" stroke="#2E5A32" strokeWidth="2.5" />
  const stem = <path d="M13 86 84 20" stroke="#2E5A32" strokeWidth="2" />
  const marks: Record<string, JSX.Element> = {
    target: (
      <g fill="none" stroke="#7A4A17">
        {[
          [36, 58],
          [58, 42],
          [48, 70],
        ].map(([x, y], i) => (
          <g key={i} strokeWidth="2">
            <circle cx={x} cy={y} r="9" fill="#C8A878" />
            <circle cx={x} cy={y} r="5.5" />
            <circle cx={x} cy={y} r="2.5" />
          </g>
        ))}
      </g>
    ),
    wet: (
      <g fill="#3B4A33" opacity="0.85">
        <path d="M30 62c8-10 16-6 22-14s14-4 14 6-10 18-22 18-22-2-14-10Z" />
      </g>
    ),
    tiny: (
      <g>
        {Array.from({ length: 14 }, (_, i) => (
          <circle key={i} cx={26 + ((i * 17) % 52)} cy={34 + ((i * 29) % 46)} r="3.4" fill="#D9D3C0" stroke="#4B4733" strokeWidth="1.6" />
        ))}
      </g>
    ),
    halo: (
      <g>
        {[
          [38, 56],
          [60, 44],
          [50, 72],
        ].map(([x, y], i) => (
          <g key={i}>
            <circle cx={x} cy={y} r="9" fill="#E8D98A" />
            <circle cx={x} cy={y} r="4.5" fill="#55442B" />
          </g>
        ))}
      </g>
    ),
    patch: (
      <g>
        <path d="M30 58c6-14 20-16 28-8s2 22-10 22-22-4-18-14Z" fill="#DCCB6B" />
        <path d="M44 50c5-5 12-4 14 2" stroke="#6B6329" strokeWidth="2" fill="none" />
      </g>
    ),
    blast: (
      <g fill="#E4E0D2" stroke="#45331F" strokeWidth="2">
        {[
          [34, 62, -32],
          [56, 44, -32],
          [48, 74, -32],
        ].map(([x, y, r], i) => (
          <ellipse key={i} cx={x} cy={y} rx="12" ry="4.5" transform={`rotate(${r} ${x} ${y})`} />
        ))}
      </g>
    ),
    sesame: (
      <g fill="#C9A06A" stroke="#5A3E1E" strokeWidth="1.5">
        {Array.from({ length: 11 }, (_, i) => (
          <ellipse key={i} cx={28 + ((i * 19) % 50)} cy={36 + ((i * 23) % 44)} rx="4.5" ry="3" />
        ))}
      </g>
    ),
    edge: (
      <g>
        <path d="M12 86C12 44 34 16 88 16c0 10-1 19-4 26-18 9-40 26-58 44Z" fill="#D9CE8E" />
        <path d="M58 24c10-3 20-5 30-8" stroke="#8A6B21" strokeWidth="2.5" fill="none" />
      </g>
    ),
    orange: <g fill="#E0A63A" opacity="0.9"><path d="M12 86C12 44 34 16 88 16c0 42-22 70-76 70Z" /></g>,
    bands: (
      <g fill="#CFC199" stroke="#5E4E26" strokeWidth="2">
        <path d="M24 70c14-8 26-20 38-36 4 6 2 16-6 24s-22 16-32 12Z" />
      </g>
    ),
    wilt: (
      <g>
        <path d="M50 88V34" stroke="#3E5133" strokeWidth="3" fill="none" />
        <path d="M50 44c-14 2-22 12-22 22M50 56c14 2 20 12 20 22" stroke="#6E7A4E" strokeWidth="3" fill="none" />
      </g>
    ),
    curl: (
      <g fill="none" stroke="#3E5133" strokeWidth="2.5">
        <path d="M18 78c10-28 30-44 62-50-16 14-18 22-12 30s-2 20-20 22-32 2-30-2Z" fill="#D7DEC9" />
        <path d="M38 62c8-6 18-10 28-12" />
      </g>
    ),
    mosaic: (
      <g>
        <path d="M12 86C12 44 34 16 88 16c0 42-22 70-76 70Z" fill="#DDE3D7" />
        {[
          [30, 60],
          [48, 44],
          [40, 74],
          [62, 34],
          [56, 58],
        ].map(([x, y], i) => (
          <circle key={i} cx={x} cy={y} r={8 - (i % 3)} fill="#D7D98A" />
        ))}
      </g>
    ),
    dots: (
      <g fill="#C9BE6E">
        {Array.from({ length: 34 }, (_, i) => (
          <circle key={i} cx={22 + ((i * 13) % 58)} cy={30 + ((i * 31) % 52)} r="1.8" />
        ))}
      </g>
    ),
    small: (
      <g fill="#DDE3D7" stroke="#2E5A32" strokeWidth="2">
        <path d="M50 88V44" fill="none" />
        {[
          [36, 44],
          [64, 40],
          [50, 30],
          [40, 56],
          [62, 54],
        ].map(([x, y], i) => (
          <ellipse key={i} cx={x} cy={y} rx="9" ry="6" />
        ))}
      </g>
    ),
    stem: (
      <g>
        <path d="M50 92V12" stroke="#5B4428" strokeWidth="9" fill="none" />
        <path d="M50 40v26" stroke="#2A1D0E" strokeWidth="9" fill="none" />
      </g>
    ),
    cigar: (
      <g fill="#CBB98D" stroke="#5A4A24" strokeWidth="2">
        {[
          [24, 30],
          [38, 52],
          [20, 66],
        ].map(([x, y], i) => (
          <path key={i} d={`M${x} ${y} q22 -9 44 -2 q-22 9 -44 2Z`} />
        ))}
      </g>
    ),
    rect: (
      <g fill="#C3C3B0" stroke="#4E4E3C" strokeWidth="2">
        {[
          [22, 34],
          [34, 54],
          [26, 72],
        ].map(([x, y], i) => (
          <rect key={i} x={x} y={y} width="40" height="8" />
        ))}
      </g>
    ),
    rust: (
      <g fill="#B4601C">
        {Array.from({ length: 22 }, (_, i) => (
          <ellipse key={i} cx={22 + ((i * 17) % 58)} cy={28 + ((i * 27) % 56)} rx="3.6" ry="2.4" />
        ))}
      </g>
    ),
    bleach: (
      <g>
        <path d="M50 92V40" stroke="#6E7A4E" strokeWidth="4" fill="none" />
        <path d="M50 40c-9-4-12-14-10-26 9 4 12 14 10 26ZM50 40c9-4 12-14 10-26-9 4-12 14-10 26Z" fill="#F0EEE2" stroke="#9A9684" strokeWidth="2" />
        <path d="M44 40h12" stroke="#4A4436" strokeWidth="4" />
      </g>
    ),
    sunken: (
      <g fill="#8E4A2E" stroke="#4A2311" strokeWidth="2">
        <circle cx="46" cy="56" r="16" fill="#C96A3C" />
        <circle cx="46" cy="56" r="10" fill="none" />
        <circle cx="46" cy="56" r="5" fill="none" />
      </g>
    ),
    black: (
      <g fill="#241A12">
        {[
          [34, 58, 10],
          [56, 42, 8],
          [48, 72, 7],
        ].map(([x, y, r], i) => (
          <circle key={i} cx={x} cy={y} r={r} />
        ))}
      </g>
    ),
    powder: (
      <g fill="#FFFFFF" opacity="0.92">
        {Array.from({ length: 30 }, (_, i) => (
          <circle key={i} cx={22 + ((i * 19) % 58)} cy={28 + ((i * 23) % 56)} r={2 + (i % 3)} />
        ))}
      </g>
    ),
    spots: (
      <g fill="#A8762F">
        {[
          [36, 58],
          [58, 42],
          [48, 72],
        ].map(([x, y], i) => (
          <circle key={i} cx={x} cy={y} r="7" />
        ))}
      </g>
    ),
  }
  const flat = art === 'wilt' || art === 'stem' || art === 'bleach' || art === 'small' || art === 'sunken'
  return (
    <svg viewBox="0 0 100 100" width="100%" height="100%" aria-hidden="true" style={{ display: 'block' }}>
      {!flat && leaf}
      {marks[art] ?? marks.spots}
      {!flat && stem}
    </svg>
  )
}

/* The mark: a leaf is the shape two circles make where they overlap, which is
   also what this app is. The app bar uses the version without the circles,
   because at 26px two hairlines are just noise. */
export const MARK = (
  <svg viewBox="0 0 100 100" width="26" height="26" className="bar__mark" aria-hidden="true">
    <defs><clipPath id="cg-mark"><path d="M 30.67 23.20 A 33.60 33.60 0 0 1 69.33 72.69 A 33.60 33.60 0 0 1 30.67 23.20 Z"/></clipPath></defs>
    <path d="M 30.67 23.20 A 33.60 33.60 0 0 1 69.33 72.69 A 33.60 33.60 0 0 1 30.67 23.20 Z" fill="#2e5a32"/>
    <g clip-path="url(#cg-mark)" fill="none" stroke="#f3f2ec" stroke-width="2.3" stroke-linecap="round"><path d="M 33.37 26.66 L 67.40 70.21"/><path d="M 41.49 37.05 Q 36.68 39.02 28.83 40.18"/><path d="M 41.49 37.05 Q 44.56 32.86 47.59 25.52"/><path d="M 50.77 48.93 Q 44.52 52.03 34.66 54.74"/><path d="M 50.77 48.93 Q 55.29 43.61 60.31 34.71"/><path d="M 60.05 60.81 Q 54.80 63.12 46.33 64.76"/><path d="M 60.05 60.81 Q 63.57 56.27 67.20 48.45"/></g>
    <circle cx="39.31" cy="48.33" r="5.85" fill="#e39b0c"/>
  </svg>
)
