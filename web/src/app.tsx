import { useCallback, useEffect, useState } from 'react'
import { MARK } from './lib/glyphs'
import Check from './screens/Check'
import Result from './screens/Result'
import { GuideEntry, GuideList } from './screens/Guide'
import Field from './screens/Field'
import Ask from './screens/Ask'
import { pick } from './lib/words'
import type { CropId, Lang, Verdict } from './lib/types'

type Tab = 'check' | 'guide' | 'field' | 'ask'
type View = { tab: Tab; entry?: string; result?: { verdict: Verdict; photo: File | null; crop: CropId } }

const LANG = 'cg.lang'

const ICON: Record<Tab, JSX.Element> = {
  check: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" aria-hidden="true">
      <path d="M3 8a2 2 0 0 1 2-2h2l1.5-2h7L17 6h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z" />
      <circle cx="12" cy="12.5" r="3.6" />
    </svg>
  ),
  guide: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" aria-hidden="true">
      <path d="M4 4h7a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H4Z" />
      <path d="M20 4h-7a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h7Z" />
    </svg>
  ),
  field: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" aria-hidden="true">
      <path d="M3 18h18" />
      <path d="M7 18V9M12 18V5M17 18v-6" />
      <path d="M7 9c-2.4 0-4-1.6-4-4 2.4 0 4 1.6 4 4ZM12 5c2.4 0 4 1.6 4 4-2.4 0-4-1.6-4-4Z" />
    </svg>
  ),
  ask: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" aria-hidden="true">
      <path d="M4 5h16v12H9l-5 4Z" />
      <path d="M10 9.5a2.2 2.2 0 1 1 3 2c-.7.4-1 .9-1 1.7" />
      <circle cx="12" cy="15.6" r=".9" fill="currentColor" stroke="none" />
    </svg>
  ),
}

export default function App() {
  const [lang, setLang] = useState<Lang>(() => ((localStorage.getItem(LANG) as Lang | null) ?? 'bn'))
  const [crop, setCrop] = useState<CropId | null>(null)
  const [view, setView] = useState<View>({ tab: 'check' })
  const [stack, setStack] = useState<View[]>([])
  // The last answer is kept, so looking a disease up in the guide and coming
  // back does not throw it away and make the farmer send the photo again.
  const [answer, setAnswer] = useState<View['result']>(undefined)

  useEffect(() => {
    document.documentElement.lang = lang
    try {
      localStorage.setItem(LANG, lang)
    } catch {
      /* ignore */
    }
  }, [lang])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [view])

  const push = useCallback((next: View) => {
    setStack((s) => [...s, next])
    setView(next)
  }, [])

  const openEntry = useCallback((entry: string) => push({ tab: view.tab, entry }), [push, view.tab])

  const back = useCallback(() => {
    setStack((s) => {
      const rest = s.slice(0, -1)
      setView(rest[rest.length - 1] ?? { tab: 'check' })
      return rest
    })
  }, [])

  const goTab = (tab: Tab) => {
    setStack([])
    setView(tab === 'check' && answer ? { tab, result: answer } : { tab })
  }

  // Android back button closes a sub-page before leaving the app.
  useEffect(() => {
    if (stack.length === 0) return
    history.pushState(null, '')
    const onPop = () => back()
    addEventListener('popstate', onPop)
    return () => removeEventListener('popstate', onPop)
  }, [stack.length, back])

  let body: JSX.Element
  if (view.entry) body = <GuideEntry lang={lang} id={view.entry} onOpen={openEntry} />
  else if (view.result)
    body = (
      <Result
        lang={lang}
        crop={view.result.crop}
        photo={view.result.photo}
        verdict={view.result.verdict}
        onOpen={openEntry}
        onAgain={() => {
          // 'another photo' means start clean, so the kept answer goes.
          setAnswer(undefined)
          setStack([])
          setView({ tab: 'check' })
        }}
      />
    )
  else if (view.tab === 'check')
    body = (
      <Check
        lang={lang}
        crop={crop}
        setCrop={setCrop}
        onVerdict={(verdict, photo) => {
          if (!crop) return
          const result = { verdict, photo, crop }
          setAnswer(result)
          push({ tab: 'check', result })
        }}
      />
    )
  else if (view.tab === 'guide') body = <GuideList lang={lang} onOpen={openEntry} />
  else if (view.tab === 'field') body = <Field lang={lang} crop={crop} setCrop={setCrop} onOpen={openEntry} />
  else body = <Ask lang={lang} crop={crop} setCrop={setCrop} onOpen={openEntry} />

  return (
    <div className="app">
      <a className="skip" href="#main">
        {lang === 'bn' ? 'মূল অংশে যান' : 'Skip to content'}
      </a>
      <header className="bar">
        {stack.length > 0 ? (
          <button className="bar__back" onClick={back}>
            ← {pick('back', lang)}
          </button>
        ) : null}
        <span className="bar__name">{MARK}{pick('app', lang)}</span>
        <button className="bar__lang" onClick={() => setLang(lang === 'bn' ? 'en' : 'bn')} lang={lang === 'bn' ? 'en' : 'bn'}>
          {lang === 'bn' ? 'English' : 'বাংলা'}
        </button>
      </header>

      <main id="main">{body}</main>

      <nav className="tabs" aria-label={pick('app', lang)}>
        {(['check', 'guide', 'field', 'ask'] as Tab[]).map((tab) => (
          <button key={tab} className="tab" aria-current={view.tab === tab && !view.entry && !view.result ? 'page' : undefined} onClick={() => goTab(tab)}>
            {ICON[tab]}
            <span>{pick(tab, lang)}</span>
          </button>
        ))}
      </nav>
    </div>
  )
}
