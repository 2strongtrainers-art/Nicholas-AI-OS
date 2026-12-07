import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useStore } from '../store/useStore.js'
import { todayISO } from '../lib/format.js'
import { COACHING_FOCUSES, coachingSummary } from '../lib/tv-coaching-summary.js'

export function CoachingCard() {
  const nav = useNavigate()
  return <section className="card tv-coaching-card" data-testid="tv-coaching-card" aria-labelledby="tv-coaching-card-title">
    <img src="./assets/tv-coach-portrait.webp" width="72" height="72" alt="Nick Kaplan, TriValley.fit coach" />
    <p className="tv-eyebrow">YOUR TRAINING · WITH A COACH IN YOUR CORNER</p>
    <h2 id="tv-coaching-card-title">Build strength that keeps you active for life</h2>
    <p>Use the Companion to train and track. Work with Nick for technique feedback, accountability and a week that fits your life.</p>
    <button type="button" className="btn" onClick={() => nav('/coaching')}>Connect my training to coaching</button>
  </section>
}

function SummaryDraft({ generated }) {
  const [draft, setDraft] = useState(generated), [status, setStatus] = useState('')
  const copy = async () => {
    try { await navigator.clipboard.writeText(draft); setStatus('Copied. Share it with Nick through your usual coaching channel when you are ready.') }
    catch { setStatus('Copy is unavailable here. Select the draft text and copy it manually.') }
  }
  return <section className="card tv-coaching-draft" aria-labelledby="tv-coaching-draft-title">
    <h2 id="tv-coaching-draft-title">Review a weekly check-in</h2>
    <p>This draft uses the last seven days of saved training on this device. Edit it before copying. Nothing is sent automatically.</p>
    <label htmlFor="tv-coaching-draft">Your check-in draft</label>
    <textarea id="tv-coaching-draft" rows={10} maxLength={3000} value={draft} onChange={e => { setDraft(e.target.value); setStatus('') }} />
    <button type="button" className="tv-text-action" onClick={() => { setDraft(generated); setStatus('Draft refreshed from saved training.') }}>Replace draft with latest training summary</button>
    <button type="button" className="btn" onClick={copy}>Copy my reviewed draft</button>
    <p role="status">{status}</p>
  </section>
}

export default function CoachingSupport() {
  const state = useStore(s => s.S), update = useStore(s => s.update), nav = useNavigate()
  const [focus, setFocus] = useState(COACHING_FOCUSES.includes(state.tvCoachingFocus) ? state.tvCoachingFocus : COACHING_FOCUSES[0])
  const [saved, setSaved] = useState(''), [today, setToday] = useState(todayISO)
  useEffect(() => {
    const refresh = () => setToday(todayISO()), timer = setInterval(refresh, 60000)
    window.addEventListener('focus', refresh)
    return () => { clearInterval(timer); window.removeEventListener('focus', refresh) }
  }, [])
  const generated = coachingSummary(state, today)
  return <main className="narrow tv-coaching-page" data-testid="tv-coaching-page">
    <button type="button" className="tv-text-action" onClick={() => nav('/home')}>Back to Today</button>
    <p className="tv-eyebrow">TRIVALLEY.FIT COACHING</p><h1>Build strength for the life you want</h1>
    <p>The Companion keeps your training organized. Nick helps you make the decisions that move it forward.</p>
    <section className="card"><h2>Make the whole week work</h2>
      <ul><li>Technique feedback and appropriate progression.</li><li>Accountability when a busy week changes the plan.</li><li>Strength training that fits around running, Pilates, boxing, sports or classes.</li></ul>
      <p>Your workouts here stay on this device. Nick does not automatically receive these records.</p>
      <div className="tv-coaching-actions">
        <a className="btn primary" href="https://www.trivalley.fit/coaching" target="_blank" rel="noopener noreferrer">Explore online coaching</a>
        <a className="btn" href="https://www.trivalley.fit/service-page/start-here-elite-assessment" target="_blank" rel="noopener noreferrer">Start with an assessment</a>
      </div>
    </section>
    <form className="card" onSubmit={e => {
      e.preventDefault(); update(s => { s.tvCoachingFocus = focus }); setSaved(useStore.getState().storageStatus?.ok === false ? 'Your focus changed in this page, but could not be saved. Export a backup before leaving.' : 'Your focus is saved in your device profile.')
    }}>
      <h2>What matters most to you?</h2><label htmlFor="tv-coaching-focus">My training focus</label>
      <select id="tv-coaching-focus" value={focus} onChange={e => { setFocus(e.target.value); setSaved('') }}>
        {COACHING_FOCUSES.map(option => <option key={option}>{option}</option>)}
      </select>
      <button type="submit" className="btn">Save my focus</button><p role="status">{saved}</p>
    </form>
    <SummaryDraft generated={generated} />
    <p className="small muted">Already in Nick’s private coaching pilot? <a href="./coach-client.html">Open your existing coaching portal</a>. This Companion page does not activate enrollment or cloud syncing.</p>
  </main>
}
