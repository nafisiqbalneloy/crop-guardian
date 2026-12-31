import { useState } from 'react'
import { byId, CROPS, forCrop } from '../lib/guide'
import { CROP_GLYPH, DiseaseArt } from '../lib/glyphs'
import { cropName, num, pick } from '../lib/words'
import type { CropId, Lang } from '../lib/types'

export function GuideList({ lang, onOpen }: { lang: Lang; onOpen: (id: string) => void }) {
  const [crop, setCrop] = useState<CropId | null>(null)
  const shown = crop ? forCrop(crop) : []
  return (
    <>
      <div className="band">
        <h1 className="big">{pick('guide', lang)}</h1>
      </div>
      <div className="crops">
        {CROPS.map((c) => (
          <button key={c} className="crop" aria-pressed={crop === c} onClick={() => setCrop(crop === c ? null : c)}>
            {CROP_GLYPH[c]}
            <span>{cropName(c, lang)}</span>
          </button>
        ))}
      </div>
      <ul>
        {shown.map((e) => (
          <li key={e.id}>
            <button className="entry" onClick={() => onOpen(e.id)}>
              <span className="entry__name">{e.name[lang]}</span>
              <span className="sub small" style={{ display: 'block' }}>
                {lang === 'bn' ? e.name.en : e.cause.name}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {!crop && <p className="pad sub">{pick('step1', lang)}</p>}
    </>
  )
}

export function GuideEntry({ lang, id, onOpen }: { lang: Lang; id: string; onOpen: (id: string) => void }) {
  const e = byId.get(id)
  const t = (k: Parameters<typeof pick>[0]) => pick(k, lang)
  if (!e) return <p className="pad">{t('wentWrong')}</p>
  return (
    <>
      <div style={{ background: 'var(--paper-2)', borderBottom: '2px solid var(--ink)', aspectRatio: '2 / 1' }}>
        <DiseaseArt art={e.art} />
      </div>
      <div className="band band--ink">
        <p className="kicker">{cropName(e.crop, lang)}</p>
        <h1 className="big">{e.name[lang]}</h1>
        {lang === 'bn' && <p className="verdict__latin">{e.name.en}</p>}
        <p className="sub small" style={{ marginTop: 10 }}>
          {t('cause')}: {e.cause.name}
        </p>
      </div>

      <section className="pad">
        <p className="kicker">{t('marks')}</p>
        <ul className="marks" style={{ marginTop: 6 }}>
          {e.looks.map((l) => (
            <li key={l.en}>{l[lang]}</li>
          ))}
        </ul>
      </section>

      <section className="band band--loud">
        <p className="kicker">{t('todo')}</p>
        <ol style={{ marginTop: 6 }}>
          {e.do.map((d, i) => (
            <li key={d.en} className="step" style={{ borderColor: '#b47c09' }}>
              <span className="step__n">{num(i + 1, lang)}</span>
              <span>{d[lang]}</span>
            </li>
          ))}
        </ol>
      </section>

      <section className="pad">
        <p className="note small">{t('noMedicine')}</p>
      </section>

      <section className="band">
        <p className="kicker">{t('whenWx')}</p>
        <p style={{ marginTop: 6 }}>{e.weather[lang]}</p>
      </section>

      {e.lookalikes.length > 0 && (
        <section className="pad">
          <p className="kicker">{t('mixup')}</p>
          <ul style={{ marginTop: 6 }}>
            {e.lookalikes.map((l) => (
              <li key={l.id} className="step" style={{ gridTemplateColumns: '1fr' }}>
                <div>
                  <button
                    className="entry__name"
                    onClick={() => onOpen(l.id)}
                    style={{ background: 'none', border: 0, padding: 0, textDecoration: 'underline', textAlign: 'start' }}
                  >
                    {byId.get(l.id)?.name[lang]}
                  </button>
                  <p style={{ marginTop: 4 }}>{l.tell[lang]}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="pad source">
        <p>
          {t('from')}: <a href={e.source.url} target="_blank" rel="noreferrer noopener">{e.source.name}</a>
        </p>
        <p style={{ marginTop: 4 }}>{e.source.checked ? `${t('checkedOn')} ${e.source.checked}` : t('notChecked')}</p>
      </section>
    </>
  )
}
