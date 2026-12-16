import { coachNotesFor } from '../lib/tv-coach-notes.js'
import { movementFor } from '../lib/tv-movement-illustrations.js'

export default function CoachNotes({ ex }) {
  const notes = coachNotesFor(ex)
  const reference = movementFor(ex)
  if (!notes && (!reference?.reviewedCopy || !reference.steps?.length)) return null
  return <section className="tv-coach-notes" data-testid="tv-coach-notes" aria-label={ex.n + ' coaching notes'}>
    <p className="tv-eyebrow">{notes ? 'MY COACHING NOTES' : 'SETUP & MOVEMENT'}</p>
    {notes ? <dl>{['Setup', 'Do this', 'Avoid', 'Make it easier'].map((label, index) => <div key={label}><dt>{label}</dt><dd>{notes[index]}</dd></div>)}</dl>
      : <ol className="tv-steps">{reference.steps.map((step, i) => <li key={i}>{step}</li>)}</ol>}
    <p className="small muted">I want you moving with control. Stop if a movement hurts; ask me for help before continuing. These notes are general guidance, not live form feedback.</p>
  </section>
}
