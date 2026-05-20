'use client';
import { useEffect } from 'react';
import { useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet.heat';

type Pt = [number, number, number?]; // lat, lon, intensity

export default function HeatLayer({ points, radius=25 }: { points: Pt[], radius?: number }){
  const map = useMap();
  useEffect(()=>{
    if(!map) return;
    // @ts-ignore
    const layer = (L as any).heatLayer(points, { radius });
    layer.addTo(map);
    return ()=>{ map.removeLayer(layer); };
  }, [map, JSON.stringify(points), radius]);
  return null;
}
