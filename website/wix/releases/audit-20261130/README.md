# November 30 website audit repairs

The Ask Nick portrait now uses a verified 192 x 239 Wix CDN derivative (84,831 bytes versus 2,286,308 bytes at source). Visible control labels now agree with accessible names. Unnamed Wix cart controls get a name through the existing experience-repair embed, using the stable cart data-hook and preserving existing actions and any provider-supplied name. The local coaching CTA lands at a labelled application heading and focuses it after rendering.

Five native embeds were updated with current revision guards and exact prior-content snapshots. All five saved HTML bodies matched; eight unrelated embeds were unchanged. Native source was newer than main and PR #210; do not redeploy an older draft over this release. No PR was merged.

Live Chromium QA passed the named defect checks at the mobile 320-CSS-pixel Wix layout and at desktop width 1366. Mobile pages have no horizontal overflow. Desktop retains its pre-existing 3px document-width excess; no new desktop overflow is claimed fixed. One Wix mobile app-banner landmark best-practice finding remains. Physical iPhone Safari, VoiceOver, complete accessibility conformance and conversion/ranking outcomes are unverified.

The verified local application journey preserves all eight form elements and lands with focus on the heading at y=120px. No form, cart, payment or AI conversation was submitted. Pricing, checkout links, consent categories and client data are unchanged. Public-site CI runs read-only on every trigger.

Rollback: obtain each current native revision, verify that its HTML still matches this release, and update only the corresponding HTML/category to the matching before snapshot with that revision guard. Never overwrite a newer owner's change.
