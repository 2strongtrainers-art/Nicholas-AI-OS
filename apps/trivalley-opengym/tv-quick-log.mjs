// Deterministic selectors only. The existing workout engine owns every write,
// rest timer, completed-set toggle, progression rule and finish confirmation.
export function nextQuickSet(entries, groups) {
  for (const group of groups) {
    const rounds = Math.max(0, ...group.map(i => entries[i]?.sets?.length || 0))
    for (let setIndex = 0; setIndex < rounds; setIndex++) {
      for (const entryIndex of group) {
        const set = entries[entryIndex]?.sets?.[setIndex]
        if (set && !set.done) return { entryIndex, setIndex }
      }
    }
  }
  return null
}

export function quickFields(mode) {
  return mode === 'cardio' ? ['min', 'speed'] : mode === 'time' ? ['sec', 'w'] : ['w', 'r']
}

export function previousQuickValues(entry, setIndex, mode) {
  const previous = entry.sets.slice(0, setIndex).findLast(set => set.done === true)
  if (!previous) return null
  const values = Object.fromEntries(quickFields(mode).filter(key => Number.isFinite(previous[key])).map(key => [key, previous[key]]))
  return Object.keys(values).length ? values : null
}

export function quickSetIssue(mode, set, target = {}) {
  const positive = value => Number.isFinite(value) && value > 0
  const nonnegative = value => Number.isFinite(value) && value >= 0
  if (mode === 'cardio') return positive(set.min) && nonnegative(set.speed ?? 0) ? '' : 'Enter the minutes you performed and a valid speed.'
  if (!nonnegative(set.w ?? 0)) return 'Enter a valid working weight.'
  if (target.loadRequired && !positive(set.w)) return 'Choose your working weight before logging this set.'
  if (mode === 'time') return positive(set.sec) ? '' : 'Enter the seconds you performed, or use the timer.'
  return positive(set.r) && Number.isInteger(set.r) ? '' : 'Enter the whole number of reps you performed.'
}
