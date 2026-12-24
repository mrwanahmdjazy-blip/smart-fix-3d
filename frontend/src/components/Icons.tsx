import type { ReactNode } from "react";

const P: Record<string, ReactNode> = {
  home: <><path d="M3 10.5 12 3l9 7.5" /><path d="M5 9.5V21h14V9.5" /><path d="M9.5 21v-6h5v6" /></>,
  diagnose: <><circle cx="12" cy="12" r="8.5" /><circle cx="12" cy="12" r="3.2" /><path d="M12 1.8v3M12 19.2v3M1.8 12h3M19.2 12h3" /></>,
  cube: <><path d="m12 2.6 8.5 4.8v9.2L12 21.4l-8.5-4.8V7.4z" /><path d="m3.5 7.4 8.5 4.9 8.5-4.9M12 12.3v9.1" /></>,
  library: <><rect x="3" y="4" width="7" height="16" rx="1.5" /><rect x="14" y="4" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="6" rx="1.5" /></>,
  book: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5z" /><path d="M4 5.5v16M8 7.5h8M8 11h6" /></>,
  history: <><path d="M3.5 12a8.5 8.5 0 1 0 2.6-6.1L3.5 8.2" /><path d="M3.5 3.5v4.7h4.7M12 7.5V12l3 2" /></>,
  bot: <><rect x="4" y="8" width="16" height="12" rx="3" /><path d="M12 8V4M9 4h6" /><circle cx="9" cy="14" r="1.1" /><circle cx="15" cy="14" r="1.1" /><path d="M9 17.2h6M2 13v3M22 13v3" /></>,
  crown: <><path d="m3 7 4.5 5L12 5l4.5 7L21 7l-1.8 12H4.8z" /><path d="M5 22h14" /></>,
  user: <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>,
  settings: <><circle cx="12" cy="12" r="3.2" /><path d="M12 2.8v2.6M12 18.6v2.6M2.8 12h2.6M18.6 12h2.6M5.4 5.4l1.9 1.9M16.7 16.7l1.9 1.9M18.6 5.4l-1.9 1.9M7.3 16.7l-1.9 1.9" /></>,
  shield: <><path d="M12 2.8 20 6v6c0 4.6-3.3 8-8 9.3C7.3 20 4 16.6 4 12V6z" /><path d="m8.5 12 2.3 2.3 4.7-4.7" /></>,
  search: <><circle cx="11" cy="11" r="7" /><path d="m16.2 16.2 4.3 4.3" /></>,
  bell: <><path d="M6 9a6 6 0 0 1 12 0c0 5 2 6 2 6H4s2-1 2-6" /><path d="M10 19a2 2 0 0 0 4 0" /></>,
  logout: <><path d="M10 4H5v16h5M14.5 8l4 4-4 4M18.5 12H9" /></>,
  menu: <><path d="M4 7h16M4 12h16M4 17h16" /></>,
  close: <><path d="m6 6 12 12M18 6 6 18" /></>,
  check: <><path d="m4.5 12.5 5 5 10-11" /></>,
  alert: <><path d="M12 3 2.5 20h19z" /><path d="M12 9v4.5M12 16.8v.2" /></>,
  lock: <><rect x="4.5" y="10.5" width="15" height="10.5" rx="2" /><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3" /></>,
  upload: <><path d="M12 16V4M7.5 8.5 12 4l4.5 4.5" /><path d="M4 15.5V20h16v-4.5" /></>,
  image: <><rect x="3" y="4" width="18" height="16" rx="2.5" /><circle cx="8.5" cy="9.5" r="1.6" /><path d="m4 17 5-5 4 4 3-3 4 4" /></>,
  camera: <><path d="M4 7.5h3l1.5-2.5h7L17 7.5h3v12H4z" /><circle cx="12" cy="13.2" r="3.6" /></>,
  refresh: <><path d="M20 12a8 8 0 0 1-14.5 4.6M4 12a8 8 0 0 1 14.5-4.6" /><path d="M18.5 3v4.4h-4.4M5.5 21v-4.4h4.4" /></>,
  fullscreen: <><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" /></>,
  arrow: <><path d="M4 12h16M14 6l6 6-6 6" /></>,
  download: <><path d="M12 4v12M7.5 11.5 12 16l4.5-4.5" /><path d="M4 20h16" /></>,
  share: <><circle cx="6" cy="12" r="2.5" /><circle cx="18" cy="5.5" r="2.5" /><circle cx="18" cy="18.5" r="2.5" /><path d="m8.2 10.8 7.6-4.1M8.2 13.2l7.6 4.1" /></>,
  trash: <><path d="M4 7h16M9 7V4h6v3M6.5 7l1 14h9l1-14M10 11v6M14 11v6" /></>,
  globe: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" /></>,
  chevron: <><path d="m7 9.5 5 5 5-5" /></>,
  plus: <><path d="M12 5v14M5 12h14" /></>,
  send: <><path d="M21 3 3 10.5l7 2.5 2.5 7z" /><path d="m10 13 5.5-5.5" /></>,
  sparkles: <><path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" /><path d="m19 16 .8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z" /></>,
  info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v6M12 7.5v.2" /></>,
  card: <><rect x="2.5" y="5" width="19" height="14" rx="2.5" /><path d="M2.5 9.5h19M6 15h4" /></>,
  eye: <><path d="M2 12s3.8-7 10-7 10 7 10 7-3.8 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>,
  layers: <><path d="m12 3 9 5-9 5-9-5z" /><path d="m3 12 9 5 9-5M3 16l9 5 9-5" /></>,
  cut: <><circle cx="6" cy="6" r="2.5" /><circle cx="6" cy="18" r="2.5" /><path d="M8 8 20 19M8 16 20 5" /></>,
  scan: <><path d="M4 8V4h4M20 8V4h-4M4 16v4h4M20 16v4h-4M4 12h16" /></>,
  focus: <><circle cx="12" cy="12" r="3" /><path d="M12 3v4M12 17v4M3 12h4M17 12h4" /><circle cx="12" cy="12" r="8" /></>,
  chip: <><rect x="6" y="6" width="12" height="12" rx="2" /><path d="M9.5 9.5h5v5h-5zM9 2.5V6M15 2.5V6M9 18v3.5M15 18v3.5M2.5 9H6M2.5 15H6M18 9h3.5M18 15h3.5" /></>,
  phone: <><rect x="6.5" y="2.5" width="11" height="19" rx="2.5" /><path d="M10 5.5h4M10.5 18.5h3" /></>,
  laptop: <><rect x="4" y="4.5" width="16" height="11" rx="1.8" /><path d="M2 19h20M9 19l.8-2.5h4.4L15 19" /></>,
  car: <><path d="M4 15.5V12l2-5h12l2 5v3.5" /><path d="M2.5 15.5h19v3h-3v-2h-13v2h-3zM6.5 12h11" /><circle cx="7.5" cy="18.3" r="1.3" /><circle cx="16.5" cy="18.3" r="1.3" /></>,
  fridge: <><rect x="6" y="2.5" width="12" height="19" rx="2" /><path d="M6 10h12M9 6v2.2M9 12.5v3" /></>,
  wrench: <><path d="M14.5 6.5a4.5 4.5 0 0 0-5.8 5.8L3 18l3 3 5.7-5.7a4.5 4.5 0 0 0 5.8-5.8l-2.8 2.8-2.9-2.9z" /></>,
  key: <><circle cx="8" cy="15" r="4" /><path d="m11 12 9-9M16 7l3 3M18.5 4.5l2 2" /></>,
  mail: <><rect x="3" y="5" width="18" height="14" rx="2" /><path d="m4 7 8 6 8-6" /></>,
  clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3.5 2" /></>,
  users: <><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 5.2a3.5 3.5 0 0 1 0 6.6M18 14.5a5.5 5.5 0 0 1 3.5 5.5" /></>,
  database: <><ellipse cx="12" cy="5.5" rx="8" ry="3" /><path d="M4 5.5v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6M4 11.5v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6" /></>,
  activity: <><path d="M2.5 12h4l2.5-7 5 14 2.5-7h5" /></>,
  file: <><path d="M6 2.5h8l4 4v15H6z" /><path d="M14 2.5v4.5h4M9 12h6M9 16h6" /></>,
  compare: <><path d="M8 4 4 8l4 4M4 8h16M16 20l4-4-4-4M20 16H4" /></>,
  star: <><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z" /></>,
  zoomIn: <><circle cx="11" cy="11" r="7" /><path d="m16.2 16.2 4.3 4.3M8 11h6M11 8v6" /></>,
  zoomOut: <><circle cx="11" cy="11" r="7" /><path d="m16.2 16.2 4.3 4.3M8 11h6" /></>,
};

export type IconName = keyof typeof P;

export function Icon({ name, size = 18, className = "", strokeWidth = 1.8 }: { name: IconName; size?: number; className?: string; strokeWidth?: number }) {
  return (
    <svg className={`icon ${className}`} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {P[name]}
    </svg>
  );
}
