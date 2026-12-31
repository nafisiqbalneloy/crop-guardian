import { useEffect, useRef, useState } from 'react'
import { ApiError, look } from '../lib/api'
import { CROPS, PAIRED } from '../lib/guide'
import { CROP_GLYPH } from '../lib/glyphs'
import { cropName, pick } from '../lib/words'
import { shrink } from '../lib/shrink'
import type { CropId, Lang, Verdict } from '../lib/types'

const MAX = 4 * 1024 * 1024

interface Props {
  lang: Lang
  crop: CropId | null
  setCrop: (c: CropId) => void
  onVerdict: (v: Verdict, photo: File) => void
}

export default function Check({ lang, crop, setCrop, onVerdict }: Props) {
  const t = (k: Parameters<typeof pick>[0]) => pick(k, lang)
  const [file, setFile] = useState<File | null>(null)
  const [shot, setShot] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const camera = useRef<HTMLInputElement>(null)
  const album = useRef<HTMLInputElement>(null)
  const stop = useRef<AbortController | null>(null)

  useEffect(() => {
    if (!file) return setShot(null)
    const url = URL.createObjectURL(file)
    setShot(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  async function take(f: File | undefined | null) {
    if (!f) return
    if (!f.type.startsWith('image/')) return setProblem(t('notPhoto'))
    setProblem(null)
    // A camera photo is usually far bigger than the server takes, and far
    // bigger than a field connection can carry. Shrink it here, not there.
    const small = await shrink(f)
    if (small.size > MAX) return setProblem(t('tooBig'))
    setFile(small)
  }

  async function send() {
    if (!crop || !file || busy) return
    setBusy(true)
    setProblem(null)
    const control = new AbortController()
    stop.current = control
    try {
      const verdict = await look(file, crop, lang, control.signal)
      onVerdict(verdict, file)
    } catch (e) {
      if (control.signal.aborted) return
      const code = e instanceof ApiError ? e.code : ''
      setProblem(
        code === 'offline'
          ? t('offline')
          : code === 'too_many'
            ? t('tooMany')
            : code === 'too_big'
              ? t('tooBig')
              : code === 'not_a_photo'
                ? t('notPhoto')
                : code === 'too_small'
                  ? t('tooSmall')
                  : t('wentWrong'),
      )
    } finally {
      setBusy(false)
    }
  }

  if (busy) {
    return (
      <div className="pad stack-lg" style={{ minHeight: '70dvh', display: 'grid', placeContent: 'center', justifyItems: 'center', textAlign: 'center' }}>
        <div className="spin" role="status" aria-live="polite" aria-label={t('working')} />
        <h1 className="big">{t('working')}</h1>
        <p className="sub">{t('wait')}</p>
        <button
          className="btn btn--plain btn--small"
          onClick={() => {
            stop.current?.abort()
            setBusy(false)
          }}
        >
          {t('cancel')}
        </button>
      </div>
    )
  }

  return (
    <>
      <div className="band band--ink">
        <h1 className="big">{t('tagline')}</h1>
      </div>

      <div className="check">
      <section aria-labelledby="s1">
        <div className="pad" style={{ paddingBottom: 10 }}>
          <div className="step" style={{ borderBottom: 0, padding: 0 }}>
            <span className="step__n">1</span>
            <h2 id="s1" className="mid">
              {t('step1')}
            </h2>
          </div>
        </div>
        <div className="crops" role="group" aria-labelledby="s1">
          {CROPS.map((c) => (
            <button key={c} type="button" className="crop" aria-pressed={crop === c} onClick={() => setCrop(c)}>
              {CROP_GLYPH[c]}
              <span>{cropName(c, lang)}</span>
              {PAIRED.includes(c) && <span className="crop__pair">{pick('twoChecks', lang)}</span>}
            </button>
          ))}
        </div>
      </section>

      <div className="check__right">
      <section aria-labelledby="s2" className="pad stack">
        <div className="step" style={{ borderBottom: 0, padding: 0 }}>
          <span className="step__n">2</span>
          <div>
            <h2 id="s2" className="mid">
              {t('step2')}
            </h2>
            <p className="sub small">{t('photoHow')}</p>
          </div>
        </div>

        <input
          ref={camera}
          type="file"
          accept="image/*"
          capture="environment"
          hidden
          onChange={(e) => {
            take(e.target.files?.[0])
            e.target.value = ''
          }}
        />
        <input
          ref={album}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          hidden
          onChange={(e) => {
            take(e.target.files?.[0])
            e.target.value = ''
          }}
        />

        {shot ? (
          <>
            <img className="shot" src={shot} alt="" />
            <button className="btn btn--plain" onClick={() => camera.current?.click()}>
              {t('again')}
            </button>
          </>
        ) : (
          <>
            <button className="btn" onClick={() => camera.current?.click()}>
              {t('take')}
            </button>
            <button className="btn btn--plain" onClick={() => album.current?.click()}>
              {t('choose')}
            </button>
          </>
        )}
      </section>

      <section aria-labelledby="s3" className="pad stack" style={{ paddingTop: 0 }}>
        <div className="step" style={{ borderBottom: 0, padding: 0 }}>
          <span className="step__n">3</span>
          <h2 id="s3" className="mid">
            {t('step3')}
          </h2>
        </div>
        {problem && (
          <p role="alert" className="note" style={{ borderColor: 'var(--brick)' }}>
            {problem}
          </p>
        )}
        <button className="btn btn--loud" disabled={!crop || !file} onClick={send}>
          {t('send')}
        </button>
        {(!crop || !file) && <p className="sub small">{!crop ? t('pickCrop') : t('pickPhoto')}</p>}
      </section>
      </div>
      </div>

      {/* Not a landing page: the camera stays the first thing on the screen.
          This sits under it, for the first-time visitor who wants to know what
          they are looking at. */}
      <footer className="foot pad">
        <p>{t('footWhat')}</p>
        <p>{t('footNoDose')}</p>
        <p className="foot__by">
          {t('footBy')} ·{' '}
          <a href="https://github.com/nafisiqbalneloy/crop-guardian" target="_blank" rel="noreferrer">
            {t('footCode')}
          </a>
        </p>
      </footer>
    </>
  )
}
