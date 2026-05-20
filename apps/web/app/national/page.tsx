'use client';
import { useEffect, useState } from 'react';

export default function National(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token, setToken] = useState<string|null>(null);
  const [stats, setStats] = useState<any>(null);
  const [ai, setAi] = useState<any>(null);

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
  },[]);

  useEffect(()=>{
    if(!token) return;
    fetch(`${apiBase}/api/national/stats`, { headers:{ 'Authorization': `Bearer ${token}` }})
      .then(r=>r.json()).then(setStats);
  },[token]);

  async function getAI(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/ai/summary`, { headers:{ 'Authorization': `Bearer ${token}` }});
    setAi(await r.json());
  }

  if(!token) return <div className="container"><div className="card">سجّل دخول أولاً.</div></div>

  const c = stats?.counts || {};
  const champ = stats?.champion_model || {};

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">National Dashboard</div>
          <div className="muted">GIS + Model Zoo + Field + Monitoring</div>
        </div>
        <div className="row">
          <a className="btn secondary" href="/map">GIS</a>
          <a className="btn secondary" href="/models">Models</a>
          <a className="btn secondary" href="/field">Field</a>
          <a className="btn secondary" href="/monitoring">Monitoring</a>
          <a className="btn secondary" href="/ops/workorders">Ops</a>
        </div>
      </div>

      <div className="grid" style={{gridTemplateColumns:'repeat(4,1fr)', gap:12, marginTop:16}}>
        <div className="card"><div className="muted">Assets</div><div className="h1">{c.assets ?? '-'}</div></div>
        <div className="card"><div className="muted">Zones</div><div className="h1">{c.zones ?? '-'}</div></div>
        <div className="card"><div className="muted">Active Alerts</div><div className="h1">{c.active_alerts ?? '-'}</div></div>
        <div className="card"><div className="muted">Open Cases</div><div className="h1">{c.open_cases ?? '-'}</div></div>
      </div>

      <div className="grid" style={{gridTemplateColumns:'repeat(3,1fr)', gap:12, marginTop:12}}>
        <div className="card"><div className="muted">Field visits (7d)</div><div className="h1">{c.field_visits_7d ?? '-'}</div></div>
        <div className="card"><div className="muted">Monitoring reports</div><div className="h1">{c.monitoring_reports ?? '-'}</div></div>
        <div className="card">
          <div className="muted">Champion model</div>
          <div className="h1" style={{fontSize:18}}>{champ.model ?? '—'}</div>
          <div className="muted">metric: {champ.metric ?? '—'}</div>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="row">
          <div>
            <div className="h1">AI Analyst</div>
            <div className="muted">LLM optional عبر متغيرات البيئة. fallback تلقائي.</div>
          </div>
          <button className="btn" onClick={getAI}>Generate Summary</button>
        </div>
        {ai && (
          <div style={{marginTop:12}}>
            <div className="muted">Arabic</div>
            <pre className="pre">{ai.ar || ''}{ai.actions_ar ? "\n\nإجراءات مقترحة:\n"+ai.actions_ar : ""}</pre>
            <div className="muted">English</div>
            <pre className="pre">{ai.en || ''}</pre>
          </div>
        )}
      </div>
    </div>
  );
}
