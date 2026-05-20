import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Wiqayah Platform',
  description: 'Gov-grade monitoring + risk + evidence packs',
  manifest: '/manifest.webmanifest',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ar" dir="rtl">
      <body>{children}<script dangerouslySetInnerHTML={{__html: `(function(){try{if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js');}}catch(e){}})();`}}></script></body>
    </html>
  );
}
