# EPISODE 3 of 6 - FOLLOW THE PAWS - 30 s, 9:16, REAL 60 fps (1800 frames), 1080x1920, seamless loop

Series arc (6 parts): Ep1 WRONG CAT, Ep2 THE CAT CAME BACK, **Ep3 FOLLOW THE PAWS**, Ep4-5 tbd, Ep6 reveal (IT WAS HIS CAT:
Nether Steve freed the grinner). Ep3 must NOT show or hint Nether Steve.

Skeleton: mystery-twist compressed to 30 s (hook in second 1 -> eerie follow -> clue -> tension -> reveal on the music hit ->
cliffhanger over the shoulder -> title ~27 s -> last shot = first shot for the loop).
ONE monster: GRINNER v8 (ep3/grinner_geo.py). Blood = blocky cube objects only (paw prints, splats, drips). No gore.
Look: rainy night forest, procedural 16x16 pixel blocks (ep3/pixtex.py), cool moonlight vs Nova's warm flashlight.

| t (s) | shot | beat |
|---|---|---|
| 0.0-1.5 | 01_hook_shoe | HOOK: ECU Nova's red high-top in the rain - a blocky bloody CAT PAW PRINT on the toe; a blood splat by the shoe, drops popping |
| 1.5-3.2 | 02_nova_cu | Nova looks down at her shoe, flashlight underglow, then lifts her eyes |
| 3.2-5.4 | 03_pov_prints | low dolly along the trail: her beam finds a line of bloody paw prints leading into the dark trees |
| 5.4-8.0 | 04_forest_wide | wide: tiny Nova follows the prints through tall wet trees; LIGHTNING at 7.0 s |
| 8.0-9.6 | 05_feet_track | low tracking on her feet beside the prints (puddles catch the beam) |
| 9.6-11.4 | 06_bushes | she pushes through wet bushes, leaves shake; distant metal creak |
| 11.4-13.0 | 07_entrance | from behind: the prints end at a black opening in a ruined stone wall, chains hanging inside |
| 13.0-14.6 | 08_nova_listen | CU from inside the dark: she hears the creak, slowly raises the flashlight |
| 14.6-15.2 | 09_pov_dark | POV: beam climbs a cobble floor spotted with blood... silence |
| **15.2** | **10_REVEAL** | **MUSIC HIT: the beam snaps up - the grinner's LAIR: dozens (48) of EMPTY iron cages hanging from log beams and stacked on the walls, doors open** |
| 17.6-19.2 | 11_swing_cage | one cage is STILL SWINGING; orange fur tuft + blood inside |
| 19.2-20.8 | 12_nova_react | Nova's face, one step back |
| 20.8-22.6 | 13_cage_rows | dolly past rows of stacked empty cages, claw gouges on the stone |
| 22.6-25.0 | 14_behind_her | Nova frozen, lit by her beam; something BREATHES behind her - over her right shoulder the grin rises out of the dark |
| 25.0-26.4 | 15_grin | rack to the grin: deep sockets, uneven teeth, head tilts |
| 26.4-28.6 | 16_title | both in frame; title **FOLLOW THE PAWS.** (26.8-28.4) |
| 28.6-30.0 | 17_loop_shoe | ECU of her shoe again (same framing as frame 1): one blood drop from the grin lands beside it -> loops to frame 1 |

Cameras: every shot has a 9:16 camera (primary) and a 16:9 long-version camera (`--camera long`, own framing: same path,
15 % tighter lens, subject moved to the left third; per-shot overrides via `long=` in SHOTS). Long framing is a first pass.
Audio: ep3/audio.py (30 s circular, synthesized + CC0 sfx-library), ~ -11 LUFS, true peak <= -1 dBTP after AAC.
Creature inspired by SCP-096 by Dr Dan (scpwiki.com/scp-096), CC BY-SA 3.0 - credit in the description.
