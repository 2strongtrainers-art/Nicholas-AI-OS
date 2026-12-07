import { weeklyProgress } from './tv-weekly-progress.mjs'

export const COACHING_FOCUSES = ['Strength for everyday life', 'Body composition and consistency', 'Strength alongside my other activities']
export function coachingSummary(state, today, now = Date.now()) {
  const progress = weeklyProgress(state, today, now)
  const focus = COACHING_FOCUSES.includes(state.tvCoachingFocus) ? state.tvCoachingFocus : 'Not selected'
  // Intentionally exclude names, notes, measurements, health details, individual
  // exercise records and hidden state from the user-reviewed handoff.
  return [
    'TriValley.fit · coaching check-in draft',
    `${progress.start} to ${progress.end}`,
    `Focus: ${focus}`,
    `Completed workouts: ${progress.sessions}`,
    `Partial workouts: ${progress.partial}`,
    `Performed sets: ${progress.sets}`,
    `Days trained: ${progress.trainedDays}`,
    'What I would like help with: ',
  ].join('\n')
}
