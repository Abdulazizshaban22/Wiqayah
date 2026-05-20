'use client';
import { useEffect, useState } from 'react';

const defaults = {
  hygrothermal: 0.35,
  salt_cycles: 0.18,
  corrosion: 0.22,
  anomaly_vibration: 0.10,
  anomaly_rh_trend: 0.08,
  anomaly_temp_trend: 0.07,
};

export default function Calibration(){
  const [token, setToken] = useState<string|null>(null);
  const [scopeType, setScopeType] = useState<'global'|'zone'|'material'>('global');
  const [scopeId, setScopeId] = useState<string>('*');
  const [weights, setWeights] = useState<any>({...defaults});
  const [note, setNote] = useState<string>('');
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
  },[]);

  async function load(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/calibration?zone_id=${scopeType==='zone'?scopeId:''}&material=${scopeType==='material'?scopeId:''}`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    const j = await r.json();
    setWeights({...defaults, ...(j.weights||{})});
    setNote(j.note||'');
  }

  async function save(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/calibration`, {
      method:'POST',
      headers: { 'Authorization': `Bearer ${token}`, 'Content-Type':'application/json' },
      body: JSON.stringify({ scope_type: scopeType, scope_id: scopeId, weights, note })
    });
    if(r.ok) alert('Saved');
    else alert('Failed (admin role required)');
  }

  useEffect(()=>{ if(token) load(); },[token]);

  if(!token){
    return <div className="container"><div className="card">ارجع وسجّل دخول أولاً.</div></div>
  }

  const keys = Object.keys(defaults);

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">Calibration Lab</div>
          <div className="muted">ضبط أوزان المخاطر (Global/Zone/Material) — بدون كسر التشغيل.</div>
        </div>
        <a className="btn secondary" href="/">رجوع</a>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="grid grid-3">
          <div>
            <div className="muted">Scope Type</div>
            <select className="input" value={scopeType} onChange={e=>setScopeType(e.target.value as any)}>
              <option value="global">Global</option>
              <option value="zone">Zone</option>
              <option value="material">Material</option>
            </select>
          </div>
          <div>
            <div className="muted">Scope ID</div>
            <input className="input" value={scopeId} onChange={e=>setScopeId(e.target.value)} placeholder="* or zone_id / material" />
          </div>
          <div className="row" style={{alignItems:'end'}}>
            <button className="btn secondary" onClick={load}>Load</button>
            <button className="btn" onClick={save}>Save</button>
          </div>
        </div>

        <div className="hr" />
        {keys.map((k)=>(
          <div key={k} style={{marginBottom:10}}>
            <div className="row">
              <div style={{minWidth:220}}>{k}</div>
              <input className="input" type="range" min="0" max="1" step="0.01"
                value={weights[k] ?? defaults[k as keyof typeof defaults]}
                onChange={e=>setWeights((w:any)=>({ ...w, [k]: Number(e.target.value) }))} />
              <div className="badge">{Number(weights[k] ?? 0).toFixed(2)}</div>
            </div>
          </div>
        ))}
        <div className="hr" />
        <input className="input" value={note} onChange={e=>setNote(e.target.value)} placeholder="Note / ملاحظة" />
      </div>
    </div>
  )
}
