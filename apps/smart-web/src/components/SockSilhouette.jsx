// Simple sock illustration tinted with the product colour (used when no photo is available).
export default function SockSilhouette({ color = "#888", title }) {
  return (
    <svg viewBox="0 0 200 160" className="sock-art" role="img" aria-label={title}>
      <title>{title}</title>
      <g transform="translate(46 8)">
        <path d="M18 0h46v78c0 10 4 14 12 22l22 22c10 10 4 26-10 26H34c-18 0-28-14-24-30l8-34z" fill={color} stroke="rgba(16,24,40,0.35)" strokeWidth="3" strokeLinejoin="round" />
        <rect x="18" y="0" width="46" height="16" rx="3" fill="rgba(255,255,255,0.35)" />
        <path d="M18 30h46M18 40h46" stroke="rgba(255,255,255,0.3)" strokeWidth="3" />
      </g>
    </svg>
  );
}
