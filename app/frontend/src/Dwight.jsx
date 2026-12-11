import { useId } from 'react'
import image from './dwight.png'

// Coordinates are pixels of dwight.png (410 x 468).
const HEAD = { x: 112, y: 8, width: 190, height: 182 }
const EYES = [[179, 136], [228, 133]]

// A stretched patch of the picture's own background, so covered areas match exactly.
function Backdrop(box) {
  return (
    <svg {...box} viewBox="0 0 8 8" preserveAspectRatio="none">
      <image href={image} width="410" height="468" />
    </svg>
  )
}

export default function Dwight({ size, mood = 'idle', label, cropped = false }) {
  const clip = useId()
  return (
    <svg viewBox={cropped ? '0 0 410 410' : '0 0 410 468'} width={size}
      height={cropped ? size : (size * 468) / 410} className={`dwight ${mood} ${cropped ? 'avatar' : ''}`}
      role={label ? 'img' : undefined} aria-label={label} aria-hidden={label ? undefined : true}>
      <clipPath id={clip}><rect {...HEAD} /></clipPath>
      <Backdrop x="0" y="0" width="410" height="468" />
      <g className="body">
        <image href={image} width="410" height="468" />
        <Backdrop {...HEAD} />
        <g className="head">
          <image href={image} width="410" height="468" clipPath={`url(#${clip})`} />
          <g className="eyes">
            <g className="pupils" fill="#241c14">
              {EYES.map(([x, y]) => <ellipse key={x} cx={x} cy={y} rx="5" ry="6" />)}
            </g>
          </g>
        </g>
      </g>
    </svg>
  )
}
