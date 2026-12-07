import test from 'node:test'
import assert from 'node:assert/strict'
import { inspectWorkoutBackup, serializeWorkoutBackup } from './tv-backup.mjs'

test('saved-file check verifies and inventories the real export without mutating source state', async () => {
  const state = { workouts: [{ entries: [{ id: '001', sets: [{ done: true, r: 8 }, { done: false, r: 8 }] }] }], routines: [{ id: 'r', ex: [] }], bodyweight: [], active: { id: 'active' } }
  const before = JSON.stringify(state), raw = await serializeWorkoutBackup(state)
  const result = await inspectWorkoutBackup(raw)
  assert.equal(result.verified, true)
  assert.equal(result.sessions, 1)
  assert.equal(result.performedSets, 1)
  assert.equal(result.routines, 1)
  assert.equal(result.activeSession, true)
  assert.equal(JSON.stringify(state), before)
  const corrupt = JSON.parse(raw); corrupt.state.workouts[0].entries[0].sets[0].r = 20
  await assert.rejects(inspectWorkoutBackup(JSON.stringify(corrupt)), /checksum mismatch/)
})

test('legacy files stay explicitly unverified and malformed backups fail closed', async () => {
  const result = await inspectWorkoutBackup(JSON.stringify({ workouts: [], routines: [], bodyweight: [] }))
  assert.equal(result.legacy, true)
  assert.equal(result.verified, false)
  assert.equal(result.exportedAt, null)
  await assert.rejects(inspectWorkoutBackup('{bad JSON'), /not valid JSON/)
  await assert.rejects(inspectWorkoutBackup('{"workouts":[],"routines":[],"bodyweight":[],"__proto__":{}}'), /unsafe object keys/)
})
