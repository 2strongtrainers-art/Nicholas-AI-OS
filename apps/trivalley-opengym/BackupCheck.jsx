import { useRef, useState } from 'react'
import { inspectWorkoutBackup } from '../lib/tv-backup.js'

export default function BackupCheck() {
  const file = useRef(null), sequence = useRef(0)
  const [result, setResult] = useState(null), [error, setError] = useState(''), [busy, setBusy] = useState(false)
  const check = async event => {
    const selected = event.target.files?.[0]
    event.target.value = ''
    if (!selected) return
    const request = ++sequence.current
    setBusy(true); setError(''); setResult(null)
    try {
      if (selected.size > 12 * 1024 * 1024) throw new Error('Choose a JSON backup under 12 MB.')
      const inspected = await inspectWorkoutBackup(await selected.text())
      if (request === sequence.current) setResult(inspected)
    } catch (e) { if (request === sequence.current) setError(e.message || 'This file could not be read.') }
    finally { if (request === sequence.current) setBusy(false) }
  }
  return <section className="card tv-backup-check" aria-labelledby="tv-backup-check-title" data-testid="tv-backup-check">
    <p className="tv-eyebrow">CHECK YOUR SAVED COPY</p><h2 id="tv-backup-check-title">Can your backup be read?</h2>
    <p>Choose the JSON file you saved in Files or another safe place. This checks it on your device without importing or replacing anything.</p>
    <button type="button" className="btn" disabled={busy} onClick={() => file.current.click()}>{busy ? 'Checking file…' : 'Check a saved backup'}</button>
    <input ref={file} type="file" accept=".json,application/json" aria-label="Choose a backup to check without restoring" className="tv-file-input" onChange={check} />
    <div role="status" aria-live="polite">{result && <div className="tv-backup-result" data-testid="tv-backup-check-result">
      <strong>{result.verified ? 'File readable · checksum passed' : 'Legacy file readable · no checksum'}</strong>
      <p>{result.sessions} saved sessions (including partial sessions) · {result.routines} routines · {result.performedSets} performed sets.</p>
      {result.exportedAt && <p>Exported {new Date(result.exportedAt).toLocaleString()}.</p>}
      {result.activeSession && <p>This copy also contains an unfinished workout.</p>}
      <p>Your current data has not changed.{result.legacy ? ' A legacy file has no integrity checksum to check for changes.' : ' This checks the file; it does not prove recovery on another device.'}</p>
    </div>}</div>
    {error && <p role="alert">Check failed: {error} Your current data has not changed.</p>}
  </section>
}
