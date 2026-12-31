import { useEffect, useState } from 'react'
import { byId } from '../lib/guide'
import { cropName, num, pick } from '../lib/words'
import type { CropId, Lang, Opinion, Verdict } from '../lib/types'

interface Props {
  lang: Lang
  crop: CropId
  photo: File | null
  verdict: Verdict
  onOpen: (id: string) => void
  onAgain: () => void
}

const named = (id: string | null, lang: Lang) => (id ? (byId.get(id)?.name[lang] ?? null) : null)

function Voice({ o, lang }: { o: Opinion; lang: Lang }) {
  const said = named(o.answer, lang)
  return (
    <div>
      <p className="voice__who">{pick(o.by === 'model' ? 'modelSaid' : 'geminiSaid', lang)}</p>
      <p className="voice__said">
        {o.answer === 'healthy' ? pick('healthy', lang) : (said ?? pick('couldNot', lang))}
      </p>
      {said && o.score > 0 && (
        <div className="meter" aria-hidden="true">
          <i style={{ width: `${Math.round(o.score * 100)}%` }} />
        </div>
      )}
      {o.seen.length > 0 && (
        <ul className="marks small" style={{ marginTop: 10 }}>
          {o.seen.map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ul>
      )}
      {o.others.length > 0 && (
        <p className="sub small" style={{ marginTop: 10 }}>
          {pick('mightAlso', lang)}: {o.others.map((x) => named(x, lang) ?? x).join(', ')}
        </p>
      )}
    </div>
  )
}

export default function Result({ lang, crop, photo: file, verdict, onOpen, onAgain }: Props) {
  // This screen makes its own URL for the photo and drops it when it closes.
  // It used to be handed the URL the camera screen had made, which that screen
  // revoked the moment it closed — so the picture went blank on the way here,
  // and again every time you left this tab and came back.
  const [shot, setShot] = useState<string | null>(null)
  useEffect(() => {
    if (!file) return setShot(null)
    const url = URL.createObjectURL(file)
    setShot(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const t = (k: Parameters<typeof pick>[0]) => pick(k, lang)
  const { status, answer, opinions } = verdict
  const entry = answer ? byId.get(answer) : undefined

  const headBand =
    status === 'agree' || status === 'one_opinion'
      ? 'band band--loud'
      : status === 'healthy'
        ? 'band band--ink'
        : status === 'disagree' || status === 'wrong_crop'
          ? 'band band--warn'
          : status === 'unsure'
            ? 'band band--quiet'
            : 'band'

  const photo = shot ? <img className="shot" src={shot} alt="" /> : null

  // When the two disagree, what the guide says separates those two diseases.
  const named = opinions.map((o) => o.answer).filter((a) => byId.has(a))
  const apart =
    status === 'disagree' && named.length === 2
      ? (byId.get(named[0]!)?.lookalikes.find((l) => l.id === named[1])?.tell[lang] ??
         byId.get(named[1]!)?.lookalikes.find((l) => l.id === named[0])?.tell[lang] ??
         null)
      : null

  // Photo problems: say the one thing to do, nothing else.
  if (status === 'not_leaf' || status === 'retake' || status === 'wrong_crop') {
    const title = status === 'wrong_crop' ? t('wrongCrop') : status === 'not_leaf' ? t('notLeaf') : t('retake')
    const body =
      status === 'wrong_crop'
        ? t('wrongCropBody')
        : status === 'not_leaf'
          ? t('notLeafBody')
          : verdict.detail === 'dark'
            ? t('dark')
            : verdict.detail === 'blurry'
              ? t('blurry')
              : t('far')
    return (
      <div className="result">
        {photo}
        <div className="result__rest">
        <div className={headBand}>
          <h1 className="big">{title}</h1>
          <p style={{ marginTop: 10 }}>{body}</p>
          {status === 'wrong_crop' && verdict.detail && verdict.detail !== 'other' && (
            <p style={{ marginTop: 10 }}>
              {t('looksLike')}: <strong>{cropName(verdict.detail as CropId, lang)}</strong>
            </p>
          )}
        </div>
        <div className="pad">
          <button className="btn" onClick={onAgain}>
            {t('again')}
          </button>
        </div>
        </div>
      </div>
    )
  }

  return (
    <div className="result">
      {photo}
      <div className="result__rest">

      {(status === 'agree' || status === 'one_opinion') && entry && (
        <div className={headBand}>
          <p className="kicker">{status === 'agree' ? t('agree') : t('agreeOne')}</p>
          <h1 className="huge verdict__name">{entry.name[lang]}</h1>
          {lang === 'bn' && <p className="verdict__latin">{entry.name.en}</p>}
        </div>
      )}

      {status === 'healthy' && (
        <div className={headBand}>
          <p className="kicker">{opinions.filter((o) => o.answer === 'healthy').length > 1 ? t('agree') : t('agreeOne')}</p>
          <h1 className="huge verdict__name">{t('healthy')}</h1>
          <p style={{ marginTop: 10 }}>{t('healthyBody')}</p>
        </div>
      )}

      {status === 'disagree' && (
        <>
          <div className={headBand}>
            <h1 className="big">{t('disagree')}</h1>
            <p style={{ marginTop: 10 }}>{t('disagreeBody')}</p>
          </div>
          {/* Two names and no decision is not much use standing in a field.
              The guide already records how each pair of lookalikes differs, so
              when it has a line for this pair, that line goes here: one thing
              to go back and look at, which settles it. */}
          {apart && (
            <section className="pad telling">
              <p className="kicker">{t('tellApart')}</p>
              <p className="telling__text">{apart}</p>
              <p className="sub small">{t('goLook')}</p>
            </section>
          )}
        </>
      )}

      {status === 'unsure' && (
        <div className={headBand}>
          <h1 className="big">{t('unsure')}</h1>
          <p className="sub" style={{ marginTop: 10 }}>
            {t('unsureBody')}
          </p>
        </div>
      )}

      {/* The two opinions, always shown, side by side when they differ. */}
      <section className={opinions.length === 2 ? 'split' : ''} aria-label={t('agree')}>
        {opinions.map((o) => (
          <Voice key={o.by} o={o} lang={lang} />
        ))}
        {opinions.length === 1 && <div className="pad" style={{ paddingTop: 0 }} />}
      </section>

      {verdict.missing.length > 0 && (
        <p className="pad sub small" style={{ paddingTop: 12, paddingBottom: 0 }}>
          {verdict.missing.includes('gemini') ? t('geminiOff') : t('modelOff')}
        </p>
      )}

      {entry && (status === 'agree' || status === 'one_opinion') && (
        <>
          <div className="pad">
            <p className="kicker">{t('todo')}</p>
            <ol style={{ marginTop: 8 }}>
              {entry.do.map((d, i) => (
                <li key={d.en} className="step">
                  <span className="step__n">{num(i + 1, lang)}</span>
                  <span>{d[lang]}</span>
                </li>
              ))}
            </ol>
          </div>
          <div className="pad" style={{ paddingTop: 0 }}>
            <p className="note small">{t('noMedicine')}</p>
          </div>
        </>
      )}

      <div className="pad stack" style={{ paddingTop: 0 }}>
        {entry && (
          <button className="btn btn--plain" onClick={() => onOpen(entry.id)}>
            {t('readMore')}
          </button>
        )}
        {status === 'disagree' &&
          opinions
            .filter((o) => byId.has(o.answer))
            .map((o) => (
              <button key={o.by} className="btn btn--plain" onClick={() => onOpen(o.answer)}>
                {byId.get(o.answer)?.name[lang]} — {t('fromGuide')}
              </button>
            ))}
        <button className="btn" onClick={onAgain}>
          {cropName(crop, lang)} · {t('again')}
        </button>
      </div>
      </div>
    </div>
  )
}
