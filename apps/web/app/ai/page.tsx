'use client';
import { useEffect, useState } from 'react';

export default function AIPage(){
  const [token, setToken] = useState<string|null>(null);
  const [cases, setCases] = useState<any[]>([]);
  const [caseId, setCaseId] = useState<string>('');
  const [brief, setBrief] = useState<any>(null);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
  },[]);

  useEffect(()=>{
    if(!token) return;
    fetch(`${apiBase}/api/cases`, { headers: { 'Authorization': `Bearer ${token}` }})
      .then(r=>r.json()).then(setCases);
  },[token]);

  async function loadBrief(){
    if(!token || !caseId) return;
    const r = await fetch(`${apiBase}/api/ai/cases/${caseId}/brief`, { headers: { 'Authorization': `Bearer ${token}` }});
    const j = await r.json();
    setBrief(j);
  }

  if(!token){
    return <div className="container"><div className="card">Go back and sign in first.</div></div>
  }

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">AI Assistant</div>
          <div className="muted">Rules-first + optional LLM (OpenAI-compatible) via env vars.</div>
        </div>
        <a className="btn secondary" href="/">Back</a>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="muted">اختر حالة / Select a case</div>
        <select className="input" value={caseId} onChange={e=>setCaseId(e.target.value)}>
          <option value="">—</option>
          {cases.slice(0,50).map(c=>(
            <option key={c.id} value={c.id}>{c.id.slice(0,8)} — {c.status}</option>
          ))}
        </select>
        <div className="row" style={{marginTop:12}}>
          <button className="btn" onClick={loadBrief}>Generate Brief</button>
          <span className="muted">Mode: {brief?.mode ?? '-'}</span>
        </div>
      </div>

      {brief && (
        <div className="grid grid-2" style={{marginTop:16}}>
          <div className="card">
            <div className="h1">Summary</div>
            <div className="hr" />
            <div style={{whiteSpace:'pre-wrap'}}>{brief.summary?.ar || brief.text || ''}</div>
            <div className="hr" />
            <div style={{whiteSpace:'pre-wrap', opacity:0.9}}>{brief.summary?.en || ''}</div>
          </div>
          <div className="card">
            <div className="h1">Recommended Actions</div>
            <div className="hr" />
            <ul>
              {(brief.recommended_actions || []).map((a:any, idx:number)=>(
                <li key={idx}>
                  <div>{a.ar}</div>
                  <div style={{opacity:0.8}}>{a.en}</div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}
