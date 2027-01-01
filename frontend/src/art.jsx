// Decorative illustrations. All hidden from screen readers.

export const Logo = () => (
  <svg className="logo" viewBox="0 0 56 56" aria-hidden="true">
    <defs>
      <linearGradient id="logo-g" x1="0" y1="0" x2="1" y2="1">
        <stop stopColor="#a78bfa" /><stop offset="1" stopColor="#5b21b6" />
      </linearGradient>
    </defs>
    <path d="M10 2h22l12 12v32a6 6 0 0 1-6 6H10a6 6 0 0 1-6-6V8a6 6 0 0 1 6-6z" fill="url(#logo-g)" />
    <path d="M32 2l12 12H36a4 4 0 0 1-4-4z" fill="#ddd6fe" />
    <path d="M12 20h14M12 27h9" stroke="#fff" strokeWidth="3" strokeLinecap="round" opacity=".7" />
    <circle cx="34" cy="34" r="10" fill="#24124f" stroke="#fff" strokeWidth="3.5" />
    <circle cx="34" cy="34" r="4" fill="#a78bfa" />
    <path d="M42 42l9 9" stroke="#a78bfa" strokeWidth="5" strokeLinecap="round" />
  </svg>
);

const STAR = "M0-10C1.5-3 3-1.5 10 0 3 1.5 1.5 3 0 10-1.5 3-3 1.5-10 0-3-1.5-1.5-3 0-10z";

export const HeroArt = () => (
  <svg className="hero-art" viewBox="0 0 300 180" aria-hidden="true">
    <path d="M0 180L58 118H190L300 180z" fill="#6d8df5" opacity=".55" />
    <path d="M30 180L74 132H240L300 166V180z" fill="#7c3aed" opacity=".45" />
    <g className="float">
      <g transform="rotate(7 150 90)">
        <rect x="104" y="18" width="104" height="142" rx="9" fill="#fff" />
        <text x="156" y="48" textAnchor="middle" fontSize="18" fontWeight="800" fill="#1e1147">RESUME</text>
        <path d="M120 60h72" stroke="#ddd6fe" strokeWidth="5" strokeLinecap="round" />
        {[82, 118].map((y, i) => (
          <g key={y}>
            <path d={`M140 ${y}h50M140 ${y + 11}h34`} stroke="#c4b5fd" strokeWidth="5" strokeLinecap="round" />
            <path className="draw" style={{ "--i": i }} d={`M116 ${y + 3}l5 6 10-12`} pathLength="1" fill="none" stroke="#16a34a" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
          </g>
        ))}
      </g>
    </g>
    <g className="float float-late">
      {[[34, "#7c3aed"], [25, "#fff"], [17, "#7c3aed"], [9, "#fff"], [4, "#5b21b6"]].map(([r, fill]) => (
        <circle key={r} cx="234" cy="128" r={r} fill={fill} />
      ))}
      <path className="arrow" d="M234 128l34-34m-2-10v12h12l10-10h-12v-12z" fill="#4f6ef7" stroke="#3b4fd0" strokeWidth="3" strokeLinejoin="round" />
    </g>
    {[[56, 40, 1.3, "#fff"], [232, 26, 1, "#a855f7"], [262, 54, .7, "#fff"], [84, 84, .6, "#fff"]].map(([x, y, s, fill], i) => (
      <g key={x} transform={`translate(${x} ${y}) scale(${s})`}><path className="twinkle" style={{ "--i": i }} d={STAR} fill={fill} /></g>
    ))}
  </svg>
);

export const TrendArt = () => (
  <svg className="trend-art" viewBox="0 0 120 90" aria-hidden="true">
    <path d="M8 90V76L36 48l18 14L104 10V90z" fill="#8b5cf6" opacity=".25" />
    <path className="draw draw-slow" d="M8 76L36 48l18 14L102 12" pathLength="1" fill="none" stroke="#8b5cf6" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M84 8l24-4-4 24z" fill="#8b5cf6" />
  </svg>
);

export const Robot = () => (
  <svg className="robot float" viewBox="0 0 130 140" aria-hidden="true">
    <path d="M65 24V10" stroke="#c4b5fd" strokeWidth="4" /><circle className="blink-light" cx="65" cy="8" r="6" fill="#fff" />
    <rect x="18" y="44" width="12" height="24" rx="6" fill="#a78bfa" /><rect x="100" y="44" width="12" height="24" rx="6" fill="#a78bfa" />
    <rect x="25" y="22" width="80" height="66" rx="28" fill="#f5f3ff" />
    <rect x="35" y="36" width="60" height="38" rx="18" fill="#1e1147" />
    <g className="eyes" fill="#67e8f9"><ellipse cx="53" cy="53" rx="5" ry="7" /><ellipse cx="77" cy="53" rx="5" ry="7" /></g>
    <path d="M59 65q6 5 12 0" stroke="#67e8f9" strokeWidth="2.5" fill="none" strokeLinecap="round" />
    <path d="M34 140v-22a24 24 0 0 1 24-24h14a24 24 0 0 1 24 24v22z" fill="#ddd6fe" />
    <path d="M10 104h68l10 36H20z" fill="#312e81" /><circle cx="48" cy="121" r="4" fill="#c4b5fd" />
  </svg>
);
