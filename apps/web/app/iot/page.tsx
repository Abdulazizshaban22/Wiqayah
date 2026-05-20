'use client';
import { useEffect, useState } from 'react';

export default function IoT(){
  const [token, setToken] = useState<string|null>(null);
  const [devices, setDevices] = useState<any[]>([]);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
  },[]);

  async function load(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/iot/devices`, { headers: { 'Authorization': `Bearer ${token}` }});
    const j = await r.json();
    setDevices(j);
  }

  useEffect(()=>{ load(); const id = setInterval(load, 5000); return ()=>clearInterval(id); },[token]);

  if(!token){
    return <div className="container"><div className="card">Go back and sign in first.</div></div>
  }

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">IoT Console</div>
          <div className="muted">Devices registry + last seen (polling every 5s)</div>
        </div>
        <a className="btn secondary" href="/">Back</a>
      </div>

      <div className="card" style={{marginTop:16}}>
        <table className="table">
          <thead><tr><th>Device</th><th>Type</th><th>Status</th><th>Last Seen</th></tr></thead>
          <tbody>
            {devices.map(d=>(
              <tr key={d.id}>
                <td>{d.device_id}</td>
                <td>{d.device_type}</td>
                <td>{d.status}</td>
                <td>{d.last_seen || '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="muted" style={{marginTop:10}}>
          Next: MQTT gateway + TLS auth + topic ACLs.
        </div>
      </div>
    </div>
  )
}
