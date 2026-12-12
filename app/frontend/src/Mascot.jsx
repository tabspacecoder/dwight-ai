import face from './art/mascot-face.png'
import full from './art/mascot.png'

// The beet mascot. State animations (nod on a reply, shake on an error, tilt while searching) go on the
// wrapper, so the picture itself is never redrawn. `cropped` is the head-and-shoulders crop for round avatars.
export default function Mascot({ state = 'idle', size, cropped = false, greeting = false, label }) {
  return (
    <div className={`mascot-wrap ${cropped ? 'face' : 'full'} ${state} ${greeting ? 'greeting' : ''}`}>
      <img className={`mascot-img ${cropped ? 'avatar' : ''}`} src={cropped ? face : full} alt={label ?? ''}
        width={size} height={cropped ? size : undefined} aria-hidden={label ? undefined : true} draggable="false" />
    </div>
  )
}
