'use client';
import { useEffect, useState } from 'react';

export default function Page(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token,setToken]=useState<string>('');
  const [kind,setKind]=useState<string>('decision');
  const [refType,setRefType]=useState<string>('decision');
  const [refId,setRefId]=useState<string>('');
  const [title,setTitle]=useState<string>('Wiqayah Evidence Pack');
  const [resp,setResp]=useState<any>(null);
  const [err,setErr]=useState<string>('');

  useEffect(()=>{
    setToken(sessionStorage.getItem('wiqayah_token') || '');
  },[]);

  async function generate(){
    setErr(''); setResp(null);
    const body = { kind, ref_type: refType, ref_id: refId, title, meta: { source: 'web-ui' } };
    const r = await fetch(`${apiBase}/api/evidence/packs/generate`, { method:'POST', headers:{'Content-Type':'application/json','Authorization':`Bearer ${token}`}, body: JSON.stringify(body) });
    if(!r.ok){ setErr(await r.text()); return; }
    setResp(await r.json());
  }

  return (
    <div style={{padding:24, fontFamily:'ui-sans-serif, system-ui'}}>
      <h1 style={{fontSize:28, fontWeight:700}}>Evidence Pack Factory</h1>
      <p style={{opacity:.75}}>Generate unified evidence packs (PDF + JSON) with SHA256.</p>

      <div style={{maxWidth:720, display:'grid', gap:12, marginTop:16}}>
        <div style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:12}}>
          <div>
            <div style={{fontWeight:600}}>Kind</div>
            <select value={kind} onChange={e=>setKind(e.target.value)} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}}>
              <option value="report">report</option>
              <option value="decision">decision</option>
              <option value="intervention">intervention</option>
            </select>
          </div>
          <div>
            <div style={{fontWeight:600}}>Ref Type</div>
            <select value={refType} onChange={e=>setRefType(e.target.value)} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}}>
              <option value="decision">decision</option>
              <option value="matrix">matrix</option>
              <option value="report">report</option>
              <option value="hia">hia</option>
              <option value="drill">drill</option>
              <option value="case">case</option>
              <option value="workorder">workorder</option>
              <option value="asset">asset</option>
              <option value="site">site</option>
            </select>
          </div>
        </div>
        <div>
          <div style={{fontWeight:600}}>Ref ID</div>
          <input value={refId} onChange={e=>setRefId(e.target.value)} placeholder="paste decision_id / matrix_id / report_id ..." style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}} />
        </div>
        <div>
          <div style={{fontWeight:600}}>Title</div>
          <input value={title} onChange={e=>setTitle(e.target.value)} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}} />
        </div>
        <button onClick={generate} style={{padding:'10px 14px', borderRadius:12, border:'1px solid #111', background:'#111', color:'#fff'}}>Generate Evidence Pack</button>

        {err && <pre style={{color:'#b00', whiteSpace:'pre-wrap'}}>{err}</pre>}
        {resp && (
          <div style={{marginTop:12}}>
            <pre style={{padding:12, background:'#f7f7f7', borderRadius:12}}>{JSON.stringify(resp, null, 2)}</pre>
            <div style={{display:'flex', gap:12, flexWrap:'wrap'}}>
              <a href={`${apiBase}/api/evidence/packs/${resp.pack_id}.json`} target="_blank" rel="noreferrer">Download JSON</a>
              <a href={`${apiBase}/api/evidence/packs/${resp.pack_id}.pdf`} target="_blank" rel="noreferrer">Download PDF</a>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
