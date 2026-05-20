'use client'

import { useEffect, useMemo, useState } from 'react'
import Keycloak from 'keycloak-js'

const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000'
const kcUrl = process.env.NEXT_PUBLIC_KEYCLOAK_URL || 'http://localhost:8080/auth'
const kcRealm = process.env.NEXT_PUBLIC_KEYCLOAK_REALM || 'wiqayah'
const kcClient = process.env.NEXT_PUBLIC_KEYCLOAK_CLIENT_ID || 'wiqayah-web'
const devSeed = (process.env.NEXT_PUBLIC_ENABLE_DEV_SEED || 'false').toLowerCase() === 'true'

type Kc = ReturnType<typeof Keycloak>

export default function Home() {
  const [kc, setKc] = useState<Kc | null>(null)
  const [token, setToken] = useState<string>('')
  const [profile, setProfile] = useState<{ username: string; roles: string[] } | null>(null)
  const [zones, setZones] = useState<any[]>([])
  const [assets, setAssets] = useState<any[]>([])
  const [alerts, setAlerts] = useState<any[]>([])
  const [cases, setCases] = useState<any[]>([])
  const [status, setStatus] = useState<string>('Initializing…')

  const apiFetch = useMemo(() => {
    return async (path: string, init?: RequestInit) => {
      const headers: any = { ...(init?.headers || {}) }
      if (token) headers['Authorization'] = `Bearer ${token}`
      const res = await fetch(`${apiBase}${path}`, { ...init, headers })
      if (!res.ok) {
        const t = await res.text().catch(() => '')
        throw new Error(`${res.status} ${res.statusText} ${t}`)
      }
      return res.json()
    }
  }, [token])

  useEffect(() => {
    const k = new (Keycloak as any)({ url: kcUrl, realm: kcRealm, clientId: kcClient }) as Kc

    k.init({ onLoad: 'login-required', pkceMethod: 'S256', checkLoginIframe: false })
      .then((authenticated: boolean) => {
        if (!authenticated) {
          setStatus('Redirecting to login…')
          k.login()
          return
        }
        setKc(k)
        const t = k.token || ''
        setToken(t)
        sessionStorage.setItem('wiqayah_token', t)

        const roles: string[] = (k.tokenParsed as any)?.realm_access?.roles || []
        const username: string =
          (k.tokenParsed as any)?.preferred_username || (k.tokenParsed as any)?.email || (k.tokenParsed as any)?.sub || 'user'
        setProfile({ username, roles })
        setStatus('Loading dashboard…')
      })
      .catch((err: any) => {
        console.error(err)
        setStatus('Auth init failed')
      })

    const interval = setInterval(() => {
      k.updateToken(30)
        .then((refreshed: boolean) => {
          if (refreshed && k.token) {
            setToken(k.token)
            sessionStorage.setItem('wiqayah_token', k.token)
          }
        })
        .catch(() => {
          // If refresh fails, re-login
          k.login()
        })
    }, 10_000)

    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    if (!token) return

    ;(async () => {
      try {
        if (devSeed) {
          await apiFetch('/api/admin/dev/seed', { method: 'POST' }).catch(() => null)
        }

        const z = await apiFetch('/api/zones')
        const a = await apiFetch('/api/assets')
        const al = await apiFetch('/api/alerts')
        const c = await apiFetch('/api/cases')
        setZones(z)
        setAssets(a)
        setAlerts(al)
        setCases(c)
        setStatus('Ready')
      } catch (e: any) {
        console.error(e)
        setStatus(`Error: ${e.message || e}`)
      }
    })()
  }, [token, apiFetch])

  const logout = async () => {
    sessionStorage.removeItem('wiqayah_token')
    setToken('')
    setProfile(null)
    try {
      await kc?.logout({ redirectUri: window.location.origin })
    } catch {
      window.location.href = window.location.origin
    }
  }

  return (
    <main style={{ padding: 24, fontFamily: 'system-ui, -apple-system, Segoe UI, Roboto, Arial' }}>
      <h1>Wiqayah OS</h1>
      <p style={{ opacity: 0.8 }}>{status}</p>

      {profile && (
        <div style={{ marginTop: 12, padding: 12, border: '1px solid #eee', borderRadius: 8 }}>
          <div>
            Signed in as <b>{profile.username}</b>
          </div>
          <div style={{ marginTop: 6 }}>
            Roles: <code>{profile.roles.join(', ') || '—'}</code>
          </div>
          <button onClick={logout} style={{ marginTop: 10 }}>
            Logout
          </button>
        </div>
      )}

      <section style={{ marginTop: 18 }}>
        <h2>Overview</h2>
        <ul>
          <li>Zones: {zones?.length ?? 0}</li>
          <li>Assets: {assets?.length ?? 0}</li>
          <li>Alerts: {alerts?.length ?? 0}</li>
          <li>Cases: {cases?.length ?? 0}</li>
        </ul>
      </section>

      <section style={{ marginTop: 18 }}>
        <h2>Quick links</h2>
        <ul>
          <li>
            <a href="/map">Map</a>
          </li>
          <li>
            <a href="/field">Field</a>
          </li>
          <li>
            <a href="/monitoring">Monitoring</a>
          </li>
          <li>
            <a href="/ops/workorders">Ops</a>
          </li>
          <li>
            <a href="/national">National</a>
          </li>
        </ul>
      </section>

      <p style={{ marginTop: 24, opacity: 0.7, fontSize: 12 }}>
        Auth via Keycloak (OIDC). Configure env vars: NEXT_PUBLIC_KEYCLOAK_URL, NEXT_PUBLIC_KEYCLOAK_REALM,
        NEXT_PUBLIC_KEYCLOAK_CLIENT_ID, NEXT_PUBLIC_API_BASE.
      </p>
    </main>
  )
}
