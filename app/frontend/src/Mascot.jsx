import face from './art/mascot-face.png'
import loop from './art/mascot-loop.webp'
import still from './art/mascot.webp'

// The beet mascot. The full-size hero plays an animated loop and falls back to the matching still for people who
// prefer reduced motion. State animations (nod on a reply, shake on an error, tilt while searching) go on the
// wrapper, so the picture itself is never redrawn. `cropped` is the head-and-shoulders crop for round avatars.
export default function Mascot({ state = 'idle', size, cropped = false, label }) {
  const common = { className: `mascot-img ${cropped ? 'avatar' : ''}`, alt: label ?? '', width: size,
    height: cropped ? size : undefined, 'aria-hidden': label ? undefined : true, draggable: 'false' }
  return (
    <div className={`mascot-wrap ${cropped ? 'face' : 'full'} ${state}`}>
      {cropped ? (
        <img src={face} {...common} />
      ) : (
        <picture>
          <source media="(prefers-reduced-motion: reduce)" srcSet={still} />
          <img src={loop} {...common} />
        </picture>
      )}
    </div>
  )
}
