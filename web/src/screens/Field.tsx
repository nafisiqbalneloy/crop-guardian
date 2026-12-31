import { useCallback, useEffect, useState } from 'react'
import { ApiError, weather } from '../lib/api'
import { byId } from '../lib/guide'
import { CROP_GLYPH } from '../lib/glyphs'
import { cropName, DISTRICTS, num, pick , ruleName } from '../lib/words'
import { CROPS } from '../lib/guide'
import type { CropId, Day, Lang, Risk } from '../lib/types'

const SPOT = 'cg.spot'
const inBD = (lat: number, lon: number) => lat >= 20.3 && lat <= 26.8 && lon >= 87.9 && lon <= 92.8

interface Spot {
  lat: number
  lon: number
  name: string
}

function load(): Spot | null {
  try {
    const raw = localStorage.getItem(SPOT)
    const s = raw ? (JSON.parse(raw) as Spot) : null
    return s && inBD(s.lat, s.lon) ? s : null
  } catch {
    return null
  }
}

export default function Field({ lang, crop, setCrop, onOpen }: { lang: Lang; crop: CropId | null; setCrop: (c: CropId) => void; onOpen: (id: string) => void }) {
  const t = (k: Parameters<typeof pick>[0]) => pick(k, lang)
  const [spot, setSpot] = useState<Spot | null>(load)
  const [days, setDays] = useState<Day[] | null>(null)
  const [risks, setRisks] = useState<Risk[]>([])
  const [problem, setProblem] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const save = useCallback((s: Spot) => {
    setSpot(s)
    try {
      localStorage.setItem(SPOT, JSON.stringify(s))
    } catch {
      /* private mode: the app still works, it just forgets */
    }
  }, [])

  useEffect(() => {
    if (!spot || !crop) return
    let gone = false
    setBusy(true)
    setProblem(null)
    weather(crop, spot.lat, spot.lon)
      .then((r) => {
        if (gone) return
        setDays(r.days)
        setRisks(r.risks)
      })
      .catch((e) => {
        if (gone) return
        setDays(null)
        setProblem(e instanceof ApiError && e.code === 'offline' ? t('offline') : t('wxDown'))
      })
      .finally(() => !gone && setBusy(false))
    return () => {
      gone = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [spot?.lat, spot?.lon, crop, lang])

  function gps() {
    setProblem(null)
    if (!navigator.geolocation) return setProblem(t('noGps'))
    navigator.geolocation.getCurrentPosition(
      (p) => {
        const { latitude: lat, longitude: lon } = p.coords
        if (!inBD(lat, lon)) return setProblem(t('outside'))
        save({ lat: +lat.toFixed(3), lon: +lon.toFixed(3), name: `${lat.toFixed(2)}, ${lon.toFixed(2)}` })
      },
      () => setProblem(t('noGps')),
      { timeout: 10000, maximumAge: 600000 },
    )
  }

  const level = (l: Risk['level']) => (l === 'high' ? t('high') : l === 'watch' ? t('watch') : t('low'))
  const sorted = [...risks].sort((a, b) => ['high', 'watch', 'low'].indexOf(a.level) - ['high', 'watch', 'low'].indexOf(b.level))

  return (
    <>
      <div className="band">
        <h1 className="big">{t('field')}</h1>
      </div>

      <section className="pad stack">
        <p className="kicker">{t('whereField')}</p>
        {spot && <p className="mid">{spot.name}</p>}
        <button className="btn btn--plain" onClick={gps}>
          {t('useGps')}
        </button>
        <p className="sub small">{t('orPick')}</p>
        <div className="row">
          {DISTRICTS.map((d) => (
            <button
              key={d.en}
              className="chip"
              aria-pressed={spot?.name === d[lang]}
              onClick={() => save({ lat: d.lat, lon: d.lon, name: d[lang] })}
            >
              {d[lang]}
            </button>
          ))}
        </div>
      </section>

      <section aria-label={t('step1')}>
        <div className="crops">
          {CROPS.map((c) => (
            <button key={c} className="crop" aria-pressed={crop === c} onClick={() => setCrop(c)}>
              {CROP_GLYPH[c]}
              <span>{cropName(c, lang)}</span>
            </button>
          ))}
        </div>
      </section>

      {problem && (
        <p role="alert" className="pad note">
          {problem}
        </p>
      )}

      {busy && <p className="pad sub">{t('fetchingWeather')}</p>}

      {days && crop && (
        <>
          <section className="pad">
            <p className="kicker">{t('weatherFor')}</p>
            {sorted.length === 0 && <p className="sub" style={{ marginTop: 8 }}>—</p>}
            <ul style={{ marginTop: 6 }}>
              {sorted.map((r) => (
                <li key={r.disease} className={`risk risk--${r.level}`}>
                  <span className="risk__tag">{level(r.level)}</span>
                  <span style={{ color: 'var(--ink)' }}>
                    <button
                      onClick={() => onOpen(r.disease)}
                      style={{ background: 'none', border: 0, padding: 0, fontWeight: 700, textDecoration: 'underline', textAlign: 'start' }}
                    >
                      {byId.get(r.disease)?.name[lang] ?? r.disease}
                    </button>
                    {r.dates.length > 0 && (
                      <span className="sub small" style={{ display: 'block' }}>
                        {num(r.dates.length, lang)} {lang === 'bn' ? 'দিন' : r.dates.length === 1 ? 'day' : 'days'} · {t('byRule')}: {ruleName(r.rule, lang)}
                      </span>
                    )}
                  </span>
                </li>
              ))}
            </ul>
            <p className="note small" style={{ marginTop: 14 }}>
              {t('wxNote')}
            </p>
          </section>

          <section className="pad" style={{ paddingTop: 0 }}>
            <p className="kicker">{t('next7')}</p>
            <div className="days" style={{ marginTop: 8 }}>
              {days.map((d) => (
                <div key={d.date} className="day">
                  <div className="small sub">{num(d.date.slice(8), lang)}/{num(d.date.slice(5, 7), lang)}</div>
                  <div className="day__t">{num(Math.round(d.mean), lang)}°</div>
                  <div className="small sub">{num(Math.round(d.humidity), lang)}%</div>
                  <div className="day__wet" title={`${num(d.wet_hours, lang)} ${t('wetHours')}`}>
                    <i style={{ width: `${Math.round((d.wet_hours / 24) * 100)}%` }} />
                  </div>
                </div>
              ))}
            </div>
            <p className="sub small" style={{ marginTop: 8 }}>
              {lang === 'bn' ? 'সবুজ দাগ = ' : 'Green bar = '}
              {t('wetHours')}
            </p>
          </section>
        </>
      )}
    </>
  )
}
