import { type FormEvent, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { Button, Card, ErrorAlert } from '@/components/ui'
import { useAuth } from '../hooks/useAuth'
import styles from './LoginPage.module.css'

export function LoginPage() {
  const { isSignedIn, signIn } = useAuth()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const [token, setToken] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  if (isSignedIn) return <Navigate to={from} replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await signIn(token)
      navigate(from, { replace: true })
    } catch (e) {
      setError(e)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className={styles.page}>
      <Card className={styles.panel}>
        <img className={styles.logo} src="/icons/icon.svg" alt="" />
        <div>
          <h1>Learning Assistant</h1>
          <p className={styles.hint}>Enter the APP_TOKEN from the server’s .env file.</p>
        </div>
        <form onSubmit={onSubmit} style={{ display: 'grid', gap: 'var(--space-3)' }}>
          <div>
            <label htmlFor="token">Access token</label>
            <input
              id="token"
              type="password"
              autoComplete="current-password"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              required
            />
          </div>
          <ErrorAlert error={error} />
          <Button type="submit" block loading={busy} disabled={!token.trim()}>
            Sign in
          </Button>
        </form>
      </Card>
    </main>
  )
}
