import { type FormEvent, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { Alert, Button, Card, ErrorAlert, Loading } from '@/components/ui'
import { supabase } from '@/lib/supabase'
import { useAuth } from '../hooks/useAuth'
import styles from './LoginPage.module.css'

type Mode = 'sign-in' | 'sign-up'

export function LoginPage() {
  const { status, signIn, signUp } = useAuth()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const [mode, setMode] = useState<Mode>('sign-in')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)
  const [checkEmail, setCheckEmail] = useState(false)

  if (status === 'loading') return <Loading />
  if (status === 'signed-in') return <Navigate to={from} replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      if (mode === 'sign-in') {
        await signIn(email, password)
        navigate(from, { replace: true })
      } else if (await signUp(email, password, name)) {
        setCheckEmail(true)
      } else {
        navigate(from, { replace: true })
      }
    } catch (e) {
      setError(e)
    } finally {
      setBusy(false)
    }
  }

  function switchTo(next: Mode) {
    setMode(next)
    setError(null)
    setCheckEmail(false)
  }

  return (
    <main className={styles.page}>
      <Card className={styles.panel}>
        <img className={styles.logo} src="/icons/icon.svg" alt="" />
        <div>
          <h1>Learning Assistant</h1>
          <p className={styles.hint}>{mode === 'sign-in' ? 'Sign in to your account.' : 'Make a new account.'}</p>
        </div>
        {!supabase && (
          <Alert tone="error">
            Sign-in is not set up. Put VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY in frontend/.env.local, then
            build the app again.
          </Alert>
        )}
        {checkEmail ? (
          <Alert tone="success">
            We sent a confirmation link to <strong>{email}</strong>. Open it, then sign in here.
          </Alert>
        ) : (
          <form onSubmit={onSubmit} style={{ display: 'grid', gap: 'var(--space-3)' }}>
            {mode === 'sign-up' && (
              <div>
                <label htmlFor="name">Your name</label>
                <input id="name" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} required />
              </div>
            )}
            <div>
              <label htmlFor="email">Email</label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div>
              <label htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                autoComplete={mode === 'sign-in' ? 'current-password' : 'new-password'}
                minLength={mode === 'sign-up' ? 8 : undefined}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <ErrorAlert error={error} />
            <Button type="submit" block loading={busy} disabled={!supabase}>
              {mode === 'sign-in' ? 'Sign in' : 'Create account'}
            </Button>
          </form>
        )}
        <p className={styles.hint}>
          {mode === 'sign-in' ? 'No account yet? ' : 'Have an account? '}
          <button type="button" className={styles.switch} onClick={() => switchTo(mode === 'sign-in' ? 'sign-up' : 'sign-in')}>
            {mode === 'sign-in' ? 'Create one' : 'Sign in'}
          </button>
        </p>
      </Card>
    </main>
  )
}
