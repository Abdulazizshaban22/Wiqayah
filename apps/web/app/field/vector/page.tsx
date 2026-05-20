'use client';
import { useEffect, useMemo, useState } from 'react';

type Pack = { name:string; region:string; version:string; bytes:number; };

export default function FieldVector(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token, setToken] = useState<string|null>(null);
  const [packs, setPacks] = useState<Pack[]>([]);
  const [active, setActive] = useState<Record<string,string>>({});
  const [region, setRegion] = useState<string>('');
  const [selected, setSelected] = useState<string>('');
  const [status, setStatus] = useState<string>('');

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
  },[]);

  async function load(){
    if(!token) return;
    const r = await fetch(`${apiBase}/api/vectorpacks/manifest`, { headers:{ 'Authorization': `Bearer ${token}` }});
    const d = await r.json();
    setPacks(d.packs||[]);
    setActive(d.active||{});
    const firstRegion = (d.packs?.[0]?.region) || '';
    setRegion(d.active ? (Object.keys(d.active)[0] || firstRegion) : firstRegion);
  }

  useEffect(()=>{ if(token) load(); },[token]);

  const regions = useMemo(()=>{
    const s = new Set<string>();
    packs.forEach(p=>s.add(p.region));
    return Array.from(s).sort();
  },[packs]);

  const regionPacks = useMemo(()=>{
    const list = packs.filter(p=>p.region===region).sort((a,b)=> (a.version>b.version?-1:1));
    const act = active?.[region];
    const def = act || (list[0]?.name || '');
    setSelected(def);
    return list;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  },[region, packs, JSON.stringify(active)]);

  async function cacheOfflineAssets(){
    // cache local style + glyphs/sprites folder (if present) for offline-complete
    setStatus('Caching offline style/glyphs/sprites...');
    const cache = await caches.open('wiqayah-offline-style-v1');
    const urls = [
      `/offline/styles/wiqayah_offline_style.json`,
      `/offline/sprites/sprite.json`,
      `/offline/sprites/sprite.png`,
    ];
    await Promise.all(urls.map(u=>cache.add(u).catch(()=>null)));
    setStatus('Offline style cached. (Add glyphs/sprites to /public/offline then refresh.)');
  }

  async function cacheFullPack(){
    if(!token || !selected) return;
    setStatus('Downloading full PMTiles for offline use...');
    const url = `${apiBase}/api/vectorpacks/full/${selected}`;
    const res = await fetch(url, { headers:{ 'Authorization': `Bearer ${token}` }});
    if(!res.ok){ setStatus('Download failed'); return; }
    const cache = await caches.open('wiqayah-vectorpacks-v2');
    await cache.put(url, res.clone());
    setStatus('Cached full PMTiles (offline-ready).');
  }

  async function activate(){
    if(!token || !selected || !region) return;
    setStatus('Activating pack for region...');
    const r = await fetch(`${apiBase}/api/vectorpacks/activate`, {
      method:'POST',
      headers:{ 'Authorization': `Bearer ${token}`, 'Content-Type':'application/json' },
      body: JSON.stringify({ region, name: selected })
    });
    const d = await r.json();
    if(d.ok){ await load(); setStatus('Activated.'); }
    else setStatus(`Activate failed: ${d.error||'unknown'}`);
  }

  function openMap(){
    if(!selected) return;
    window.location.href = `/field/vector/view?pack=${encodeURIComponent(selected)}`;
  }

  if(!token){
    return <div className="container"><div className="card">ارجع للصفحة الرئيسية وسجّل دخول أولاً.</div></div>
  }

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">Offline Vector Packs</div>
          <div className="muted">PMTiles + MapLibre — multi-region packs + versioning</div>
        </div>
        <div className="row">
          <a className="btn secondary" href="/field">Back</a>
          <a className="btn secondary" href="/map">GIS</a>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="h1">Region</div>
        <select className="input" value={region} onChange={e=>setRegion(e.target.value)}>
          {regions.map(r=>(<option key={r} value={r}>{r}</option>))}
        </select>

        <div className="h1" style={{marginTop:12}}>Packs</div>
        <select className="input" value={selected} onChange={e=>setSelected(e.target.value)}>
          {regionPacks.map(p=>(<option key={p.name} value={p.name}>
            {p.name} — v{p.version} — {Math.round((p.bytes||0)/1024/1024)}MB {active?.[region]===p.name?'(ACTIVE)':''}
          </option>))}
        </select>

        <div className="row" style={{marginTop:10, flexWrap:'wrap'}}>
          <button className="btn" onClick={cacheFullPack} disabled={!selected}>Cache Pack</button>
          <button className="btn secondary" onClick={openMap} disabled={!selected}>Open Map</button>
          <button className="btn secondary" onClick={cacheOfflineAssets}>Cache Offline Style</button>
          <button className="btn secondary" onClick={activate} disabled={!selected || !region}>Activate (Admin)</button>
          <span className="muted">{status}</span>
        </div>

        <div className="muted" style={{marginTop:8}}>
          ضع ملفات <b>*.pmtiles</b> داخل <code>data/vectorpacks/</code> باسم <code>region__vX.pmtiles</code>.
          ثم شغّل <b>Activate</b> لتحديد النسخة النشطة لكل منطقة.
        </div>
      </div>
    </div>
  );
}
