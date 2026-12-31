import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './app'
// The typeface ships with the app rather than coming from Google. One less
// DNS lookup and handshake on a slow connection, and the page cannot end up
// showing the wrong font because a third party was unreachable.
import '@fontsource-variable/anek-bangla/wght.css'
import './styles.css'

const start = () =>
  createRoot(document.getElementById('root') as HTMLElement).render(
    <StrictMode>
      <App />
    </StrictMode>,
  )

// A demo build puts a fake backend in front of the app so the screens can be
// clicked through with no server. VITE_DEMO is a build-time literal, so a
// normal build drops this branch and the module it imports.
if (import.meta.env.VITE_DEMO) {
  void import('./lib/demo').then((m) => {
    m.fakeBackend()
    start()
  })
} else {
  start()
}
