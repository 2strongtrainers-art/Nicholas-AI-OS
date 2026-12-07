#!/usr/bin/env python3
"""Apply the additive coaching/quick-log/backup-check layer after upgrade_learning.

No cloud enrollment, payment changes, analytics or external sends are introduced.
The reversible layer reuses the existing workout callbacks and backup validator.
"""
from pathlib import Path
import shutil
import sys

front = Path(sys.argv[1]).resolve()
assets = Path(__file__).resolve().parent

def edit(path, old, new):
    target = front / path
    source = target.read_text()
    if source.count(old) != 1:
        raise RuntimeError(f'{path}: expected one coaching-tools anchor: {old[:90]}')
    target.write_text(source.replace(old, new, 1))

for name in ['QuickSetLog', 'BackupCheck', 'CoachingSupport']:
    shutil.copyfile(assets / (name + '.jsx'), front / 'src/components' / (name + '.jsx'))
for name in ['tv-quick-log', 'tv-coaching-summary']:
    (front / 'src/lib' / (name + '.js')).write_text((assets / (name + '.mjs')).read_text().replace(".mjs'", ".js'"))
shutil.copyfile(assets / 'tv-backup.mjs', front / 'src/lib/tv-backup.js')
shutil.copyfile(assets / 'coaching-tools.css', front / 'src/coaching-tools.css')
edit('src/main.jsx', "import './learning.css'", "import './learning.css'\nimport './coaching-tools.css'")
edit('src/App.jsx', "import ClientHeader from './components/ClientHeader.jsx'", "import ClientHeader from './components/ClientHeader.jsx'\nimport CoachingSupport from './components/CoachingSupport.jsx'")
edit('src/App.jsx', '              <Route path="/settings" element={<Settings />} />', '              <Route path="/settings" element={<Settings />} />\n              <Route path="/coaching" element={<CoachingSupport />} />')
edit('src/components/ClientHeader.jsx', '          <button type="button" onClick={()=>{close();nav(\'/settings\')}}>', '          <button type="button" onClick={()=>{close();nav(\'/coaching\')}}>Coaching with Nick</button>\n          <button type="button" onClick={()=>{close();nav(\'/settings\')}}>')
edit('src/views/Home.jsx', "import { TrainingBrief, ProgressSummary } from '../components/TrainingCompanion.jsx'", "import { TrainingBrief, ProgressSummary } from '../components/TrainingCompanion.jsx'\nimport { CoachingCard } from '../components/CoachingSupport.jsx'")
home = front / 'src/views/Home.jsx'
source = home.read_text()
start = source.index('    <div className="card tv-coaching-card">')
end = source.index('\n    </div>', start) + len('\n    </div>')
home.write_text(source[:start] + '    <CoachingCard />' + source[end:])
edit('src/views/Settings.jsx', "import { BackupPanel, backupPrepared } from '../components/TrainingCompanion.jsx'", "import { BackupPanel, backupPrepared } from '../components/TrainingCompanion.jsx'\nimport BackupCheck from '../components/BackupCheck.jsx'")
edit('src/views/Settings.jsx', '    <BackupPanel onExport={doExport} />', '    <BackupPanel onExport={doExport} />\n    <BackupCheck />')
edit('src/components/WorkoutPoster.jsx', "import { NumberField } from './ui.jsx'", "import { NumberField } from './ui.jsx'\nimport QuickSetLog from './QuickSetLog.jsx'")
edit('src/components/WorkoutPoster.jsx', '  const A = S.active\n  if (!A) return null', '  const A = S.active\n  const quick = S.tvQuickLog === true\n  if (!A) return null')
edit('src/components/WorkoutPoster.jsx', '    {A.entries.length ? <div className="tv-poster-grid">', '''    <div className="tv-quick-mode"><button type="button" className="btn" aria-pressed={quick} data-testid="tv-quick-mode" onClick={() => update(s => { s.tvQuickLog = !quick })}>{quick ? 'Show all exercises' : 'Use quick logging'}</button><span>One performed set at a time. Switch back whenever you want.</span></div>
    {A.entries.length ? quick ? <QuickSetLog active={A} unit={A.unit || S.unit} working={working} onToggle={onToggle} onTimed={onTimed} onField={onField} onReview={() => update(s => { s.tvQuickLog = false })} /> : <div className="tv-poster-grid">''')
print('Coaching support, opt-in quick logging and read-only backup checks integrated')
