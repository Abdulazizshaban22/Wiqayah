'use client';
import { useEffect, useState } from 'react';

export default function WorkOrders(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token, setToken] = useState<string|null>(null);
  const [rows, setRows] = useState<any[]>([]);
  const [form, setForm] = useState<any>({
    asset_id:'', title:'', description:'', priority:'medium', sla_hours:72,
    contractor_name:'', cost_code:'', estimated_cost:0
  });

  useEffect(()=>{ const t = sessionStorage.getItem('wiqayah_token'); if(t) setToken(t); },[]);

  async function refresh(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/ops/workorders`, { headers:{ 'Authorization': `Bearer ${token}` }});
    const d = await r.json();
    setRows(d.workorders || []);
  }
  useEffect(()=>{ if(token) refresh(); },[token]);

  async function create(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/ops/workorders`, {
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
          <div className="h1">Work Orders</div>
          <div className="muted">Ops OS (v1) — SLA + Contractors + Cost Codes</div>
        </div>
        <div className="row">
          <a className="btn secondary" href="/national">National</a>
          <a className="btn secondary" href="/map">GIS</a>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="h1">Create</div>
        <div className="grid" style={{gridTemplateColumns:'repeat(2,1fr)', gap:10}}>
          <input className="input" placeholder="Asset ID" value={form.asset_id} onChange={e=>setForm({...form, asset_id:e.target.value})}/>
          <input className="input" placeholder="Title" value={form.title} onChange={e=>setForm({...form, title:e.target.value})}/>
          <input className="input" placeholder="Contractor" value={form.contractor_name} onChange={e=>setForm({...form, contractor_name:e.target.value})}/>
          <input className="input" placeholder="Cost code" value={form.cost_code} onChange={e=>setForm({...form, cost_code:e.target.value})}/>
          <select className="input" value={form.priority} onChange={e=>setForm({...form, priority:e.target.value})}>
            <option value="low">low</option><option value="medium">medium</option>
            <option value="high">high</option><option value="critical">critical</option>
          </select>
          <input className="input" type="number" placeholder="SLA hours" value={form.sla_hours} onChange={e=>setForm({...form, sla_hours:Number(e.target.value)})}/>
          <input className="input" type="number" placeholder="Estimated cost" value={form.estimated_cost} onChange={e=>setForm({...form, estimated_cost:Number(e.target.value)})}/>
          <input className="input" placeholder="Description" value={form.description} onChange={e=>setForm({...form, description:e.target.value})}/>
        </div>
        <div className="row" style={{marginTop:10}}>
          <button className="btn" onClick={create}>Create</button>
          <button className="btn secondary" onClick={refresh}>Refresh</button>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="h1">List</div>
        <div className="row muted" style={{fontWeight:700}}>
          <div style={{flex:2}}>Title</div><div style={{flex:1}}>Priority</div><div style={{flex:1}}>Status</div><div style={{flex:2}}>Contractor</div><div style={{flex:1}}>SLA</div>
        </div>
        {rows.map(r=>(
          <div key={r.id} className="row" style={{padding:'10px 0', borderTop:'1px solid rgba(255,255,255,0.06)'}}>
            <div style={{flex:2}}>{r.title}</div>
            <div style={{flex:1}}>{r.priority}</div>
            <div style={{flex:1}}>{r.status}</div>
            <div style={{flex:2}}>{r.contractor_name}</div>
            <div style={{flex:1}}>{r.sla_hours}h</div>
          </div>
        ))}
      </div>
    </div>
  );
}
