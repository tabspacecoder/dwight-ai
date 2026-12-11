// A tailed comic speech bubble. `me` points right, `bot` points left, `think` trails two small circles.
export default function Bubble({ role, className = '', children, ...rest }) {
  return (
    <div className={`bub bub-${role} ${className}`} {...rest}>
      {children}
    </div>
  )
}
