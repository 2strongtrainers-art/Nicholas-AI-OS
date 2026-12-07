import { NumberField } from './ui.jsx'
import { exOr } from '../lib/exercises.js'
import { modeOf, supersetUnits } from '../lib/history.js'
import { nextQuickSet, previousQuickValues, quickFields, quickSetIssue } from '../lib/tv-quick-log.js'

export default function QuickSetLog({ active, unit, working, onToggle, onTimed, onField, onReview }) {
  const next = nextQuickSet(active.entries, supersetUnits(active.entries))
  if (!next) return <div className="card tv-quick-log" data-testid="tv-quick-complete">
    <h3>Every planned set is logged</h3><p>Review your sets, then use Finish workout to save the session to history.</p>
    <button type="button" className="btn" onClick={onReview}>Review all sets</button>
  </div>
  const { entryIndex, setIndex } = next, entry = active.entries[entryIndex], set = entry.sets[setIndex]
  const name = exOr(entry.id).n, mode = modeOf({ ...entry.target, id: entry.id })
  const previous = previousQuickValues(entry, setIndex, mode), issue = quickSetIssue(mode, set, entry.target)
  const labels = { w: 'Weight (' + unit + ')', r: 'Reps', sec: 'Seconds', min: 'Minutes', speed: 'Speed (km/h)' }
  const total = active.entries.reduce((n, e) => n + e.sets.length, 0)
  const done = active.entries.reduce((n, e) => n + e.sets.filter(s => s.done).length, 0)
  return <article className="card tv-quick-log" data-testid="tv-quick-log-card" aria-labelledby="tv-quick-title">
    <p className="tv-eyebrow">NEXT SET · {done}/{total} LOGGED</p>
    <h3 id="tv-quick-title" aria-live="polite">{name} · set {setIndex + 1}</h3>
    {entry.sg && <p className="small muted">Superset: the next exercise appears after this set. Follow your planned rests.</p>}
    <div className="tv-quick-fields" key={active.id + '-' + entryIndex + '-' + setIndex}>
      {quickFields(mode).map(field => <label key={field}><span>{labels[field]}</span>
        <NumberField aria-label={`Quick log ${name}, set ${setIndex + 1}, ${labels[field]}`} value={set[field] ?? 0}
          decimal={!['r', 'sec'].includes(field)} disabled={!!working}
          onChange={value => onField(entryIndex, setIndex, field, value)} />
      </label>)}
    </div>
    {previous && <button type="button" className="tv-text-action" disabled={!!working} onClick={() => {
      for (const [field, value] of Object.entries(previous)) onField(entryIndex, setIndex, field, value)
    }}>Use values from my previous performed set</button>}
    <p className="small muted" id="tv-quick-help">Check these numbers against the set you actually performed. Nothing is marked complete until you log it.</p>
    {issue && <p className="small" id="tv-quick-issue">{issue}</p>}
    <div className="tv-coaching-actions">
      {mode === 'time' && <button type="button" className="btn" disabled={!!working || !(set.sec > 0)} onClick={() => onTimed(entryIndex, setIndex)}>Time this set</button>}
      <button type="button" className="btn primary" data-testid="tv-quick-log" disabled={!!working || !!issue}
        aria-label={`Log ${name}, set ${setIndex + 1}`} aria-describedby={issue ? 'tv-quick-issue' : 'tv-quick-help'}
        onClick={() => onToggle(entryIndex, setIndex)}>Log performed set</button>
      <button type="button" className="btn" onClick={onReview}>View or correct all sets</button>
    </div>
  </article>
}
