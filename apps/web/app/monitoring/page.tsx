'use client';
import { useEffect, useState } from 'react';

export default function Monitoring(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token, setToken] = useState<string|null>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [form, setForm] = useState<any>({report_type:'periodic', site_name:'', site_code:'', period_start:'', period_end:''});

  useEffect(()=>{ const t = sessionStorage.getItem('wiqayah_token'); if(t) setToken(t); },[]);

  async function refresh(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/national/monitoring/reports`, { headers:{ 'Authorization': `Bearer ${token}` }});
    const d = await r.json();
    setReports(d.reports || []);
  }

  useEffect(()=>{ if(token) refresh(); },[token]);

  async function create(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/national/monitoring/reports`, {
      method:'POST',
      headers:{ 'Authorization': `Bearer ${token}`, 'Content-Type':'application/json' },
      body: JSON.stringify(form)
    });
    const d = await r.json();
    if(d.id) await refresh();
  }

  if(!token) return <div className="container"><div className="card">سجّل دخول أولاً.</div></div>

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">UNESCO Monitoring Packs</div>
          <div className="muted">Periodic / SoC / Reactive — export JSON الآن</div>
        </div>
        <div className="row">
          <a className="btn secondary" href="/national">National</a>
          <a className="btn secondary" href="/map">GIS</a>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="h1">Create report</div>
        <div className="grid" style={{gridTemplateColumns:'repeat(2,1fr)', gap:10}}>
          <select className="input" value={form.report_type} onChange={e=>setForm({...form, report_type:e.target.value})}>
            <option value="periodic">Periodic</option>
            <option value="soc">State of Conservation</option>
            <option value="reactive">Reactive Monitoring</option>
          </select>
          <input className="input" placeholder="Site name" value={form.site_name} onChange={e=>setForm({...form, site_name:e.target.value})}/>
          <input className="input" placeholder="Site code" value={form.site_code} onChange={e=>setForm({...form, site_code:e.target.value})}/>
          <input className="input" placeholder="Period start" value={form.period_start} onChange={e=>setForm({...form, period_start:e.target.value})}/>
          <input className="input" placeholder="Period end" value={form.period_end} onChange={e=>setForm({...form, period_end:e.target.value})}/>
        </div>
        <div className="row" style={{marginTop:10}}>
          <button className="btn" onClick={create}>Create</button>
          <button className="btn secondary" onClick={refresh}>Refresh</button>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="h1">Reports</div>
        <div className="row muted" style={{fontWeight:700}}>
          <div style={{flex:2}}>Site</div><div style={{flex:1}}>Type</div><div style={{flex:1}}>Status</div><div style={{flex:2}}>Period</div><div style={{flex:1}}>Export</div>
        </div>
        {reports.map(r=>(
          <div key={r.id} className="row" style={{padding:'10px 0', borderTop:'1px solid rgba(255,255,255,0.06)'}}>
            <div style={{flex:2}}>{r.site}</div>
            <div style={{flex:1}}>{r.type}</div>
            <div style={{flex:1}}>{r.status}</div>
            <div style={{flex:2}}>{r.start} → {r.end}</div>
            <div style={{flex:1}}>
              <a className="btn secondary" href={`${apiBase}/api/national/monitoring/reports/${r.id}/export`} target="_blank">JSON</a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
