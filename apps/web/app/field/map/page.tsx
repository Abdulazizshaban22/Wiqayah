'use client';
import { useEffect, useMemo, useState } from 'react';
import dynamic from 'next/dynamic';
import Supercluster from 'supercluster';

const MapContainer = dynamic(() => import('react-leaflet').then(m => m.MapContainer), { ssr: false });
const TileLayer = dynamic(() => import('react-leaflet').then(m => m.TileLayer), { ssr: false });
const CircleMarker = dynamic(() => import('react-leaflet').then(m => m.CircleMarker), { ssr: false });
const Popup = dynamic(() => import('react-leaflet').then(m => m.Popup), { ssr: false });

function lngLatToTile(lon:number, lat:number, z:number){
  const n = Math.pow(2, z);
  const xtile = Math.floor((lon + 180) / 360 * n);
  const latRad = lat * Math.PI / 180;
  const ytile = Math.floor((1 - Math.log(Math.tan(latRad) + 1/Math.cos(latRad)) / Math.PI) / 2 * n);
  return {x: xtile, y: ytile};
}

function tileRangeForBBox(bbox:{minLat:number,minLon:number,maxLat:number,maxLon:number}, z:number){
  const a = lngLatToTile(bbox.minLon, bbox.maxLat, z);
  const b = lngLatToTile(bbox.maxLon, bbox.minLat, z);
  return {minX: Math.min(a.x,b.x), maxX: Math.max(a.x,b.x), minY: Math.min(a.y,b.y), maxY: Math.max(a.y,b.y)};
}

export default function FieldMap(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const [token, setToken] = useState<string | null>(null);
  const [visits, setVisits] = useState<any>(null);
  const [bbox, setBbox] = useState({minLat:21.33,minLon:40.35,maxLat:21.49,maxLon:40.55});
  const [zmin, setZmin] = useState(12);
  const [zmax, setZmax] = useState(15);
  const [status, setStatus] = useState<string>('');

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
  },[]);

  useEffect(()=>{
    if(!token) return;
    fetch(`${apiBase}/api/geo/field_visits`, { headers:{ 'Authorization': `Bearer ${token}` }})
      .then(r=>r.json()).then(setVisits);
  },[token]);

  const clusterData = useMemo(()=>{
    if(!visits?.features) return {clusters:[]};
    const pts = visits.features.map((f:any)=>({
      type:'Feature',
      properties:{...f.properties},
      geometry:{type:'Point', coordinates: f.geometry.coordinates}
    }));
    const idx = new Supercluster({ radius: 55, maxZoom: 17 });
    idx.load(pts as any);
    const clusters = idx.getClusters([-180,-85,180,85], 12);
    return {clusters};
  },[visits]);

  async function cachePack(){
    if(!token){ alert('Sign in first'); return; }
    setStatus('Caching...');
    let fetched = 0;
    try{
      for(let z=zmin; z<=zmax; z++){
        const r = tileRangeForBBox(bbox, z);
        for(let x=r.minX; x<=r.maxX; x++){
          for(let y=r.minY; y<=r.maxY; y++){
            const url = `${apiBase}/api/tiles/${z}/${x}/${y}.png`;
            await fetch(url, { headers:{ 'Authorization': `Bearer ${token}` }});
            fetched += 1;
            if(fetched % 50 === 0) setStatus(`Cached ${fetched} tiles...`);
          }
        }
      }
      setStatus(`Done. Cached ${fetched} tiles. You can go offline and the map will still render within this bbox.`);
    }catch(e:any){
      setStatus('Caching failed');
    }
  }

  if(!token){
    return <div className="container"><div className="card">ارجع للصفحة الرئيسية وسجّل دخول أولاً.</div></div>
  }

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">Field Offline Map</div>
          <div className="muted">MBTiles tiles via API + Service Worker tile cache (Offline Packs)</div>
        </div>
        <div className="row">
          <a className="btn secondary" href="/field">Back</a>
          <a className="btn secondary" href="/map">GIS</a>
        </div>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="h1">Offline Pack</div>
        <div className="muted">حدد bbox ثم Cache. (ملاحظة: يلزم وجود MBTiles على السيرفر أو ستحصل 404).</div>
        <div className="grid" style={{gridTemplateColumns:'repeat(4,1fr)', gap:10, marginTop:10}}>
          <input className="input" value={bbox.minLat} onChange={e=>setBbox({...bbox, minLat: parseFloat(e.target.value)})} placeholder="minLat"/>
          <input className="input" value={bbox.minLon} onChange={e=>setBbox({...bbox, minLon: parseFloat(e.target.value)})} placeholder="minLon"/>
          <input className="input" value={bbox.maxLat} onChange={e=>setBbox({...bbox, maxLat: parseFloat(e.target.value)})} placeholder="maxLat"/>
          <input className="input" value={bbox.maxLon} onChange={e=>setBbox({...bbox, maxLon: parseFloat(e.target.value)})} placeholder="maxLon"/>
        </div>
        <div className="grid" style={{gridTemplateColumns:'1fr 1fr', gap:10, marginTop:10}}>
          <input className="input" value={zmin} onChange={e=>setZmin(parseInt(e.target.value||'12'))} placeholder="zmin"/>
          <input className="input" value={zmax} onChange={e=>setZmax(parseInt(e.target.value||'15'))} placeholder="zmax"/>
        </div>
        <div className="row" style={{marginTop:10}}>
          <button className="btn" onClick={cachePack}>Cache Offline Pack</button>
          <span className="muted">{status}</span>
        </div>
      </div>

      <div className="card" style={{marginTop:16, height:'65vh', padding:0}}>
        <div style={{height:'65vh', borderRadius:18, overflow:'hidden'}}>
          <MapContainer center={[21.42, 40.45]} zoom={13} style={{height:'65vh', width:'100%'}}>
            <TileLayer url={`${apiBase}/api/tiles/{z}/{x}/{y}.png`} />
            {clusterData.clusters?.map((c:any, idx:number)=>{
              const [lon, lat] = c.geometry.coordinates;
              const props = c.properties || {};
              const isCluster = !!props.cluster;
              const count = props.point_count || 1;
              if(isCluster){
                return (
                  <CircleMarker key={'c'+idx} center={[lat, lon]} radius={10}>
                    <Popup><b>Field cluster</b><div>Points: {count}</div></Popup>
                  </CircleMarker>
                );
              }
              return (
                <CircleMarker key={'p'+idx} center={[lat, lon]} radius={6}>
                  <Popup>
                    <div style={{fontWeight:700}}>{props.name_ar || 'Visit'}</div>
                    <div style={{opacity:0.8}}>{props.name_en || ''}</div>
                    <div style={{marginTop:6, fontSize:12}}>Severity: {Number(props.severity_hint||0).toFixed(2)} | Acc: {Number(props.accuracy_m||0).toFixed(1)}m</div>
                  </Popup>
                </CircleMarker>
              );
            })}
          </MapContainer>
        </div>
      </div>
    </div>
  );
}
