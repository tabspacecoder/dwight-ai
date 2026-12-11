// Decoration behind the empty state: paper planes, desk icons, index cards and a fridge note.
// All of it is aria-hidden and ignores the pointer.
const ICONS = [
  { size: 92, at: { left: '3%', top: '9%' }, tone: 'accent', r: '-8deg', sw: 2.2,
    body: <><path d="M6 40H58V48H6Z" /><path d="M8 40C8 31 14 26 22 26H58V40" /><circle cx="14" cy="44" r="1.2" /></> },
  { size: 68, at: { left: '20%', top: '12%' }, tone: 'ink', r: '6deg', delay: '-3s', sw: 2.4,
    body: <><path d="M14 22H42V44A8 8 0 0 1 34 52H22A8 8 0 0 1 14 44Z" /><path d="M42 26H46A6 6 0 0 1 46 38H42" /><g className="steam"><path d="M22 10C19 13 25 15 22 18M31 10C28 13 34 15 31 18" /></g></> },
  { size: 88, at: { right: '4%', top: '8%' }, tone: 'accent', r: '7deg', delay: '-5s', sw: 2.2,
    body: <><path d="M16 56H40M28 56V38L40 20" /><path className="flick" d="M34 10L52 20L44 34L26 24Z" /><path d="M40 34V40" /></> },
  { size: 60, at: { right: '22%', top: '13%' }, tone: 'ink', r: '-12deg', delay: '-1.5s', sw: 2.6,
    body: <path d="M22 46V20A9 9 0 0 1 40 20V46A13 13 0 0 1 14 46V26" /> },
  { size: 86, at: { left: '3%', top: '80%' }, tone: 'ink', r: '-5deg', delay: '-4s', sw: 2.2,
    body: <><path d="M16 6H48V58H16Z" /><path d="M16 23H48M16 41H48" /><path d="M28 14H36M28 32H36M28 50H36" /></> },
  { size: 76, at: { left: '17%', top: '84%' }, tone: 'accent', r: '8deg', delay: '-2s', sw: 2.2,
    body: <><path d="M8 38H56V54H8Z" /><path className="ringer" d="M12 38C10 28 18 22 32 22C46 22 54 28 52 38" /><circle cx="24" cy="46" r="1.6" /><circle cx="32" cy="46" r="1.6" /><circle cx="40" cy="46" r="1.6" /></> },
  { size: 80, at: { right: '4%', top: '81%' }, tone: 'ink', r: '6deg', delay: '-6s', sw: 2.2,
    body: <><path d="M16 12H48V58H16Z" /><path d="M26 8H38V16H26Z" /><path d="M24 28H40M24 36H40M24 44H34" /></> },
  { size: 78, at: { left: '30%', top: '3%' }, tone: 'accent', r: '4deg', delay: '-7s', sw: 2.2,
    body: <><path d="M22 42H42L39 56H25Z" /><g className="sway"><path d="M32 42C32 30 22 26 18 18C28 18 32 28 32 42" /><path d="M32 42C32 32 40 26 46 22C44 32 38 38 32 42" /></g></> },
  { size: 84, at: { right: '29%', top: '4%' }, tone: 'ink', r: '-6deg', delay: '-8s', sw: 2.2,
    body: <><path d="M8 30H56V54H8Z" /><path d="M8 38H56" /><path d="M14 30V24H50V30" /><path d="M20 46H32" /></> },
]

const CARDS = [
  { at: { left: '1%', top: '24%' }, r: '-6deg', marks: ['100%', '80%', '55%'], hot: 2 },
  { at: { left: '1.5%', top: '56%' }, r: '5deg', marks: ['40%', '100%', '70%'], hot: -1, delay: '-2.5s' },
  { at: { right: '1%', top: '28%' }, r: '7deg', marks: ['40%', '100%', '65%'], hot: 2, delay: '-4s' },
  { at: { right: '1.5%', top: '60%' }, r: '-4deg', marks: ['100%', '75%'], hot: -1, delay: '-1s' },
]

function Plane({ top, width, height, color, opacity, delay, duration }) {
  return (
    <svg className="plane" viewBox="0 0 120 60" width={width} height={height} fill="none" stroke={color}
      strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round"
      style={{ top, opacity, animationDelay: delay, animationDuration: duration }}>
      <path d="M2 46C14 32 26 52 40 38C44 34 48 32 52 30" strokeDasharray="3 6" />
      <path d="M52 30L112 8L90 54L80 38Z" />
      <path d="M80 38L112 8" />
    </svg>
  )
}

export default function DeskDecor() {
  return (
    <div className="decor" aria-hidden="true">
      <Plane top="22%" width={120} height={60} color="#1f6f6b" opacity={0.34} />
      <Plane top="70%" width={96} height={48} color="#1c2330" opacity={0.22} delay="-9s" duration="21s" />
      {ICONS.map((icon, index) => (
        <svg key={index} className={`dec ${icon.tone}`} viewBox="0 0 64 64" width={icon.size} height={icon.size}
          fill="none" stroke="currentColor" strokeWidth={icon.sw} strokeLinecap="round" strokeLinejoin="round"
          style={{ ...icon.at, '--r': icon.r, animationDelay: icon.delay }}>
          {icon.body}
        </svg>
      ))}
      <div className="note" style={{ right: '1.5%', top: '82%' }}>Whoever took my yoghurt: I know.</div>
      {CARDS.map((card, index) => (
        <div key={index} className="deco-card" style={{ ...card.at, '--r': card.r, animationDelay: card.delay }}>
          <span className="eyebrow">TRANSCRIPT</span>
          {card.marks.map((width, line) => (
            <i key={line} className={line === card.hot ? 'hot' : ''} style={{ width }} />
          ))}
        </div>
      ))}
    </div>
  )
}
