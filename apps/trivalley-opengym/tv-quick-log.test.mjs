import test from 'node:test'
import assert from 'node:assert/strict'
import { nextQuickSet, previousQuickValues, quickSetIssue } from './tv-quick-log.mjs'

test('quick logging follows superset rounds without completing or changing any set', () => {
  const entries = [{ sets: [{ w: 20, r: 8, done: true }, { w: 20, r: 8, done: false }] }, { sets: [{ w: 10, r: 8, done: false }, { w: 10, r: 8, done: false }] }]
  const before = JSON.stringify(entries)
  assert.deepEqual(nextQuickSet(entries, [[0, 1]]), { entryIndex: 1, setIndex: 0 })
  assert.deepEqual(nextQuickSet(entries, [[0], [1]]), { entryIndex: 0, setIndex: 1 })
  assert.equal(JSON.stringify(entries), before)
  assert.equal(nextQuickSet([{ sets: [{ done: true }] }], [[0]]), null)
})

test('copying a previous performed set copies numbers, never completion or notes', () => {
  const entry = { sets: [{ w: 20, r: 9, done: true, note: 'private' }, { w: 100, r: 50, done: false }, { w: 0, r: 8, done: false }] }
  assert.deepEqual(previousQuickValues(entry, 2, 'reps'), { w: 20, r: 9 })
  assert.equal(previousQuickValues(entry, 0, 'reps'), null)
})

test('quick entry cannot credit empty, fractional, invalid or unchosen required loads', () => {
  for (const set of [{ r: 0, w: 20 }, { r: 1.5, w: 20 }, { r: 8, w: Infinity }, { r: 8, w: -1 }]) assert.ok(quickSetIssue('reps', set))
  assert.ok(quickSetIssue('reps', { r: 8, w: 0 }, { loadRequired: true }))
  assert.equal(quickSetIssue('reps', { r: 8, w: 0 }), '')
  assert.ok(quickSetIssue('time', { sec: 0, w: 0 }))
  assert.equal(quickSetIssue('time', { sec: 30, w: 0 }), '')
  assert.equal(quickSetIssue('cardio', { min: 10 }), '')
})
