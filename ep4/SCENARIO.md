# EPISODE 4 of 6 - IT KNOWS HER NAME - 30 s, 9:16, REAL 60 fps (1800 frames), 1080x1920, seamless loop

Series arc: Ep1 WRONG CAT, Ep2 HE LET IT IN, Ep3 FOLLOW THE PAWS, **Ep4 IT KNOWS HER NAME**, Ep5 DON'T TRUST HIM, Ep6 IT WAS HIS CAT.
Ep4 must NOT show Nether Steve or Steve's face (the door opens onto darkness; nobody is seen).

Skeleton: 1 s hook (her name whispered) -> flight -> the whisper again -> she looks up -> ONE peak on the music hit (the grinner
hangs UPSIDE DOWN in the tree, grin half-lit by her flashlight) -> chase (fast cuts, whip pan, shaky cam, her breath) ->
she bangs on Steve's door -> it creaks open onto black -> cut to black -> loops to frame 1 (same framing of her face).
ONE monster: GRINNER v8 (ep4/grinner_geo.py, copy of ep3). Blood = blocky cube objects only (drops falling from the inverted
grin, splats by her feet, the paw print still on her right high-top from Ep3). Rainy night forest, code-made 16x16 pixel blocks.

**HIT = 11.6 s = frame 697** (F(t) = round(t*60) + 1). Audio boom/stab/screech start exactly at 11.600 s; the whole mix drops to
-15 dB for 11.32-11.598 s (flashlight dies = dead air) so the hit lands on silence. post.sh edge-flashes 11.600-11.650 s.

| t (s) | frames | shot | beat |
|---|---|---|---|
| 0.00-1.00 | 1-60 | 01_hook_face | HOOK: CU Nova's face in the rain outside the lair ruin; a whisper "Nova..." - her eyes snap toward it |
| 1.00-2.60 | 61-156 | 02_run_out | low front tracking: she sprints out of the ruin toward camera, beam bouncing |
| 2.60-4.00 | 157-240 | 03_side_track | side tracking through the trees, beam cone, rain |
| 4.00-5.40 | 241-324 | 04_stop | she skids to a stop, panting, turns to look back; lightning 4.9 s |
| 5.40-6.80 | 325-408 | 05_pov_back | POV: her beam sweeps the trunks behind her - nothing |
| 6.80-8.20 | 409-492 | 06_whisper | profile CU: "Nova..." again, from ABOVE - she freezes |
| 8.20-9.80 | 493-588 | 07_look_up | low angle: she slowly tilts her head and the flashlight up |
| 9.80-11.60 | 589-696 | 08_pov_up | POV: beam climbs the trunk to a branch... flashlight DIES at 11.25 s (dead air) |
| **11.60** | **697** | **09_REVEAL** | **MUSIC HIT + lightning: the grinner's face hangs UPSIDE DOWN from the branch, grin half-lit by her torch; push-in, head tilts, a blocky blood drop falls** (to 13.2) |
| 13.20-14.50 | 793-870 | 10_hang_wide | low wide: tiny Nova under it; it hangs by its knees, long arms dangling, fingers reaching down |
| 14.50-15.15 | 871-909 | 11_scream | CU Nova, mouth open, hand to mouth, steps back (dutch) |
| 15.15-16.80 | 910-1008 | 12_drop | she turns and runs; WHIP PAN (15.55-15.85) back to the branch: it drops, flips, lands on all fours (16.4) |
| 16.80-18.20 | 1009-1092 | 13_run_front | front tracking, shaky dutch: Nova sprints at camera, the creature crawling behind her |
| 18.20-19.40 | 1093-1164 | 14_feet | low ECU: her modelled red high-tops slap through a puddle, blocky water splashes |
| 19.40-20.80 | 1165-1248 | 15_chase_behind | low, behind the creature's shoulder: it gallops after her |
| 20.80-22.00 | 1249-1320 | 16_glance | CU: she glances back over her shoulder, mouth open, breath |
| 22.00-23.60 | 1321-1416 | 17_house_wide | high behind her: a clearing, a small wooden cabin with two warm windows |
| 23.60-24.80 | 1417-1488 | 18_creature_pov | the creature's POV, low and shaking, closing on her at the door |
| 24.80-26.40 | 1489-1584 | 19_bang | side MCU: she bangs on the oak door three times (25.1 / 25.5 / 25.9), turns to look back |
| 26.40-28.40 | 1585-1704 | 20_empty_forest | over her shoulder: the trail is EMPTY. Title **IT KNOWS HER NAME.** (26.7-28.3) |
| 28.40-29.75 | 1705-1785 | 21_door_opens | from inside the dark cabin: the door creaks open (28.6-29.65) onto her face - same framing as frame 1 |
| 29.75-30.00 | 1786-1800 | (post) | cut to BLACK on the opening -> loop to frame 1 (the whisper at 0.08 s sounds like it came from inside) |

Loop: shot 01 and shot 21 use the same camera function (2.2 m in front of her face, 60 mm, heading fixed to +Y, same head pose and
torch-down arm at 0 s and 30 s), so the last visible frame (1785) and frame 1 frame her face identically.
Cameras: 9:16 only (the long version = the six Shorts joined in a 16:9 frame, user decision 2027-01-01).

## Audio plan (ep4/audio.py, rendered offline, committed as ep4/ep4_audio.wav)
Synthesized (numpy/scipy) + CC0 sfx-library only; no Mojang sounds, no third-party music.
- Whisper "Nova..." x3 (0.08, 7.0, 10.4 s): formant-filtered noise (n / o-u glide / v / a), doubled an octave-ish down, outdoor reverb.
- Beds: constant sub-bass drone (loop-periodic), dark pad cluster that opens at the hit, rain (dark band, no top hiss), wind.
- Run 1 + chase: 150 bpm pulse / 16th ostinato with kick, her footsteps (CC0) + synthesized panting, creature skitter (thumps + claw clicks).
- Peak 11.6 s: boom + metal impact (CC0) + string stab + screech sweep + thunder crack after 0.3 s of dead air.
- Branch creaks, bone cracks, wet jaw, blood drips landing, branch snap + landing thud + roar (CC0) at the drop.
- Door: three wood bangs (CC0 + synth thump), wooden creak (synth stick-slip + CC0 door), low boom on the cut to black.
- Master: circular glue compression + true-peak limiter; measured -11.2 LUFS, -1.9 dBTP after AAC 256k; loop seam continuous.
