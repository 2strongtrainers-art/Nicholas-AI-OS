import { OWNER_APPROVED_CATALOGUE_ART } from './tv-catalogue-art-owner-20261214.mjs'
import { CATALOGUE_ART_BATCH16 } from './tv-catalogue-art-batch16.mjs'
import { CATALOGUE_ART_BATCH17 } from './tv-catalogue-art-batch17.mjs'
import { CATALOGUE_ART_BATCH18 } from './tv-catalogue-art-batch18.mjs'
import { CATALOGUE_ART_BATCH19 } from './tv-catalogue-art-batch19.mjs'
import { CATALOGUE_ART_BATCH20 } from './tv-catalogue-art-batch20.mjs'
import { CATALOGUE_ART_BATCH21 } from './tv-catalogue-art-batch21.mjs'
import { CATALOGUE_ART_BATCH22 } from './tv-catalogue-art-batch22.mjs'
import { CATALOGUE_ART_BATCH23 } from './tv-catalogue-art-batch23.mjs'
import { CATALOGUE_ART_BATCH24 } from './tv-catalogue-art-batch24.mjs'
import { CATALOGUE_ART_BATCH25 } from './tv-catalogue-art-batch25.mjs'
import { CATALOGUE_ART_BATCH26 } from './tv-catalogue-art-batch26.mjs'
import { CATALOGUE_ART_BATCH27 } from './tv-catalogue-art-batch27.mjs'
import { CATALOGUE_ART_BATCH28 } from './tv-catalogue-art-batch28.mjs'
import { CATALOGUE_ART_BATCH29 } from './tv-catalogue-art-batch29.mjs'

