import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './app'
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
