import badges from './art/props/badges.webp'
import beets from './art/props/beets.webp'
import beetsLoop from './art/props/beets-loop.webp'
import jello from './art/props/jello-stapler.webp'
import mug from './art/props/mug.webp'
import nameplate from './art/props/nameplate.webp'
import paper from './art/props/paper.webp'
import pretzel from './art/props/pretzel.webp'
import schruteBuck from './art/props/schrute-buck.webp'
import trophy from './art/props/trophy.webp'

// Office-flavoured stickers drifting behind the empty state, in the side margins of the 720 px column.
// `width` is the full-size width in px; the styles scale it down as the window narrows.
// All of it is aria-hidden and ignores the pointer.
const PROPS = [
  { src: jello, width: 150, at: { left: '1.5%', top: '12%' }, r: '-6deg' },
  { src: badges, width: 150, at: { left: '2%', top: '31%' }, r: '4deg', delay: '-3s' },
  { src: beets, loop: beetsLoop, width: 92, at: { left: '9%', top: '43%' }, r: '-5deg', delay: '-5s' },
  { src: paper, width: 130, at: { left: '1.5%', top: '62%' }, r: '5deg', delay: '-2s' },
  { src: pretzel, width: 120, at: { left: '7%', top: '80%' }, r: '-8deg', delay: '-6s' },
  { src: trophy, width: 84, at: { right: '2.5%', top: '11%' }, r: '7deg', delay: '-4s' },
  { src: mug, width: 112, at: { right: '1.5%', top: '29%' }, r: '-5deg', delay: '-1s' },
  { src: nameplate, width: 150, at: { right: '1.5%', top: '52%' }, r: '5deg', delay: '-7s' },
  { src: schruteBuck, width: 146, at: { right: '2%', top: '72%' }, r: '-4deg', delay: '-2.5s' },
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
      {PROPS.map((prop) => {
        const style = { ...prop.at, '--w': prop.width, '--r': prop.r, animationDelay: prop.delay }
        // A prop with a loop plays it, and shows its matching still for people who prefer reduced motion.
        return prop.loop ? (
          <picture key={prop.src}>
            <source media="(prefers-reduced-motion: reduce)" srcSet={prop.src} />
            <img className="prop" src={prop.loop} alt="" draggable="false" style={style} />
          </picture>
        ) : (
          <img key={prop.src} className="prop" src={prop.src} alt="" draggable="false" style={style} />
        )
      })}
    </div>
  )
}