// Original plain-language notes for the exact sixteen illustrated split movements.
// These are general education, not personal assessment or a recorded demonstration.
export const COACH_NOTES = {
  '2330': ['Secure your thighs under the pads and take an overhand grip just wider than your shoulders.', 'I want you to pull in front of your head toward your upper chest, then return slowly.', 'Keep your torso steady. Do not pull behind your neck or swing backward.', 'Lower the stack weight and use a comfortable range you can control.'],
  '0861': ['Plant your feet, soften your knees and hold the close-grip handle with palms facing inward.', 'Pull toward your lower ribs, then reach forward again with control.', 'I want your torso steady; avoid rocking or rounding your lower back.', 'Use less weight so you can finish every rep without leaning back.'],
  '0383': ['Hinge at your hips with soft knees and a neutral back; let light dumbbells hang below your shoulders.', 'Open your arms out to the sides with a small elbow bend, then lower smoothly.', 'Stop around shoulder height. I do not want you shrugging or throwing the weights.', 'Use lighter dumbbells and a smaller comfortable range.'],
  '0294': ['Stand tall with palms forward, wrists straight and upper arms beside your ribs.', 'Curl the weights upward, then lower slowly.', 'Keep your elbows near your sides. Avoid swinging or leaning backward.', 'I would rather you lower the weight than move your whole body to finish.'],
  '0313': ['Stand tall with dumbbells at your sides and palms facing inward.', 'Keep your thumbs up as you curl and lower the weights.', 'Keep that neutral grip throughout; do not rotate your palms forward or swing.', 'Choose lighter dumbbells so your wrists and torso stay steady.'],
  '0289': ['Use a flat bench with head, shoulders and hips supported, feet planted and wrists above elbows.', 'Lower the dumbbells beside your chest, then press smoothly above it.', 'I want a controlled, comfortable range without bouncing or lifting your hips.', 'Use lighter dumbbells. Get help positioning or removing heavy weights.'],
  '0314': ['Set the bench to about 45 degrees; support your head, shoulders and hips and plant your feet.', 'Lower beside your upper chest and press upward smoothly.', 'Keep wrists over elbows and stay against the backrest; avoid a large back arch.', 'Use lighter dumbbells and get help with setup if you need it.'],
  '0405': ['Sit against an upright backrest with feet planted and dumbbells at shoulder level.', 'Press upward to a comfortable extension, then lower with control.', 'I want your ribs over your pelvis. Avoid leaning back to lift the load.', 'Lower the weight or range. Stop if overhead movement is uncomfortable.'],
  '0334': ['Stand tall with soft knees, relaxed shoulders and light dumbbells at your sides.', 'Lift your arms out and slightly forward to around shoulder height, then lower smoothly.', 'Avoid shrugging, swinging or turning your thumbs sharply downward.', 'Use lighter weights or bend your elbows slightly more.'],
  '0200': ['Attach a rope to a high cable and keep your upper arms near your ribs.', 'Straighten your elbows to press down, then let them bend again with control.', 'I want movement at your elbows, without swinging your shoulders or torso.', 'Lower the stack weight until you can keep your elbows still.'],
  '0194': ['Face away from a high pulley in a stable split stance, holding the rope behind your head with upper arms beside your ears.', 'Keep your upper arms steady as you extend forward and upward, then return slowly.', 'Keep the cable clear of your head and neck. Avoid arching your back or forcing an uncomfortable shoulder position.', 'Use less weight; if overhead positioning is uncomfortable, skip it and ask me for an alternative.'],
  '0739': ['Adjust the 45-degree sled machine to fit you, keep your back and pelvis supported and place feet on the platform.', 'Release the safety as the machine instructs, bend your knees through a controlled range, then press back.', 'I want your pelvis on the pad and knees tracking with your feet. Do not bounce or lock your knees hard.', 'Use less load and a shallower comfortable range. Ask gym staff to show you the safety stops first.'],
  '1459': ['Stand with softly bent knees and dumbbells close to the fronts of your thighs.', 'Push your hips backward, let the weights follow your legs, then stand tall.', 'Keep your spine neutral; stop the descent before your back rounds. Do not turn it into a squat.', 'I would start with a lighter load and shorter hinge while you learn the pattern.'],
  '0586': ['Lie on the leg-curl machine, align knees with its pivot and position the roller above your heels.', 'Bend your knees to curl the pad toward you, then lower slowly.', 'Keep your hips on the pad; avoid arching or bouncing the weight.', 'Reduce the stack weight and use a range that stays comfortable.'],
  '0585': ['Adjust the seat so knees align with the machine pivot and the shin pad sits above your ankles.', 'Straighten your knees smoothly, then lower with control.', 'I want your hips on the seat. Avoid kicking, bouncing or forcing a painful end range.', 'Use less weight and a comfortable range; ask gym staff to check the machine fit.'],
  '0605': ['Set the shoulder pads to your height, put the balls of your feet on the platform and keep knees softly extended.', 'Raise your heels, pause briefly, then lower under control.', 'Keep the movement at your ankles; avoid bouncing or bending your knees to drive the load.', 'Lower the load and hold the machine handles for balance.']
}
export const ESSENTIAL_IDS = Object.freeze(Object.keys(COACH_NOTES))
export const coachNotesFor = ex => !ex ? null : Object.hasOwn(COACH_NOTES, ex.id) ? COACH_NOTES[ex.id] : Object.hasOwn(CATALOGUE_ART_BATCH16, ex.id) ? CATALOGUE_ART_BATCH16[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH17, ex.id) ? CATALOGUE_ART_BATCH17[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH18, ex.id) ? CATALOGUE_ART_BATCH18[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH19, ex.id) ? CATALOGUE_ART_BATCH19[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH20, ex.id) ? CATALOGUE_ART_BATCH20[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH21, ex.id) ? CATALOGUE_ART_BATCH21[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH22, ex.id) ? CATALOGUE_ART_BATCH22[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH23, ex.id) ? CATALOGUE_ART_BATCH23[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH24, ex.id) ? CATALOGUE_ART_BATCH24[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH25, ex.id) ? CATALOGUE_ART_BATCH25[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH26, ex.id) ? CATALOGUE_ART_BATCH26[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH27, ex.id) ? CATALOGUE_ART_BATCH27[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH28, ex.id) ? CATALOGUE_ART_BATCH28[ex.id].coaching : Object.hasOwn(CATALOGUE_ART_BATCH29, ex.id) ? CATALOGUE_ART_BATCH29[ex.id].coaching : OWNER_APPROVED_CATALOGUE_ART[ex.id]?.coaching || null
export function normalizeExerciseNames(exercises) {
  for (const ex of exercises) {
    const displayName = OWNER_APPROVED_CATALOGUE_ART[ex.id]?.displayName
    if (displayName) ex.n = displayName
    if (typeof ex.n === 'string') ex.n = ex.n.replaceAll('45в°', '45°')
    // Exact 0397 demonstration moves only at the wrists; inherited biceps tags describe a different curl.
    if (ex.id === '0397') { ex.bp = 'lower arms'; ex.tg = 'forearms' }
  }
}
