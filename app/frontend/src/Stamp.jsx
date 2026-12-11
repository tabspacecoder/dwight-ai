export default function Stamp({ label = 'ON FILE' }) {
  return <span className="stamp" aria-hidden="true">{label}</span>
}
