// Small inline icon set (24x24, stroke based, inherits currentColor). Decorative: aria-hidden.
const PATHS = {
  cart: "M3 4h2l2.4 11h10.2l2-8H6.2M9 20a1 1 0 100-2 1 1 0 000 2zm9 0a1 1 0 100-2 1 1 0 000 2z",
  user: "M12 12a4 4 0 100-8 4 4 0 000 8zm-7 8a7 7 0 0114 0",
  sun: "M12 17a5 5 0 100-10 5 5 0 000 10zM12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4l1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4m11.4-11.4l1.4-1.4",
  moon: "M20 14.5A8 8 0 019.5 4 8 8 0 1020 14.5z",
  access: "M12 5a1.5 1.5 0 100-3 1.5 1.5 0 000 3zM5 8l7 1.5L19 8M12 9.5V14m0 0l-3 7m3-7l3 7",
  globe: "M12 21a9 9 0 100-18 9 9 0 000 18zM3 12h18M12 3c2.5 2.5 3.5 5.5 3.5 9s-1 6.5-3.5 9c-2.5-2.5-3.5-5.5-3.5-9S9.500 5.500 12 3z",
  volume: "M4 9v6h4l5 4V5L8 9H4zm13 0a4 4 0 010 6m2.5-9a8 8 0 010 12",
  mute: "M4 9v6h4l5 4V5L8 9H4zm13 1l5 5m0-5l-5 5",
  camera: "M4 8h3l2-2.5h6L17 8h3v11H4V8zm8 9a3.500 3.500 0 100-7 3.500 3.500 0 000 7z",
  video: "M3 7h12v10H3V7zm12 3.500l6-3v9l-6-3",
  mountain: "M2 20l7-12 4 6 3-4 6 10H2z",
  flag: "M5 21V4m0 0h12l-2 4 2 4H5",
  studio: "M12 3l9 5v8l-9 5-9-5V8l9-5zm0 8l9-5M12 11v10M12 11L3 6",
  road: "M8 3L5 21M16 3l3 18M12 4v3m0 4v3m0 4v3",
  truck: "M2 6h12v10H2V6zm12 4h4l3 3v3h-7V10zM6.500 19a1.500 1.500 0 100-3 1.500 1.500 0 000 3zm11 0a1.500 1.500 0 100-3 1.500 1.500 0 000 3z",
  shield: "M12 3l8 3v6c0 4.500-3.200 8-8 9-4.800-1-8-4.500-8-9V6l8-3zm-3 9l2.200 2.200L15.500 10",
  returnBox: "M4 8l8-4 8 4v8l-8 4-8-4V8zm0 0l8 4m0 0l8-4m-8 4v8",
  star: "M12 3l2.700 5.600 6.100.9-4.400 4.300 1 6.100L12 17l-5.400 2.900 1-6.100L3.200 9.500l6.100-.9L12 3z",
  gain: "M5 12.500l4.500 4.500L19 7",
  tool: "M14.500 6.500a4 4 0 005 5L20 12l-8 8a2.800 2.800 0 01-4-4l8-8-1.500-1.500zM16 4l4 4",
  list: "M9 6h12M9 12h12M9 18h12M4 6h.01M4 12h.01M4 18h.01",
  spark: "M12 3l1.800 5.200L19 10l-5.200 1.800L12 17l-1.800-5.200L5 10l5.200-1.800L12 3zm7 12l.8 2.200L22 18l-2.200.8L19 21l-.8-2.200L16 18l2.200-.8L19 15z",
  chat: "M4 5h16v11H9l-5 4V5z",
  link: "M10 14a4 4 0 005.700 0l3-3a4 4 0 00-5.700-5.700l-1 1M14 10a4 4 0 00-5.700 0l-3 3a4 4 0 005.700 5.700l1-1",
  gauge: "M4 17a8 8 0 1116 0M12 17l4-5",
  box: "M4 8l8-4 8 4v8l-8 4-8-4V8zm8 4v8M4 8l8 4 8-4",
  wrench: "M14.500 6.500a4 4 0 005 5L20 12l-8 8a2.800 2.800 0 01-4-4l8-8-1.500-1.500z",
  expand: "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5",
  rotate: "M4 12a8 8 0 0113.700-5.600L20 8.500M20 4v4.500h-4.500M20 12a8 8 0 01-13.700 5.600L4 15.500M4 20v-4.500h4.500",
  pin: "M12 21s-6-5.500-6-10a6 6 0 1112 0c0 4.500-6 10-6 10zm0-8a2 2 0 100-4 2 2 0 000 4z",
  helmet: "M3 15a9 9 0 0118 0v2H3v-2zm2 0a7 7 0 0114 0M12 5v4m-4 8v-3m8 3v-3",
  light: "M9 18h6m-5 3h4m-5-6a6 6 0 118 0c-.8.8-1 1.4-1 2h-6c0-.6-.2-1.2-1-2z",
  lock: "M5 11h14v10H5zM8 11V7a4 4 0 118 0v4m-4 4v2",
  tire: "M12 3a9 9 0 100 18 9 9 0 000-18zM12 7v10M7 12h10M5.6 5.6l12.8 12.8M18.4 5.6L5.6 18.4",
  shoe: "M3 15h4l2-5 3 2.5a7 7 0 004.5 1.5H21v5H3v-4zm6-5l1-3",
  shirt: "M8 4l4 2 4-2 4 3-2 4-2-1v10H8V10l-2 1-2-4 4-3z",
  racket: "M6 4c2-2 5-1 8 2s4 6 2 8-5 1-8-2-4-6-2-8zm9 10l5 5M8 7l5 5m-6-2l5-5",
};

export default function Icon({ name, size = 18, className = "" }) {
  const d = PATHS[name];
  if (!d) return null;
  return (
    <svg className={`icon ${className}`} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      <path d={d} />
    </svg>
  );
}
