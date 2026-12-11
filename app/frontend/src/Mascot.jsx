import Dwight from './Dwight.jsx'

// The portrait plus the handoff's phase animations, applied to a wrapper so the picture is never redrawn.
export default function Mascot({ state = 'idle', mood, size, cropped = false, label }) {
  const pose = mood ?? (state === 'searching' ? 'thinking' : 'idle')
  return (
    <div className={`mascot-wrap ${state}`}>
      <Dwight size={size} cropped={cropped} mood={pose} label={label} />
    </div>
  )
}
