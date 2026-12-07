import test from 'node:test'
import assert from 'node:assert/strict'
import { coachingSummary, COACHING_FOCUSES } from './tv-coaching-summary.mjs'

test('review draft uses actual weekly records and omits notes, measurements and client identifiers', () => {
  const now = new Date('2026-12-07T12:00:00').getTime()
  const workout = (id, day, partial = false) => ({ id, d: day, end: new Date(day + 'T09:00:00').getTime(), partial, entries: [{ id: '001', sets: [{ r: 8, w: 20, done: true }, { done: false }] }] })
  const state = { tvCoachingFocus: COACHING_FOCUSES[0], workouts: [workout('a', '2026-12-06'), workout('b', '2026-12-05', true), workout('c', '2026-12-08')], bodyweight: [{ w: 123 }], active: workout('active', '2026-12-07'), clientName: 'PRIVATE NAME', notes: 'PRIVATE NOTES' }
  state.workouts[0].note = 'PRIVATE WORKOUT NOTE'
  const draft = coachingSummary(state, '2026-12-07', now)
  assert.match(draft, /Completed workouts: 1/)
  assert.match(draft, /Partial workouts: 1/)
  assert.match(draft, /Performed sets: 2/)
  assert.doesNotMatch(draft, /PRIVATE|123|001|active/)
})
