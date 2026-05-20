'use client';
import { useEffect, useState } from 'react';

export default function Models(){
  const [token, setToken] = useState<string|null>(null);
  const [runs, setRuns] = useState<any[]>([]);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
  },[]);

  useEffect(()=>{
    if(!token) return;
    fetch(`${apiBase}/api/models/runs`, { headers: { 'Authorization': `Bearer ${token}` }})
      .then(r=>r.json()).then(setRuns);
  },[token]);

  if(!token){
    return <div className="container"><div className="card">ارجع وسجّل دخول أولاً.</div></div>
  }

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">Model Zoo Monitor</div>
          <div className="muted">Champion/Challenger metrics (MAE/RMSE/MAPE) + history</div>
        </div>
        <a className="btn secondary" href="/">رجوع</a>
      </div>

      <div className="card" style={{marginTop:16}}>
        <table className="table">
          <thead>
            <tr>
              <th>Time</th><th>Asset</th><th>Model</th><th>RMSE</th><th>MAE</th><th>MAPE</th>
            </tr>
          </thead>
          <tbody>
            {runs.slice(0,200).map(r=>(
              <tr key={r.id}>
                <td style={{whiteSpace:'nowrap'}}>{(r.created_at||'').replace('T',' ').slice(0,19)}</td>
                <td style={{whiteSpace:'nowrap'}}>{(r.asset_id||'').slice(0,8)}</td>
                <td>{r.model}</td>
                <td>{r.metrics?.rmse ? Number(r.metrics.rmse).toFixed(3) : '-'}</td>
                <td>{r.metrics?.mae ? Number(r.metrics.mae).toFixed(3) : '-'}</td>
                <td>{r.metrics?.mape ? Number(r.metrics.mape).toFixed(3) : '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="muted" style={{marginTop:10}}>
          Best practice: track MAE/RMSE/MAPE per model version and alert on sustained degradation.
        </div>
      </div>
    </div>
  )
}
