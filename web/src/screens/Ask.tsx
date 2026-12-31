import { useState } from 'react'
import { ApiError, ask as askApi } from '../lib/api'
import { byId } from '../lib/guide'
import { cropName, pick } from '../lib/words'
import { CROPS } from '../lib/guide'
import type { Answer, CropId, Lang } from '../lib/types'

export default function Ask({ lang, crop, setCrop, onOpen }: { lang: Lang; crop: CropId | null; setCrop: (c: CropId | null) => void; onOpen: (id: string) => void }) {
  const t = (k: Parameters<typeof pick>[0]) => pick(k, lang)
  const [question, setQuestion] = useState('')
  const [out, setOut] = useState<Answer | null>(null)
  const [problem, setProblem] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function go(e: React.FormEvent) {
    e.preventDefault()
    const q = question.trim()
    if (q.length < 3 || busy) return
    setBusy(true)
    setProblem(null)
    setOut(null)
    try {
      setOut(await askApi(q, lang, crop))
    } catch (err) {
      const code = err instanceof ApiError ? err.code : ''
      setProblem(code === 'offline' ? t('offline') : code === 'too_many' ? t('tooMany') : t('wentWrong'))
    } finally {
      setBusy(false)
    }
  }

  const seen = out ? [...new Set(out.passages.map((p) => p.disease))] : []

  return (
    <>
      <div className="band">
        <h1 className="big">{t('askTitle')}</h1>
        <p className="sub small" style={{ marginTop: 8 }}>{t('askHow')}</p>
      </div>

      <form className="pad stack" onSubmit={go}>
        <div className="row">
          <button type="button" className="chip" aria-pressed={crop === null} onClick={() => setCrop(null)}>
            {t('anyCrop')}
          </button>
          {CROPS.map((c) => (
            <button key={c} type="button" className="chip" aria-pressed={crop === c} onClick={() => setCrop(c)}>
              {cropName(c, lang)}
            </button>
          ))}
        </div>
        <label className="kicker" htmlFor="q">{t('askField')}</label>
        <textarea
          id="q"
          className="field"
          rows={3}
          maxLength={300}
          value={question}
          placeholder={t('askPlaceholder')}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button className="btn" disabled={question.trim().length < 3 || busy}>
          {busy ? t('searching') : t('askGo')}
        </button>
      </form>

      {problem && <p role="alert" className="pad note">{problem}</p>}

      {out && out.state === 'not_covered' && (
        <p className="pad note" aria-live="polite">{t('notCovered')}</p>
      )}

      {out && out.state !== 'not_covered' && (
        <section className="pad" aria-live="polite" style={{ paddingTop: 0 }}>
          {out.text && <p className="mid" style={{ fontWeight: 500 }}>{out.text}</p>}
          <p className="kicker" style={{ marginTop: 18 }}>{t('fromGuide')}</p>
          <ul style={{ marginTop: 6 }}>
            {seen.map((d) => (
              <li key={d}>
                <button className="entry" style={{ paddingInline: 0 }} onClick={() => onOpen(d)}>
                  <span className="entry__name">{byId.get(d)?.name[lang] ?? d}</span>
                </button>
              </li>
            ))}
          </ul>
          <p className="note small" style={{ marginTop: 14 }}>{t('noMedicine')}</p>
        </section>
      )}
    </>
  )
}
