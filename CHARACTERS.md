# SERIES CHARACTER BIBLE (canon — keep identical in every episode)

All characters are built in code (film.py: PAL, POSES, Char, build_char). Never change a palette, proportion or voice between episodes; add new characters by adding a new entry to PAL and voice.py VOICE.

## Shared body (Minecraft proportions, units = blocks, before scale)
- Head 0.5 x 0.5 x 0.5, pivot at neck (z 1.5 of a 1.0-scale body). Face on +Y, 8x8 pixel grid (1 px = 0.0625).
- Torso 0.5 x 0.25 x 0.75. Arms 0.25 x 0.25 x 0.75 (sleeve block 0.26 on top). Legs 0.25 x 0.25 x 0.75 with 0.12 shoe block.
- Face pixels (row from top): hair row 1, eyes row 4 (cols -3..-1 and 1..3), nose row 5 (-1..1), mouth row 6 (-2..2). Talking = dark mouth block toggled open.
- Animation channels: hipz, lean, tilt, armL_x, armR_x, out, legL_x, legR_x, headp + head yaw/pitch/roll. Walk/run phase-locked to distance travelled (no foot sliding).
- Pose library: kneel, crouch, flinch, shout, push, brace, pulled, fall, roar, slam, swipe, peer, scared.

## STEVE (hero) — scale 1.0
- Skin #d29c72, shirt #0891b2 (cyan), pants #1e3a8a, hair #3f2818, shoes rgb(0.18,0.18,0.2).
- Eyes: white rgb(0.85,0.85,0.88) + violet-blue iris rgb(0.18,0.12,0.55) (iris on inner side), nose rgb(0.42,0.24,0.15), mouth rgb(0.28,0.15,0.09).
- Hair: cap on top, full back plate, fringe row 1, side patches.
- Acting: head-first gaze, breathing idle (3.2 s cycle), arm swing 0.9x leg amplitude, micro-flinch on sudden sounds. Anxious but brave.
- Voice: young anxious male, breathless in chases. Reference voice Piper en_US-joe-medium, pitch x1.04, Chatterbox for emotion. FX: highpass 90 Hz, compressor 3:1, short echo 35 ms.
- Reference line: "I have been walking through this forest for hours, and I still have no idea where I am going."

## GIANT ZOMBIE (monster) — scale 2.5
- Skin #3f6212, shirt #0f766e, pants rgb(0.12,0.12,0.42), no hair. Emissive red eyes #ff0000 (strength 28 + point light on the head). Rot pixels rgb(0.06,0.14,0.03).
- Arms are bare skin, held forward (~85°) and clawing. Heavy ground-shaking steps, asymmetric shoulder lurch, body tilt with stride. No idle breathing.
- Sound only (growls, heavy footsteps); no lines.

## EVIL STEVE (villain, "the real Steve") — scale 1.05
- Skin #7f1d1d, shirt #090d16, pants rgb(0.02,0.02,0.04), hair near-black rgb(0.02,0.01,0.01).
- Emissive eyes #ff1e1e with black angry brow pixels above them; crimson rim light aura.
- Acting: near-zero idle (uncanny stillness), sharp snap head tilt (~22° roll).
- Voice: deep, distorted, menacing, bass echo. Reference Piper en_US-ryan-low, pitch x0.80, extra octave-low layer. FX: bass +7 dB, compressor 4:1, echoes 90/210/380 ms.
- Reference line: "Everything you see around you belongs to me. Every block, every tree, every world."

## UNKNOWN VOICE (portal) — no body
- Hollow echo from inside the portal. Piper en_GB-alan-medium, pitch x0.86, band 250-3200 Hz, long echoes 260/540/880 ms, tremolo 5 Hz.

## THE BOOK — no body
- Whispered urgent voice. Piper en_US-amy-medium, whisper, highpass 400 Hz.

## LOYAL characters (vertical series)
- STEVE: same palette as above (diamond armor, sword, shield in power-up).
- BLUE (wolf "آبی"): loyal companion, red collar, takes the arrow for Steve. Damage shown only as red flash, never blood.
- PILLAGERS: crossbows/bow, axes; CAPTAIN carries the banner (flag), laughs. Pillager banner = recurring threat hook.

## World / look canon
- Colors: shadow #05070c, moon rim #3b5998, horror red #ff1e1e, portal violet #9333ea, grain 0.04, chromatic aberration 0.008.
- Locations already built: spruce forest (0,-34), ruined village cabin CAB (200,0), obsidian cavern PORTAL (400,14), void VOID (600,0).
- Story state after Episode 1: Steve passed through the portal into the void and met Evil Steve, who says Steve has been living in his world. Part 2 continues from here.
