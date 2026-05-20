'use client';
import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import { Protocol, PMTiles } from 'pmtiles';
import 'maplibre-gl/dist/maplibre-gl.css';

export default function VectorView(){
  const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8085';
  const ref = useRef<HTMLDivElement|null>(null);
  const [token, setToken] = useState<string|null>(null);
  const [pack, setPack] = useState<string>('');

  useEffect(()=>{
    const t = sessionStorage.getItem('wiqayah_token');
    if(t) setToken(t);
    const url = new URL(window.location.href);
    setPack(url.searchParams.get('pack') || '');
  },[]);

  useEffect(()=>{
    if(!ref.current || !token || !pack) return;

    const protocol = new Protocol();
    maplibregl.addProtocol('pmtiles', protocol.tile);

    const pmUrl = `${apiBase}/api/vectorpacks/${pack}`;
    const p = new PMTiles(pmUrl);
    protocol.add(p);

    (async ()=>{
      // load local offline style and inject pmtiles url
      let style:any = await fetch('/offline/styles/wiqayah_offline_style.json').then(r=>r.json());
      const s = JSON.stringify(style).replace('pmtiles://LOCAL_PM_URL', `pmtiles://${pmUrl}`);
      style = JSON.parse(s);

      const map = new maplibregl.Map({
        container: ref.current!,
        style,
        center: [40.45, 21.42],
        zoom: 12
      });

      map.addControl(new maplibregl.NavigationControl(), 'top-right');

      // NOTE: glyphs/sprites paths are local (/offline/*). If not present, labels may be limited.
      return ()=>{ try{ map.remove(); }catch(e){} };
    })();

  },[token, pack]);

  return (
    <div style={{height:'100vh', width:'100vw'}}>
      <div style={{position:'absolute', top:12, left:12, zIndex:10, display:'flex', gap:8}}>
        <a className="btn secondary" href="/field/vector">Back</a>
        <a className="btn secondary" href="/field/vector">Packs</a>
      </div>
      <div ref={ref} style={{height:'100%', width:'100%'}}/>
    </div>
  );
}
