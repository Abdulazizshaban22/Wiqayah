'use client';
import { useEffect, useState } from 'react';

type Visit = {
  asset_id: string;
  ts_client: string;
  lat: number;
  lon: number;
  accuracy_m: number;
  severity_hint: number;
  notes: string;
  media: any[];
  proof: any;
};

const DB_NAME = 'wiqayah_field';
const STORE = 'queue';

function idb(){
  return new Promise<IDBDatabase>((resolve, reject)=>{
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = ()=>{ req.result.createObjectStore(STORE, { keyPath: 'id', autoIncrement: true }); };
    req.onsuccess = ()=>resolve(req.result);
    req.onerror = ()=>reject(req.error);
  });
}

async function enqueue(v: Visit){
  const db = await idb();
  const tx = db.transaction(STORE, 'readwrite');
  tx.objectStore(STORE).add({ v, created_at: new Date().toISOString() });
  return new Promise<void>((res, rej)=>{ tx.oncomplete=()=>res(); tx.onerror=()=>rej(tx.error); });
}

async function listQueue(){
  const db = await idb();
  const tx = db.transaction(STORE, 'readonly');
  const req = tx.objectStore(STORE).getAll();
  return new Promise<any[]>((res, rej)=>{ req.onsuccess=()=>res(req.result||[]); req.onerror=()=>rej(req.error); });
}

async function clearQueue(){
  const db = await idb();
  const tx = db.transaction(STORE, 'readwrite');
  tx.objectStore(STORE).clear();
  return new Promise<void>((res, rej)=>{ tx.oncomplete=()=>res(); tx.onerror=()=>rej(tx.error); });
}

export default function Field(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token,setToken] = useState<string|null>(null);
  const [assetId,setAssetId] = useState('');
  const [severity,setSeverity] = useState(0.5);
  const [notes,setNotes] = useState('');
  const [queue,setQueue] = useState<any[]>([]);
  const [pos,setPos] = useState<{lat:number,lon:number,acc:number}|null>(null);
  const [online,setOnline] = useState<boolean>(true);

  useEffect(()=>{
    setToken(sessionStorage.getItem('wiqayah_token'));
    const on = ()=>setOnline(navigator.onLine);
    on(); window.addEventListener('online', on); window.addEventListener('offline', on);
    return ()=>{ window.removeEventListener('online', on); window.removeEventListener('offline', on); }
  },[]);

  async function refreshQueue(){ setQueue(await listQueue()); }
  useEffect(()=>{ refreshQueue(); },[]);

  async function getGPS(){
    return new Promise<{lat:number,lon:number,acc:number}>((res,rej)=>{
      navigator.geolocation.getCurrentPosition(
        (p)=>res({ lat:p.coords.latitude, lon:p.coords.longitude, acc:p.coords.accuracy }),
        (e)=>rej(e),
        { enableHighAccuracy:true, timeout:12000 }
      );
    });
  }

  async function addVisit(){
    try{
      const gps = await getGPS();
      setPos(gps);
      const v: Visit = {
        asset_id: assetId,
        ts_client: new Date().toISOString(),
        lat: gps.lat, lon: gps.lon, accuracy_m: gps.acc,
        severity_hint: severity,
        notes,
        media: [],
        proof: { gps_time: new Date().toISOString(), device: navigator.userAgent }
      };
      await enqueue(v);
      setNotes('');
      await refreshQueue();
    }catch(e:any){
      alert('GPS failed: ' + (e?.message||e));
    }
  }

  async function sync(){
    if(!token){ alert('Sign in first'); return; }
    const items = await listQueue();
    const visits = items.map((x:any)=>x.v);
    if(!visits.length){ alert('Queue empty'); return; }
    const r = await fetch(`${apiBase}/api/field/visits/batch`, {
      method:'POST',
      headers:{ 'Authorization': `Bearer ${token}`, 'Content-Type':'application/json' },
      body: JSON.stringify({ visits })
    });
    const j = await r.json();
    if(j?.ok){
      await clearQueue();
      await refreshQueue();
      alert('Synced: ' + j.saved);
    }else{
      alert('Sync failed');
    }
  }

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">Field Mobile</div>
          <div className="muted">Offline queue + GPS/time proof. Online: {String(online)}</div>
        </div>
        <div className="row">
          <a className="btn secondary" href="/">Back</a>
          <a className="btn secondary" href="/field/map">Offline Map</a>
          <button className="btn secondary" onClick={sync}>Sync</button>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="h1">New Visit</div>
        <div className="hr"/>
        <div className="grid" style={{gridTemplateColumns:'1fr 1fr', gap:12}}>
          <div>
            <div className="label">Asset ID</div>
            <input className="input" value={assetId} onChange={e=>setAssetId(e.target.value)} placeholder="Paste asset id"/>
          </div>
          <div>
            <div className="label">Severity hint (0..1)</div>
            <input className="input" type="number" min="0" max="1" step="0.05" value={severity} onChange={e=>setSeverity(parseFloat(e.target.value||'0.5'))}/>
          </div>
        </div>
        <div style={{marginTop:12}}>
          <div className="label">Notes</div>
          <textarea className="input" value={notes} onChange={e=>setNotes(e.target.value)} rows={4}/>
        </div>
        <div className="row" style={{marginTop:12}}>
          <button className="btn" onClick={addVisit}>Save Offline</button>
          <button className="btn secondary" onClick={refreshQueue}>Refresh Queue</button>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="h1">Offline Queue</div>
        <div className="hr"/>
        <div className="muted">{queue.length} item(s)</div>
        <pre style={{whiteSpace:'pre-wrap'}}>{JSON.stringify(queue.slice(0,5), null, 2)}</pre>
      </div>
    </div>
  );
}
