# Frontend And Connection Follow-Ups

## Still Not Fully Wired

1. Journal is still mostly static.
- The UI exists, but entries, search, favorites, and new-entry flow are not backed by real data.
- Files: `frontend/src/pages/Journal.tsx`, `frontend/src/pages/Journal.css`

2. Insights is only partially real.
- It now uses local session-derived data instead of being fully hardcoded.
- Theme bars, reminders, and consistency sections are still mostly decorative.
- File: `frontend/src/pages/Insights.tsx`

3. Remembered-user persistence is improved but still mixed.
- It currently works through backend auth plus local frontend storage.
- For true account-based remembered history, backend session, history, and dashboard paths need to be made consistent.
- Files: `frontend/src/context/AppContext.tsx`, `frontend/src/lib/sessionStore.ts`, `main.py`, `core/legacy_system.py`

4. Voice session is still mostly visual.
- The voice page is not fully connected to realtime voice endpoints.
- Backend routes exist, but the frontend controls are not wired end-to-end.
- Files: `frontend/src/pages/VoiceSession.tsx`, `main.py`, `agents/realtime_voice_agent.py`

5. Some sidebar items are still intentionally disabled.
- Breathing Exercise
- Calm Sounds
- Settings
- These need either real implementations or a final product decision.

## Backend Gaps

1. `main.py` references methods that need verification or cleanup in `core/legacy_system.py`.
- `get_dashboard_data`
- `get_session_history`
- `reset_session`
- `update_session_settings`

2. Session search endpoint looks broken.
- `main.py` calls `vector_manager.search_sessions(...)`
- `memory/vector_store.py` does not clearly define that method.

3. Crisis and legacy code paths still have naming drift.
- Some older Flask-era and legacy paths remain in the repo and are not cleanly aligned with current FastAPI behavior.

## UI And UX Polish Remaining

1. Auth modal can be matched more closely to the design reference.
- illustration section
- fine spacing
- exact form proportions
- close button placement

2. Dark mode still needs a full pass across all pages.
- Chat and sidebar were fixed first.
- Journal, Insights, and some modal edge cases still need review.

3. Bundle size is still large.
- Build passes, but the initial JS bundle remains heavy.
- Route-based code splitting is a good next step.

## Recommended Order

1. Backend session, history, and dashboard cleanup
2. Journal real data wiring
3. Insights real analytics wiring
4. Voice session full integration
5. Remaining dark mode polish
6. Performance and code splitting
