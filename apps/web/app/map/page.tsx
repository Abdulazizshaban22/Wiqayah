'use client';
import { useEffect, useMemo, useState } from 'react';
import dynamic from 'next/dynamic';
import Supercluster from 'supercluster';

const MapContainer = dynamic(() => import('react-leaflet').then(m => m.MapContainer), { ssr: false });
const TileLayer = dynamic(() => import('react-leaflet').then(m => m.TileLayer), { ssr: false });
const Marker = dynamic(() => import('react-leaflet').then(m => m.Marker), { ssr: false });
const Popup = dynamic(() => import('react-leaflet').then(m => m.Popup), { ssr: false });
const GeoJSON = dynamic(() => import('react-leaflet').then(m => m.GeoJSON), { ssr: false });
const CircleMarker = dynamic(() => import('react-leaflet').then(m => m.CircleMarker), { ssr: false });
const HeatLayer = dynamic(() => import('../../components/HeatLayer'), { ssr: false });

function toPointFeature(f:any){
  return {
    type: 'Feature',
    properties: { ...f.properties },
    geometry: { type:'Point', coordinates: f.geometry.coordinates }
  };
}

export default function MapPage(){
  const [token, setToken] = useState<string | null>(null);
  const [risk, setRisk] = useState<any>(null);
  const [zones, setZones] = useState<any>(null);
  const [env, setEnv] = useState<any>(null);
  const [visits, setVisits] = useState<any>(null);
  const [showVisits, setShowVisits] = useState(true);
  const [showHeat, setShowHeat] = useState(true);
  const [showClusters, setShowClusters] = useState(true);
  const [showEnv, setShowEnv] = useState(true);

  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
  },[]);

  useEffect(()=>{
    if(!token) return;
    const h = { 'Authorization': `Bearer ${token}` };
    Promise.all([
      fetch(`${apiBase}/api/geo/risk`, { headers:h }).then(r=>r.json()),
      fetch(`${apiBase}/api/geo/zones`, { headers:h }).then(r=>r.json()),
      fetch(`${apiBase}/api/geo/env_layers`, { headers:h }).then(r=>r.json()),
      fetch(`${apiBase}/api/geo/field_visits`, { headers:h }).then(r=>r.json()),
    ]).then(([r,z,e,v])=>{ setRisk(r); setZones(z); setEnv(e); setVisits(v); });
  },[token]);

  const points = useMemo(()=>{
    if(!risk?.features) return [];
    // Leaflet.heat expects [lat, lon, intensity]
    return risk.features.map((f:any)=>[f.geometry.coordinates[1], f.geometry.coordinates[0], Math.max(0.05, Number(f.properties.risk_score || 0))]);
  },[risk]);


  const visitCluster = useMemo(()=>{
    if(!visits?.features) return {clusters:[]};
    const pts = visits.features.map(toPointFeature);
    const idx = new Supercluster({ radius: 55, maxZoom: 17 });
    idx.load(pts as any);
    const clusters = idx.getClusters([-180,-85,180,85], 10);
    return {clusters};
  },[visits]);

  const clusterData = useMemo(()=>{
    if(!risk?.features) return {clusters:[], index:null as any};
    const pts = risk.features.map(toPointFeature);
    const idx = new Supercluster({ radius: 55, maxZoom: 17 });
    idx.load(pts as any);
    const clusters = idx.getClusters([-180,-85,180,85], 10);
    return {clusters, index: idx};
  },[risk]);

  if(!token){
    return <div className="container"><div className="card">ارجع للصفحة الرئيسية وسجّل دخول أولاً.</div></div>
  }

  return (
    <div className="container">
      <div className="row">
        <div>
          <div className="h1">GIS (Advanced)</div>
          <div className="muted">Heatmap + Clusters + Environmental overlays + risk-by-location</div>
        </div>
        <a className="btn secondary" href="/">رجوع</a>
      </div>

      <div className="card" style={{marginTop:16}}>
        <div className="row" style={{gap:10, flexWrap:'wrap'}}>
          <label className="badge" style={{cursor:'pointer'}}>
            <input type="checkbox" checked={showHeat} onChange={e=>setShowHeat(e.target.checked)} /> Heatmap
          </label>
          <label className="badge" style={{cursor:'pointer'}}>
            <input type="checkbox" checked={showClusters} onChange={e=>setShowClusters(e.target.checked)} /> Clusters
          </label>
          <label className="badge" style={{cursor:'pointer'}}>
            <input type="checkbox" checked={showEnv} onChange={e=>setShowEnv(e.target.checked)} /> Env overlays
          </label>
          <label className="badge" style={{cursor:'pointer'}}>
            <input type="checkbox" checked={showVisits} onChange={e=>setShowVisits(e.target.checked)} /> Field visits
          </label>
          <span className="muted">ملاحظة: Env layers حالياً Demo (يُستبدل ببيانات حقيقية).</span>
        </div>
      </div>

      <div className="card" style={{marginTop:16, height: '70vh', padding: 0}}>
        <div style={{height:'70vh', borderRadius: 18, overflow:'hidden'}}>
          <MapContainer center={[21.42, 40.45]} zoom={11} style={{height:'70vh', width:'100%'}}>
            <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
            {zones && <GeoJSON data={zones} />}
            {showEnv && env?.layers?.map((l:any)=>(
              <GeoJSON key={l.id} data={l.geojson} />
            ))}
            {showHeat && points.length > 0 && <HeatLayer points={points} radius={28} />}
            {!showClusters && risk && risk.features?.map((f:any)=>(
              <CircleMarker key={f.properties.id} center={[f.geometry.coordinates[1], f.geometry.coordinates[0]]} radius={6}>
                <Popup>
                  <div style={{fontWeight:700}}>{f.properties.name_ar}</div>
                  <div style={{opacity:0.8}}>{f.properties.name_en}</div>
                  <div style={{marginTop:6, fontSize:12}}>Risk: {Number(f.properties.risk_score || 0).toFixed(2)} | Sev: {f.properties.severity}</div>
                </Popup>
              </CircleMarker>
            ))}
            
            {showVisits && visitCluster.clusters?.map((c:any, idx:number)=>{
              const [lon, lat] = c.geometry.coordinates;
              const props = c.properties || {};
              const isCluster = !!props.cluster;
              const count = props.point_count || 1;
              if(isCluster){
                return (
                  <Marker key={'vC'+idx} position={[lat, lon]}>
                    <Popup>
                      <div style={{fontWeight:700}}>Field Cluster</div>
                      <div style={{opacity:0.8}}>Visits: {count}</div>
                    </Popup>
                  </Marker>
                );
              }
              return (
                <CircleMarker key={'vP'+idx} center={[lat, lon]} radius={6}>
                  <Popup>
                    <div style={{fontWeight:700}}>{props.name_ar || 'Visit'}</div>
                    <div style={{opacity:0.8}}>{props.name_en || ''}</div>
                    <div style={{marginTop:6, fontSize:12}}>Severity: {Number(props.severity_hint || 0).toFixed(2)}</div>
                  </Popup>
                </CircleMarker>
              );
            })}

            {showClusters && clusterData.clusters?.map((c:any, idx:number)=>{
              const [lon, lat] = c.geometry.coordinates;
              const props = c.properties || {};
              const isCluster = !!props.cluster;
              const count = props.point_count || 1;
              if(isCluster){
                return (
                  <Marker key={'c'+idx} position={[lat, lon]}>
                    <Popup>
                      <div style={{fontWeight:700}}>Cluster</div>
                      <div style={{opacity:0.8}}>Points: {count}</div>
                    </Popup>
                  </Marker>
                );
              }
              return (
                <CircleMarker key={'p'+idx} center={[lat, lon]} radius={6}>
                  <Popup>
                    <div style={{fontWeight:700}}>{props.name_ar}</div>
                    <div style={{opacity:0.8}}>{props.name_en}</div>
                    <div style={{marginTop:6, fontSize:12}}>Risk: {Number(props.risk_score || 0).toFixed(2)} | Sev: {props.severity}</div>
                  </Popup>
                </CircleMarker>
              );
            })}
          </MapContainer>
        </div>
      </div>
    </div>
  )
}
