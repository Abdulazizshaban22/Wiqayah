'use client';
import { useEffect, useState } from 'react';

export default function Page(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token,setToken]=useState<string>('');
  const [title,setTitle]=useState('Heritage Decision Matrix');
  const [siteId,setSiteId]=useState<string>('');
  const [sectors,setSectors]=useState<string>(JSON.stringify([
    {id:'heritage', name:'Heritage', weight: 1.5},
    {id:'urban', name:'Urban Planning', weight: 1.2},
    {id:'architecture', name:'Architecture', weight: 1.0},
    {id:'tourism', name:'Tourism & Economy', weight: 0.9},
    {id:'environment', name:'Environment', weight: 0.8},
  ], null, 2));
  const [criteria,setCriteria]=useState<string>(JSON.stringify([
    {id:'authenticity', name:'Authenticity', weight: 1.4, scale: 5},
    {id:'risk', name:'Risk Reduction', weight: 1.2, scale: 5},
    {id:'cost', name:'Cost', weight: 0.8, scale: 5},
    {id:'deliverability', name:'Deliverability', weight: 1.0, scale: 5},
    {id:'community', name:'Community Benefit', weight: 1.1, scale: 5},
  ], null, 2));
  const [options,setOptions]=useState<string>(JSON.stringify([
    {id:'opt_a', label:'Minimal Intervention + Monitoring', impacts:{
      heritage:{authenticity:5, risk:3, cost:4, deliverability:4, community:4},
      urban:{authenticity:4, risk:3, cost:4, deliverability:4, community:3},
      architecture:{authenticity:4, risk:3, cost:4, deliverability:4, community:3}
    }},
    {id:'opt_b', label:'Adaptive Reuse + Public Access', impacts:{
      heritage:{authenticity:4, risk:4, cost:3, deliverability:3, community:5},
      urban:{authenticity:3, risk:4, cost:3, deliverability:3, community:5},
      tourism:{authenticity:4, risk:4, cost:3, deliverability:3, community:5}
    }},
  ], null, 2));
  const [resp,setResp]=useState<any>(null);
  const [err,setErr]=useState<string>('');

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token') || '';
    setToken(t);
  },[]);

  async function build(){
    setErr(''); setResp(null);
    try{
      const body = {
        site_id: siteId || null,
        title,
        sectors: JSON.parse(sectors),
        criteria: JSON.parse(criteria),
        options: JSON.parse(options),
      };
      const r = await fetch(`${apiBase}/api/matrix/build`, {
        method:'POST',
        headers:{'Content-Type':'application/json', 'Authorization': `Bearer ${token}`},
        body: JSON.stringify(body),
      });
      if(!r.ok){ setErr(await r.text()); return; }
      const j = await r.json();
      setResp(j);
    }catch(e:any){
      setErr(e?.message || 'Error');
    }
  }

  return (
    <div style={{padding:24, fontFamily:'ui-sans-serif, system-ui'}}>
      <h1 style={{fontSize:28, fontWeight:700}}>Matrix Builder</h1>
      <p style={{opacity:.75}}>Build a sector × criteria matrix and get ranked options + confidence.</p>
      <div style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:16, marginTop:16}}>
        <div>
          <label>Title</label>
          <input value={title} onChange={e=>setTitle(e.target.value)} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}} />
          <div style={{height:10}} />
          <label>Site ID (optional)</label>
          <input value={siteId} onChange={e=>setSiteId(e.target.value)} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10}} />
          <div style={{height:10}} />
          <button onClick={build} style={{padding:'10px 14px', borderRadius:12, border:'1px solid #111', background:'#111', color:'#fff'}}>Build & Score</button>
          {err && <pre style={{marginTop:12, color:'#b00', whiteSpace:'pre-wrap'}}>{err}</pre>}
          {resp && (
            <div style={{marginTop:12}}>
              <div><b>matrix_id:</b> {resp.matrix_id}</div>
              <div><b>top option:</b> {resp.results?.options?.[0]?.label} (score {resp.results?.options?.[0]?.score})</div>
            </div>
          )}
        </div>
        <div style={{display:'grid', gap:12}}>
          <div>
            <div style={{fontWeight:600}}>Sectors JSON</div>
            <textarea value={sectors} onChange={e=>setSectors(e.target.value)} rows={10} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10, fontFamily:'ui-monospace, SFMono-Regular, Menlo'}} />
          </div>
          <div>
            <div style={{fontWeight:600}}>Criteria JSON</div>
            <textarea value={criteria} onChange={e=>setCriteria(e.target.value)} rows={10} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10, fontFamily:'ui-monospace, SFMono-Regular, Menlo'}} />
          </div>
          <div>
            <div style={{fontWeight:600}}>Options JSON</div>
            <textarea value={options} onChange={e=>setOptions(e.target.value)} rows={10} style={{width:'100%', padding:10, border:'1px solid #ddd', borderRadius:10, fontFamily:'ui-monospace, SFMono-Regular, Menlo'}} />
          </div>
        </div>
      </div>

      {resp && (
        <div style={{marginTop:16}}>
          <h2 style={{fontSize:18, fontWeight:700}}>Results</h2>
          <pre style={{padding:12, background:'#f7f7f7', borderRadius:12, overflow:'auto'}}>{JSON.stringify(resp.results, null, 2)}</pre>
        </div>
      )}
    </div>
  )
}
