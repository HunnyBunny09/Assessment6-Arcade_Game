# Mansion models

Drop real GLB files here and the mansion uses them automatically. A missing file is fine: the game draws a
procedural placeholder instead.

Hall (`models/hall/`): staircase.glb, chandelier.glb, grandfather_clock.glb, console_table.glb,
portrait_1.glb, portrait_2.glb, portrait_3.glb.

Rules: .glb only, metres, origin at the floor in the middle of the object, uncompressed (no Draco/KTX2),
ideally under 2 MB each. The exact positions are in `app/utils/models.ts`.
Add one line per file to CREDITS.md: file, author, source URL, licence.
