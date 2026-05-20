'use client';
import { useEffect, useState } from 'react';

export default function Page(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token,setToken]=useState<string>('');
  const [matrixId,setMatrixId]=useState<string>('');
  const [selected,setSelected]=useState<string>('opt_a');
  const [rationale,setRationale]=useState<string>('Because it minimizes risk while preserving authenticity.');
  const [resp,setResp]=useState<any>(null);
  const [err,setErr]=useState<string>('');

  useEffect(()=>{
    setToken(sessionStorage.getItem('wiqayah_token') || '');
  },[]);

  async function create(){
    setErr(''); setResp(null);
    const body = { matrix_id: matrixId || null, site_id: null, selected_option_id: selected, rationale };
    const r = await fetch(`${apiBase}/api/decisions`, { method:'POST', headers:{'Content-Type':'application/json','Authorization':`Bearer ${token}`}, body: JSON.stringify(body) });
    if(!r.ok){ setErr(await r.text()); return; }
    setResp(await r.json());
  }

  return (
    <div style={{padding:24, fontFamily:'ui-sans-serif, system-ui'}}>
      <h1 style={{fontSize:28, fontWeight:700}}>Decision</h1>
      <p style={{opacity:.75}}>Create a formal decision from a matrix (with Decision Trace).</p>

      <div style={{maxWidth:720, display:'grid', gap:12, marginTop:16}}>
        <div>
          <div style={{fontWeight:600}}>Matrix ID (optional)</div>
          <input value={matrixId} onChange={e=>setMatrixId(e.target.value)} placeholder="paste matrix_id" style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}} />
        </div>
        <div>
          <div style={{fontWeight:600}}>Selected Option ID</div>
          <input value={selected} onChange={e=>setSelected(e.target.value)} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}} />
        </div>
        <div>
          <div style={{fontWeight:600}}>Rationale</div>
          <textarea value={rationale} onChange={e=>setRationale(e.target.value)} rows={5} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}} />
        </div>
        <button onClick={create} style={{padding:'10px 14px', borderRadius:12, border:'1px solid #111', background:'#111', color:'#fff'}}>Create Decision</button>
        {err && <pre style={{color:'#b00', whiteSpace:'pre-wrap'}}>{err}</pre>}
        {resp && <pre style={{padding:12, background:'#f7f7f7', borderRadius:12}}>{JSON.stringify(resp, null, 2)}</pre>}
      </div>
    </div>
  )
}
