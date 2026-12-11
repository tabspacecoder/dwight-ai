import { useEffect } from 'react'
import Icon from './Icon.jsx'
import Stamp from './Stamp.jsx'

export default function Sources({ sources, selected, onClose }) {
  useEffect(() => {
    document.getElementById(`source-${selected}`)?.scrollIntoView({ block: 'nearest' })
  }, [selected, sources])

  return (
    <section className="sources" aria-label="Sources for this answer">
      <span className="sheet-handle sheet-only" aria-hidden="true" />
      <header>
        <h2>Sources for this answer</h2>
        <button type="button" className="icon-btn sheet-only" aria-label="Close sources" onClick={onClose}>
          <Icon name="close" />
        </button>
      </header>
      {sources.map((source, index) => (
        <article key={index} id={`source-${index}`} tabIndex={-1}
          className={index === selected ? 'selected' : ''} style={{ '--tilt': index % 2 ? '.5deg' : '-.5deg' }}>
          <Stamp />
          <div className="card-top">
            <span className="eyebrow">TRANSCRIPT · SEASON {source.season} EPISODE {source.episode}</span>
            <span className="number">{index + 1}</span>
          </div>
          <h3>{source.title}</h3>
          <div className="lines">
            {source.text.trim().split('\n').map((line, i) => {
              const [speaker, ...rest] = line.split(': ')
              return (
                <p key={i}>
                  {rest.length ? <><b>{speaker}</b><br />{rest.join(': ')}</> : line}
                </p>
              )
            })}
          </div>
        </article>
      ))}
    </section>
  )
}
