# AlertCoach demo

`AlertCoach-demo.mp4` is the final 2 minute 6 second, 1080p, 30 fps Remotion walkthrough. It uses narration conditioned locally on `D:\My voice\studio\myVoice_studio.mp3`, touch indicators, and colored borders. There are no subtitles or caption tracks. App text and short chapter headings remain visible.

This is a scripted UI recreation based on the project's Android Compose and iOS SwiftUI screens, using illustrative data. It does not connect to production authentication, billing, or trading services. No purchase was made.

Coverage includes sign-in, Free/Pro features, live-price lookup, trigger conditions, source and expiry, long/short plans, entry/stop and calculated editable targets, strategies/thesis/rules/timeframes, armed/fired/logged states, notifications, AI assessment, trade/skip logging, history count, webhook copy/test, and expectancy statistics.

## Edit and render

From `demo/remotion`:

```powershell
npm install
npx remotion studio src/index.tsx
node render.cjs --qa
node render.cjs
```

Set `CHROME_PATH` if Chromium is installed elsewhere. The composition is in `src/index.tsx`; narration text is in `src/scenes.json`; scene timing is in `src/timeline.json`. Narration WAV files in `public/narration` are sufficient to rerender without the original recording or a speech model.

Local speech generation and verification scripts are in `demo/scripts`. Voice generation uses Chatterbox Nano at full precision with shared immutable attention masks to reduce memory use. `demo/qa` contains scene previews, transcription checks, and final media verification.
