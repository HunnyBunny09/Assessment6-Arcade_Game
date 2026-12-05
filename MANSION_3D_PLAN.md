# Midnight Mansion 3D redesign: plan and asset checklist (Stage 0)

Frontend only. Nothing under `mystery/`, `gateway/` or the Nitro `/api` routes changes.

## What already exists (kept and extended, not rewritten)
- `useMystery.ts`: every API call (open, start, ask, compare, search, files, accuse, confirm). Untouched.
- `utils/mystery.ts`: reads the game reply. Untouched.
- `utils/walk.ts`: collision, sliding, routes through doors (tested). Reused as is.
- `utils/mansion.ts`: floor plan, furniture boxes, suspect spots, hotspots. Kept as the collision truth.
- `MansionScene.vue` + `useWalker.ts`: Tres scene, WASD, click-to-walk, "press E" prompts. This is what gets the new models.
- `pages/games/mystery/index.vue`: side panel (ask / compare / search / files / accuse), journal-like log.

## Rooms the BACKEND really has (case.json)
Study, Library, Conservatory, Kitchen, plus the hallway. There is no Grand Hall or Dining Room in the game.
Proposed mapping (visual only, no new rooms or evidence):
| Your design   | Game room            | Search spot (existing) |
|---------------|----------------------|------------------------|
| Grand Hall    | Hallway (centre)     | case files desk        |
| Study         | Study                | desk                   |
| Library       | Library              | bookshelf              |
| Dining Room   | Kitchen (dining look)| dresser                |
| (not in paste)| Conservatory         | planter                |

## Proposed frontend structure
- `utils/models.ts`: manifest. Per model: file, room, position, rotation, scale, collider (must match `FURNITURE` in mansion.ts), interaction id.
- `composables/useGlb.ts`: lazy GLTF loader per room, cache, dispose on leave, fallback to the current box prop if a file is missing.
- `components/mansion/GrandHall.vue`, `Study.vue`, `Library.vue`, `Dining.vue`, `Conservatory.vue`: lazy rooms.
- `components/mansion/Suspect3D.vue`: model + idle/talk clips.
- `components/mansion/Journal.vue`, `EvidenceBoard.vue`: show only `game.clues`, `game.history`, `game.searched`, `game.suspects`.
- WebGL fallback component (existing MansionStatic.vue is the base).

## Build order (we stop after each stage for your test)
1. Model loader, manifest, fallback, Grand Hall (hallway) with your GLBs, lighting, rain at windows.
2. Remaining rooms and interactive objects wired to the existing search / files buttons.
3. Five suspect models, interrogation camera, polished dialogue UI.
4. Journal and evidence board.
5. Stage transitions (exterior, briefing, result), sound, performance pass.

## GLB files I need you to supply (CC0 or similar, one licence line each)
Put them in `web/public/models/<room>/` and send me the filenames.
Rules: `.glb`, under about 2 MB each, NO Draco/KTX2 compression (the CSP only allows our own origin), real-world metres.
Good sources: Kenney (kenney.nl, CC0), Quaternius (quaternius.com, CC0), Poly Haven models (polyhaven.com, CC0), Sketchfab only if the licence is CC0 or CC-BY (keep the credit).
- Hallway: staircase, chandelier, grandfather clock, framed portrait x3, console table, rug, door frames.
- Study: desk, desk lamp, armchair, fireplace, bookshelf, papers/letters, globe.
- Library: tall bookshelf, reading table, chair, books, ladder.
- Kitchen (dining look): long table, 6 chairs, candle holders, plates, dresser/cabinet, stove.
- Conservatory: planter/pots, plants, wicker chair, glass-house frame.
- Five Victorian-style characters (rigged, with idle clip; talking clip if possible), or one base character I recolour.
- Optional: rain and thunder sound effects (CC0 .ogg).
I will write `web/public/models/CREDITS.md` from the licence info you give me.
