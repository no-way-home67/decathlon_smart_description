// Small side-view drawing used on catalogue cards (colour = the product's colour).
export default function BikeSilhouette({ kind = "gravel", color = "#888", title }) {
  const mtb = kind === "mtb_hardtail" || kind === "mtb_full";
  const step = kind === "city" || kind === "trekking_step";
  const suspended = mtb || kind.startsWith("trekking");
  const r = mtb ? 34 : 33;
  const tyre = mtb ? 7 : kind === "road" ? 3 : 5;
  const rear = [48, 82];
  const front = [152, 82];
  const bb = [92, 86];
  const seat = [80, 40];
  const head = [138, 38];
  const headLow = [141, 52];
  return (
    <svg viewBox="0 0 200 130" role="img" aria-label={title} className="bike-svg">
      <ellipse cx="100" cy="122" rx="86" ry="5" fill="rgba(16,24,40,.08)" />
      {[rear, front].map(([x, y]) => (
        <g key={x}>
          <circle cx={x} cy={y} r={r} fill="none" stroke="#1d1f22" strokeWidth={tyre} />
          <circle cx={x} cy={y} r={r - tyre - 2} fill="none" stroke="#9aa1aa" strokeWidth="1" />
          <circle cx={x} cy={y} r="3" fill="#1d1f22" />
        </g>
      ))}
      <g stroke={color} strokeWidth="5" strokeLinecap="round" fill="none">
        <line x1={bb[0]} y1={bb[1]} x2={seat[0]} y2={seat[1]} />
        <line x1={bb[0]} y1={bb[1]} x2={headLow[0]} y2={headLow[1]} />
        {step ? <path d={`M${headLow[0]} ${headLow[1] + 2} Q 112 70 86 70`} /> : <line x1={seat[0] + 1} y1={seat[1] + (mtb ? 10 : 2)} x2={head[0]} y2={head[1] + 2} />}
        <line x1={bb[0]} y1={bb[1]} x2={rear[0]} y2={rear[1]} />
        <line x1={seat[0] + 1} y1={seat[1] + (mtb ? 14 : 4)} x2={rear[0]} y2={rear[1]} />
        <line x1={head[0]} y1={head[1]} x2={headLow[0]} y2={headLow[1]} strokeWidth="6" />
      </g>
      <line x1={headLow[0]} y1={headLow[1]} x2={front[0]} y2={front[1]} stroke={suspended ? "#c9a960" : "#2a2c30"} strokeWidth={mtb ? 6 : 4} strokeLinecap="round" />
      {kind === "mtb_full" && <line x1="88" y1="60" x2="106" y2="50" stroke="#c0141c" strokeWidth="6" strokeLinecap="round" />}
      <line x1={seat[0]} y1={seat[1]} x2={seat[0] - 4} y2={seat[1] - 12} stroke="#1d1f22" strokeWidth="3" />
      <path d={`M${seat[0] - 18} ${seat[1] - 13} h 24`} stroke="#1d1f22" strokeWidth="5" strokeLinecap="round" />
      <line x1={head[0]} y1={head[1]} x2={head[0] + 6} y2={head[1] - (kind === "city" ? 14 : 4)} stroke="#1d1f22" strokeWidth="3" />
      {kind === "road" || kind === "gravel" ? (
        <path d={`M${head[0] + 6} ${head[1] - 4} q 12 0 10 12 q -2 6 -8 4`} stroke="#1d1f22" strokeWidth="3" fill="none" />
      ) : kind === "city" ? (
        <path d={`M${head[0] + 6} ${head[1] - 14} q 8 2 -8 6`} stroke="#9aa1aa" strokeWidth="3" fill="none" />
      ) : (
        <line x1={head[0] + 2} y1={head[1] - 4} x2={head[0] + 12} y2={head[1] - 6} stroke="#1d1f22" strokeWidth="3" />
      )}
      <circle cx={bb[0]} cy={bb[1]} r="7" fill="none" stroke="#1d1f22" strokeWidth="2.5" />
      {kind === "city" && <path d={`M${rear[0] - 30} ${rear[1] - 30} A 36 36 0 0 1 ${rear[0] + 22} ${rear[1] - 36}`} stroke={color} strokeWidth="3" fill="none" />}
    </svg>
  );
}
