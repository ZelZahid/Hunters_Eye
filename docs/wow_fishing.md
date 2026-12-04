# wow.py — the World of Warcraft fishing helper

A small offshoot of Hunter's Eye. It does not touch `main.py` or anything Diablo II; it reuses the
engine's screen capture, its reference-image check and its key presses, and adds two detectors: the
engine's first **ear** (`core/sound_match.py`, hears one particular sound in what the speakers are
playing) and **spot watch** (`core/spot_watch.py`, notices something suddenly appearing at one spot).

It reels in on **either** sign of a bite, whichever comes first: the **splash heard**, or the
**lure seen bobbing**. On Zel's four recordings the lure was seen 0.3-0.45 s before the sound was
heard, and each covers for the other: the sound when the lure is off screen or covered, the sight
when the game's sound never reaches the program.

> ## ⚠ Read this first: it can get your account banned
> World of Warcraft is an **online** game. Blizzard's terms of use forbid automating gameplay with
> third-party programs, and fishing bots are one of the best-known things they look for. An
> account caught running one can be **suspended or permanently banned**. `wow.py` reads only
> pixels and sound (no memory reading, no injected code), but that does not make it allowed.
> Use it at your own risk, on an account you are prepared to lose.

## The fishing panel — `python wow_gui.py`

The easiest way to run it (`pythonw wow_gui.py` on Windows for no console window). It starts and
stops `wow.py` for you and shows, live:

- **Which code is running**, next to the title and in the window's title bar: `v0.027` on a released
  version, `v0.027 +3 on fishing-speed (ddb992b)` three commits after it on a branch, and `, with
  unsaved edits` when files changed since the last commit. Every log starts with the same line
  (`code: ...`), so a log can be matched to the code that wrote it.
- **Auto-pause** — a countdown, 30 minutes by default (10 to 120 in the box next to it). When it
  reaches zero the helper pauses itself and plays three falling tones, so it never fishes on for
  hours while you are away. **Every F5 press — pause or resume — starts the 30 minutes over**, and
  so does the panel's Pause/Resume button, which does exactly what F5 does.
- **This session** — the session length, which counts **only while actually fishing** (it stands
  still while paused, auto-paused, with WoW not in front or with wow.py stopped), fish caught, the
  catch rate per hour of that fishing, one fish every how many seconds, bites reeled in and what
  became of them (caught, got away, or nothing), casts missed, the success rate, and the last catch.
- **Earnings** — what the session's catch is worth to a vendor, and that per hour of fishing, in
  gold, silver and copper.
- **Catches** — every fish caught, how many, its share, its vendor price, what they are worth and
  how many an hour. A fish with no price yet is in red: **double-click it** and type the tooltip's
  "Sell Price" (`24`, `2s 40c`, `19s`, `1g 5s`). If OCR ever misreads a name into a new "fish",
  pick it and press **It's a misreading of...** to fold it into the right one.
- **All time** — every catch ever counted, from `recordings/wow/catches.csv`.
- **Log** — everything `wow.py` prints. **Setup** — where the chat box is (below).

Closing the panel stops `wow.py` too. `F5` and `End` keep working while it runs.

## Counting catches — the chat box

`wow.py` reads WoW's chat box (bottom left) for the green **"You receive loot: [...]"** lines.
There is **no list of fish built in**: whatever the chat says was looted is counted under that
name, and a name never seen before is added by itself (price unknown until you set one).

| file | what | in git? |
|---|---|---|
| `assets/wow/fish_prices.json` | the starting prices, from Zel's tooltips on 2026-11-25 | yes |
| `recordings/wow/fish_prices.json` | **yours**: new fish, prices typed into the panel, merged misreadings. Wins over the one above | no — `git pull` never touches it |
| `assets/wow/chat.json` | where the chat box is by default (WoW's default layout at 1920x1080) | yes |
| `recordings/wow/chat.json` | **yours**, written by the panel's *Set chat area* | no |
| `recordings/wow/catches.csv` | one row per catch, every session | no |

The starting prices are each tooltip's **Sell Price** line, which is what a vendor pays: Raw
Brilliant Smallfish 19c, Raw Slitherskin Mackerel 18c, Raw Longjaw Mud Snapper 20c, Oily Blackmouth
24c, Raw Rainbow Fin Albacore 26c, Darkshore Grouper 30c, Raw Bristle Whisker Catfish 40c, 19 Pound
Catfish 19s. (Zygor's own "Vendor" line disagreed for the fish — it showed 1-4c — but agreed for the
19 Pound Catfish; the game's line was taken.)

**If your chat box is not where the default says** (moved, resized, another font size, another
resolution), open the panel's **Setup** tab, press **Set chat area...**, click into WoW, and drag a
box around the chat text in the screenshot it shows. Then **Test chat reading** with a loot line
on screen (or `python wow.py --read-chat`): it lists every line it sees and marks the loot ones.

### How it reads the chat — `core/text_feed.py`, then OCR

Reading the whole box every time cannot tell an old "You receive loot: [Snapper]" from a new one:
same words, one line higher. What tells them apart is that **old lines slide up**. So the box is
captured 4 times a second (about 400x180 pixels, 3-9 ms a look) and `core/text_feed.py`, a new
detector that knows nothing about WoW, works out which lines are new:

1. **Ink.** The brightest colour channel (the loot green is 0,160,0 — a grey conversion makes it
   94, EH#48), then a morphological top-hat, which keeps thin bright strokes and drops the smooth
   world behind the see-through box — dark water and bright fog alike.
2. **Lines.** Chat lines are 18 px apart at 1080 p with WoW's default chat font — and 16 px with
   the smaller font Zel's chat had on 2026-11-25. So the pitch in `chat.json` is only the starting
   guess: `wow.py` measures it off the chat picture (`text_feed.estimate_pitch`, about 2 ms) **only
   when the box does not line up with the last look**, and switches when two such looks agree on
   another pitch with no line read in between (the log says so). A box that reads fine is never
   re-measured: lines with an icon (a friend coming online) are 4-6 px taller, and on 2026-12-04 a
   box with two of them measured 21 (the log said 36) where the font's pitch is 18 - the old reader,
   which measured every look at the start, switched and missed every catch for 1.7 minutes (EH#55).
   If your chat font is not the default, run **Set chat area** once: it measures and saves the
   pitch. It is only measured off **4 or more lines**: one line "measured" 10 px (the spacing of its letters), three lines 21 more
   often than 18, and on 2026-12-03 each wrong switch lost a catch (EH#54). They are cut in the
   middle of the gap rows, and the cut **stays put** while it is still in a gap: with five almost
   empty rows between lines, "the emptiest" changed as old lines faded, the cut hopped 4 px and the
   box lost itself 30 times in 80 s. Each new line is still read at the picture's own best cut. A
   line cut off by the box's edge is left alone until it is whole.
3. **Matching.** A line matches itself in the next picture by correlation of its ink, faint ink
   (the background showing through) zeroed first. Measured: the same line two frames apart over
   moving grass 0.90-1.00, a line fading to 60% still matches; different lines at most 0.58, loot
   lines for two different fish 0.47. Threshold 0.75.
4. **Alignment.** The new picture should be the old one with its top lines gone; whatever is left
   below is new. A picture that lines up with nothing (the box scrolled by hand, a monster walking
   behind an empty box) is "cannot tell" and counts nothing — it never guesses a whole box is new.
5. **Junk on top.** A line fading out can stay bright enough to be a line but too faint to match
   itself (on the recording over grass, at 35-45% of its brightness), and a glint behind the empty
   top of the box can look like a line. Both sit above the lines that still match, so when nothing
   lines up, up to 3 top lines that match **no** old line are set aside and the alignment is tried
   again. A line seen before is never set aside (that could hide a real repeat).

Only new lines with the loot green in them (334-344 green pixels on a loot line in a screenshot,
180-223 in a compressed video, 0 on every other line measured) are OCR'd. **Guild chat is green
too** — a paler green, 64,255,64, where the loot words are pure 0,170,0 — so only fully saturated
green counts (saturation 200 and up; guild chat's is 191). At the old 150 every guild line was
OCR'd as a loot line and logged in red as "could not be read". A loot line takes about 0.1 s to read, so OCR runs once per catch. Every line of Zel's chat
screenshot read exactly; the opening bracket is sometimes read as `(` and is allowed for. A misread
letter snaps to the closest known name (`Raw Longiaw Mud Snapper` → `Raw Longjaw Mud Snapper`),
but only to a name with the same numbers in it — `17 Pound Catfish` and `19 Pound Catfish` are 94%
alike and different fish.

Measured on all four recordings: the two loot lines in the fourth (Gaffer Jack and Raw Rainbow Fin
Albacore at 28.5 s) counted once each, the moment each arrived; nothing counted anywhere else,
including a crab walking behind the empty box in the first.

**The one case pixels cannot settle, said plainly.** A box showing nothing but the same loot line
(eight Snappers in a row) looks exactly the same after a ninth arrives. `text_feed` flags that as
*ambiguous* rather than inventing a line. `wow.py` knows one more thing — it just reeled in a bite —
so when it reels in, no new loot line arrives within 5 s, the box looked ambiguous meanwhile, and
the bottom line is a loot line, it counts that fish once more, marked **inferred** (in the log, the
panel and `catches.csv`). A fish that got away cancels it. Any other line in the box (a skill-up,
another fish, NPC chatter) makes the case unambiguous again.

**Why 2 of 3 Snappers were missed on 2026-11-25** (EH#52): Zel's chat lines were 16 px apart and
`wow.py` cut them at 18. Every line was cut 2 px further off than the one above, so the box stopped
lining up with itself — the log said "the box changed all at once" 26 times in 7 minutes — and
the loot lines that arrived in those moments were never counted. Read at the measured 16, the same
chat counts every Snapper once, when it arrives (card V-420, on a crop of his own screenshot).

Loot that arrives while paused is not counted as fishing, except in the first 3 s after the pause
(the fish reeled in just before it).

## Running it

One-time: `python -m pip install -r requirements.txt` (this adds `pyaudiowpatch`, Windows only,
which is what lets a program hear the speakers' output).

| command | what it does |
|---|---|
| `python wow.py --dry-run` | **Try this first.** Watches and listens exactly as the real thing does, but prints `would press F` instead of pressing. |
| `python wow.py` | The real thing. Keys are only pressed while WoW is the window in front. |
| `python wow.py --replay FILE` | Offline: lists every splash heard in a recording (`.wav`, or a video if `ffmpeg` is installed) and, for a video, every time the lure was seen bobbing. Nothing is pressed. |
| `python wow.py --check-audio` | **If the splash is never heard live.** Listens for 15 s (play WoW, or one of your fishing videos), prints how loud it was each second, saves what it heard to `recordings/wow/`, and says how many splashes were in it. "No sound at all reached wow.py" means the program is listening to the wrong device. |
| `python wow.py --list-audio` | The sound devices it can listen to, with the Windows default marked. |
| `python wow.py --read-chat` | One look at the chat box: every line it sees, the loot lines read, and the picture saved as `recordings/wow/chat_check.png`. The panel's *Test chat reading* runs this. |
| `python wow.py --auto-pause 45` | Auto-pause after 45 minutes instead of 30 (10, 15, 20, 30, 45, 60, 90 or 120). |

Every run writes a log to `recordings/wow/wow_<date>_<time>.log` with more than the console shows:
the sound level every 10 s (or "nothing at all from ..."), every loud sound that was **not** taken
for a splash and which test it failed, the fishing bar and the lure coming and going, and every
bite that was noticed but not acted on, with why (paused, WoW not in front, not fishing yet, the
lure only just landed). When a fish is missed, that file is what to send.

Hotkeys, global like Hunter's Eye's (they work while WoW has focus):

| key | effect | sound |
|---|---|---|
| `F5` | pause, and press again to resume. **Either one restarts the auto-pause countdown** | pause: two falling tones; resume: two rising tones |
| (none) | auto-pause: 30 minutes with no `F5` | three falling tones |
| `End` | quit, and print how many were reeled in (and whether by sound, sight or both) / missed, what was caught, the catch rate and what it is worth | |

`F5` reaches WoW too (by default it targets party member 4 — harmless when solo).

## What it does

```
  cast (F) --> fishing bar appears --> watch the lure and listen
                                         |
      splash heard, or lure bobbed ------+--> press F at once (reel in)
        (not in the first 1.5 s: that is the lure landing)
      "Your fish got away!" appears -----+
      the bar went away, no bite --------+--> wait a random 1-6 s --> cast (F) --> ...
      no bite for 30 s ------------------+--> press F (restart), then the same wait
```

Every cast press is held for a random 0.2–0.6 s, most often about 0.3 s; a reel-in is a quick tap,
0.07–0.18 s, most often 0.1 s. If three casts in a row never
bring up the fishing bar (not facing water, wrong key) it stops and says why rather than pressing
forever.

## Settings

At the top of `wow.py`, under `SETTINGS`. Edit, then restart.

| setting | default | meaning |
|---|---|---|
| `FISH_KEY` | `f` | the key that reels in and casts |
| `RECAST_DELAY_SECONDS` | `(1.0, 6.0)` | random wait before each cast |
| `NO_SPLASH_TIMEOUT_SECONDS` | `30.0` | bar up this long with no bite → press anyway and restart |
| `LISTEN_FOR_SPLASH` / `WATCH_LURE` | `True` / `True` | which signs of a bite to use; either one reels in |
| `AUDIO_DEVICE` | `None` | `None` = the Windows default speakers; else part of a device's name from `--list-audio`, for when WoW plays its sound somewhere else (a headset) |
| `LURE_CHECKS_PER_SECOND` | `20` | how often the lure is looked at (about 2 ms a look) |
| `KEY_HOLD_SECONDS` / `KEY_HOLD_TYPICAL_SECONDS` | `(0.2, 0.6)` / `0.28` | how long each **cast** press is held |
| `REEL_KEY_HOLD_SECONDS` / `REEL_KEY_HOLD_TYPICAL_SECONDS` | `(0.07, 0.18)` / `0.1` | how long each **reel-in** press is held: a quick tap, so a game that acts on the key coming up is not kept waiting |
| `WINDOW_TITLE` | `World of Warcraft` | the window it looks at and must be in front |
| `AUTO_PAUSE_MINUTES` | `30` | pause by itself after this long with no `F5` (the panel and `--auto-pause` override it per run) |
| `READ_CHAT` | `True` | count catches from the chat box |
| `SUCCESS_RATE_PERCENT` | `(90, 99)` | keep the success rate in this band by letting a bite go now and then (below); `(100, 100)` reels in every bite. The panel's Setup tab changes it at once, even while fishing; `--success-rate 85-95` sets it for one run |

**The timeout decides which slow bites are abandoned.** The cast bar lasts about 30 s. In the
reference video the second cast's splash was heard 20.2 s after its bar appeared (bar at 17.0 s,
splash heard at 37.18 s), so 20 s would have restarted just before it. Zel tried 15 s in game, then
20 s, then found it "keeps reeling in the fish before the fishing bar runs out" and asked for 30 s
(v0.025).

## The success rate, and missing on purpose

**Success rate** = casts that **caught a fish** ÷ casts that ended. Pressing the key on a bite is
not a catch - the game still decides - so every reel-in waits up to 6 s for its result and is filed
as one of three:

| result | how it is known |
|---|---|
| **caught** | a "You receive loot" line arrived in the chat (with chat reading off: no "got away" seen) |
| **got away** | "Your fish got away!" appeared. On Zel's recordings it shows on the very frame the lure vanishes after the press. |
| **nothing** | neither, within 6 s: an empty line (reeled in on a splash that was not this lure's bite), or a loot line the chat reader did not see |

A cast that ended with no reel-in (the bar went with no bite, or nothing bit for 30 s) is a miss.
Four caught of five casts is 80%. A reel-in still waiting for its result is in neither number yet.
The panel shows the rate under *This session*, and *Bites reeled in* says what became of them:
`16 (4 caught, 3 got away, 9 nothing; 5 missed)`.

Until 2026-12-03 the rate counted **key presses** as successes. Zel's 2026-12-02 run reeled in 16
bites and caught 4, and the panel called that 76%.

Zel asked (2026-11-26) for it to stay between 90% and 99% rather than sit at 100%, missing a fish
now and then on purpose, with the band a setting. `routes/fishing.SuccessRateKeeper` decides, one
bite at a time:

- Under 10 casts it never lets one go (one catch of one is 100% and means nothing).
- When the rate reaches the **top** of the band it starts letting bites go — each with a 35%
  chance, **never two in a row** — until the rate is back at the **bottom**; then it reels in
  everything again. So the rate drifts through the band rather than sitting on one number.
  Simulated over 600 bites with 2% real misses: 89.7-99.0% after the first 100.
- A bite let go is **reeled in late**, a random 4-7 s after it (Zel's idea: what someone too slow
  would do), so the fish is gone. If the game ends the round first ("Your fish got away!", or the
  bar goes), nothing is pressed. The log says `letting this one go on purpose` each time.

The rate is per run of `wow.py`; the panel's figure adds up the whole session (restarts included),
so the two can differ a little after a Stop and Start. The band in use is shown next to the rate
(*kept in 90-99%*); a change in the Setup tab reaches `wow.py` at once, as two words on its input
(`success_low_90`, `success_high_95`), and the card follows when `wow.py` reports it back. **This does not make automating WoW any less
against Blizzard's terms** (see the top of this file).

**Not measured:** how long WoW keeps a fish on the hook after the splash (below: at least 0.7 s). If
4 s is still in time, a "let go" bite is caught anyway - the log then says `the late reel-in: caught`,
and it counts as caught, because the rate is what really happened. Widen `fishing.LET_GO_DELAY` if
that keeps happening. (An earlier log seemed to show exactly that, a catch 5 s late; it was the chat
reader counting two older loot lines again, 17:24:33 on 2026-11-25.)

## How it decides

### The lure — the cog over it, then `core/spot_watch.py`

**Finding it.** WoW draws a small **cog icon** over whatever the interact key would use, and while
fishing that is the lure. The cog is UI art: the same size and look on any water, in any light, at
any camera distance, which the lure itself is not (a template of the lure cut from one recording
scored only 0.5-0.7 on the others). The cog scored **0.96-1.00** in all four recordings and at most
0.64 when no lure was out (`assets/wow/bobber.json`, threshold 0.85). The lure sits a fixed
distance below it: **4 px left, 91 px down** at 1920 wide, measured the same in all four.

**Watching it.** A bite throws up white spray around the lure, and the lure dips and jumps. What
is counted is the **colourless, bright** pixels (saturation ≤ 44, and at least **1.6 times the
patch's own median brightness**) in a 72x72 patch on the lure. Water, even choppy water, has 10-40 of them; a bite 100-220. A bite is a frame with at
least **3x the patch's recent median plus 1.2% of the patch** (60 px at 1920 wide). The recent
median is its own per lure, so calm and choppy water each set their own bar.

| | result on the four recordings (2 min 42 s of fishing in all) |
|---|---|
| bites seen | **9 of 9**, at 20, 12 and 8 looks a second |
| false alarms | **0** - including the mouse pointer crossing the lure (it reached 102 of the 114 needed) |
| how early | 0.0-0.25 s **before** the splash sound starts, so 0.3-0.45 s before the ear hears it |
| cost | searching for the cog: 4 ms, 4 times a second, at half size; watching: 2 ms a look on a 140x220 capture |

**Why "bright" is relative to the water (2026-12-03).** It used to be a fixed brightness of 95,
measured on the four recordings, all in daylight. Zel's 2026-12-02 run most likely fished in a darker
scene (the log read `calm water 1` where the recordings read 5-15) and the eye saw only 3 of 16 bites: the rest
waited for the splash **sound**, about half a second later. Darkened in software, the four
recordings show why - spray is only about 1.6-2x as bright as the water around it (water median
44-61, spray 95-110), so the fixed 95 sat right at the top of it:

| brightness of the recordings | fixed ≥ 95 | ≥ 1.6 x the patch median |
|---|---|---|
| 130% | - | 9 of 9 |
| 100% | 9 of 9 | 9 of 9 |
| 70% | - | 9 of 9 |
| 60% | **0 of 9**, and 1 false alarm | 9 of 9 (at 50%) |
| 45% | 0 of 9, and 1 false alarm | 9 of 9 |
| 35% / 30% | 0 of 9 (35%) | 9 of 9 (30%) |
| 20% | - | 6 of 9 |

("-" = not measured.)

No false alarm at any brightness, at 15 and 30 looks a second. 1.4 fired on wave crests, 1.75 missed
a third of the daylight bites; 1.55-1.65 all behave like 1.6. The setting is `value_ratio` in
`assets/wow/bobber.json` (remove it to go back to the fixed 95). Card V-320.

Two lessons from tuning it. Asking for two bite frames in a row instead of one lost 4 of 9 bites at
12 looks a second (the spray lasts about a quarter of a second), so the ratio, not a second frame,
is what keeps one odd frame out. And the first second after the lure appears is never judged: that
is the lure **landing**, which throws up its own small splash.

### The splash — `core/sound_match.py`

A splash is noise, and no two splashes have the same waveform, so it is not matched as a waveform.
What repeats is the **spectrum**: how the energy spreads over 19 frequency bands (180 Hz–7.5 kHz).
Three tests must pass on the same moment:

| test | threshold | splashes in the video | best non-splash in the video |
|---|---|---|---|
| **sudden** — louder than the last 2 s (dB, averaged over the bands) | 15 dB | 37–54 dB | 28–30 dB (ambient fading in after near-silence) |
| **loud for this place** — louder than the loud end (90th percentile) of the last 15 s | 8 dB | 16–24 dB | 1.8–2.3 dB |
| **shaped like the reference** — spectral correlation with the best of `assets/wow/splash/*.wav` | 0.78 | 0.85–0.99 | −0.4 for a tonal sound; a spell 0.71 (at 44.1/16 kHz) |

The first test alone was not enough: the ambient sound of the water fading in at 16.0 s rose 29 dB
over the near-silence before it. The second test is what separates it (+1.8 dB). The third is what
makes it *that* sound rather than *any* loud sound.

**A library, not an average (v0.025).** Splashes come in several distinct sounds. The reference is
now **8 clips** (`splash_1-3` from the first recording, `4` from the second, `5-8` from the third),
and a sound is compared with each and scored by the best. Each clip's fingerprint is the **first
0.3 s** of the sound, because that is the moment the matcher decides on; the loudest part, used
before, comes later for one variant and matched a spell's crackle better than its own start.

Measured on all four recordings, each converted to 16, 44.1 and 48 kHz: **every splash heard, 0
false alarms** (30 of 30). Leaving a recording's own clips out of the library still hears all of
its splashes, which is the case that matters for a new fishing spot. The threshold went from 0.70
to 0.78 because one loud spell sound in the third recording scored 0.67 at 48 kHz but 0.71 at 44.1
and 16 kHz - many PCs run their speakers at 44.1 kHz.

**Thin margins, said plainly.** A splash is reported the moment all three tests pass, which is
typically right when "louder than recently" crosses its +8 dB, so the replay shows +8 to +10 there.
In the first recording a wave breaking on the shore has a splash's shape and peaks at +7.5 dB, just
under. The lure watcher is the stronger of the two signals; the sound is the backup.

Measured results on the reference recording (57 s, three splashes):
- **3 of 3 splashes heard, 0 false alarms**, at both 48 kHz and 16 kHz.
- Leave-one-out: each splash is still heard with the reference built from the other two only.
- Any threshold from 4 to 14 dB for the second test gives the same 3-of-3, 0 false alarms.
- A second splash only 3.5 s after the first is heard (a heard splash is kept out of the
  "recent loudness" it would otherwise raise). One 12 dB quieter is heard; 18 dB quieter is not.
- Heard **0.13–0.25 s after the sound starts**. The matcher costs about 3% of one CPU core.

### The screen — `core/presence.py`, the same check as Hunter's Eye's in-play guard

| what | how | measured on the video |
|---|---|---|
| the fishing bar | the word **"Fishing"** under the bar (`assets/wow/fishing_bar.json`) | bar up: 0.98–1.00; no bar: at most 0.38; threshold 0.70 |
| "Your fish got away!" | the **yellow letters only** — both screen and template are reduced to "which pixels are that yellow" first, so the water behind does not matter (`fish_got_away.json`) | message up: 0.77–0.86; no message: at most 0.20; threshold 0.60 |

The bar's green fill drains as the cast runs and other bars (monster nameplates) share its frame
art — a template of the bar's left end scored 0.78 on a nameplate — so only the label is used.
Both searches look in a region of the WoW window (fractions in the `.json`), captured as two small
rectangles 8 times a second.

"Your fish got away!" only counts when it **appears** while fishing: it stays on screen for a few
seconds, and with a 1 s recast it can still be showing when the next cast starts.

## Why the first version heard nothing on later recordings (v0.025)

Zel's second and third recordings (2026-11-24) missed every splash live. Offline, the v0.024
matcher missed them too: those splashes were variants the three reference clips did not have, and
a matched sound was kept out of the 2 s background as well as the recent level, so a long spell
sound that matched once stayed "sudden" and fired every 3 s. Both are fixed (the library, and
"matched" sounds now count toward the background but not the recent level).

But on the recordings Zel *said* it heard **nothing at all**, and the console prints `splash heard`
for every match whether or not it presses. So the other suspect is the sound never reaching the
program live: WoW playing to a device other than the Windows default, or a device that only
delivers while something plays. That is what `--check-audio`, `--list-audio`, `AUDIO_DEVICE` and the
10 s heartbeat in the log are for. Zel's timestamps (22, 58, 79 and 114 s) were also about 3 s
before the splashes in the audio (24.5, 61.5, 82.3, 117.0 s).

## How fast it reels in, and what that costs (measured 2026-12-03)

Zel's 2026-12-02 run: 16 reeled in, 4 caught, "too slow to react". Measured on the four recordings,
frame by frame (the spray seen by the eye, the lure vanishing when the key acts, the loot line):

| recording | spray seen | key acted | after | result |
|---|---|---|---|---|
| 1 (23-28-43) | 16.22 s | 16.63 s | 0.41 s | got away |
| 1 | 36.84 s | 37.21 s | 0.37 s | got away |
| 1 | 51.30 s | 52.18 s | 0.88 s | got away |
| 4 (00-24-51) | 27.14 s | 27.82 s | 0.68 s | **caught** (loot line 0.6 s later) |

So a press 0.68 s after the spray still catches, and in the first recording fish got away at 0.37 s
as well as at 0.88 s: those get-aways were not about speed. Two causes fit: a fishing skill close to
the zone's level, where the game lets some fish get away whatever you do (better pole, lure, or
skill reduces it), or the interact key not acting on the lure. Recordings 2 and 3 show what happens
with no press at all: no "got away", the cast simply runs out at 30 s.

How late wow.py presses, from the visible bite:
- **seen**: one look (50 ms at 20 a second) plus the capture, so about 0.05-0.1 s;
- **heard only**: the sound starts 0.3-0.45 s after the spray, and the matcher needs 0.13-0.25 s of
  it, so about **0.45-0.7 s** - the same as the press that caught, but with no room to spare.

On 2026-12-02, 13 of 16 bites were only heard, because the eye was blind in the darker water (above,
*Why "bright" is relative*). That is the speed fix: in the dark it sees them again. Each reel-in now
writes its own timing to the log - `key down for #3: bite seen 42 ms before` - and, when the eye did
not see it, what the eye saw instead (its peak spray against what a bite needs, and its brightness
cut-off). Every 10 s the log also says how many looks a second the eye really managed.

### Zel's runs of 2026-12-03: reaction is not what loses fish any more

Two recordings with their logs (23-19-12 and 23-23-02), every bite matched frame by frame. The eye
saw all 13 bites of the second run, the key acted 7-21 ms after it did, and the lure vanished
0.10-0.21 s after the spray began - for the fish that got away exactly as for the fish caught:

| run | bites | caught | got away | key acted after the spray |
|---|---|---|---|---|
| 23-19-12 (skill 5-7) | 8 | 3 | 5 (2 of them only heard, pressed 0.8-2.6 s late) | 0.14-0.21 s when seen |
| 23-23-02 (skill 8-13) | 12 in the video, 13 in the log | 8 | 5 | 0.10-0.21 s |

"Your fish got away!" appears on the frame the key acts. With the press as fast as it is, what
decides it is the **fishing skill**: WoW lets a fish get away now and then until your skill reaches
the zone's "no get-away" level (for Darkshore, 75 in Classic-era lists - check it for your game
version). At skill 5-13 the misses will keep coming whatever the timing; they drop as the skill
rises (each catch here raised it by one). A better pole or a lure adds to the skill for this.

The yellow text in the middle of the screen in this video is quest progress ("Darkshore Grouper:
2/6"), not a miss message, and it is never read as one (the "got away" check looks for its own
letters). The panel's count was what was wrong: it said 7 caught, the video shows 8 (EH#54).

## What the reference video showed

All three splashes in the video ended with **"Your fish got away!" 0.2–0.6 s after the splash
sound began** (16.42 → 16.65 s, 37.05 → 37.25 s, 51.60 → 52.20 s). That looked like a very short
window; measured again on 2026-12-03 (above), "got away" appears the moment the key acts, and a
press 0.68 s after the spray caught a fish in another recording - so it was not the window.
`wow.py` presses about 0.15–0.25 s after the sound starts, which is inside it, but not by much.
Two things decide whether that is enough, and neither can be checked from a recording:
- **Does WoW act on the key going down, or coming up?** Modern clients act on key-down by default
  (the `ActionButtonUseKeyDown` setting). If yours acts on key-up, the 0.2–0.6 s hold delays every
  reel-in by that much and most fish will get away — lower `KEY_HOLD_SECONDS` to fix it.
- Whether the window really is that short, or whether the fish in the video got away for another
  reason (pressed too early, the interact key not aimed at the bobber).

## Not tested, and why

**The catch counter and the panel (2026-11-25)** were built from Zel's chat screenshot and the two
loot lines in his fourth recording; the panel was tested against a stand-in for `wow.py` (T-406 to
T-410). Not yet seen live: the default chat area on his screen (the recordings' layout), a long
session's worth of loot lines, the inferred count in a box of repeats, and the Set chat area
screenshot on Windows. `python wow.py --read-chat` with a loot line on screen is the first check.

v0.024 was measured on one 57-second recording, then **tried by Zel in game on 2026-11-24 ("works
like a charm")**; later runs missed splashes (above). v0.025 is measured on all four recordings,
not yet in game. Still untested:
- **The lure watcher live.** It needs WoW's soft-target interact icons (the cog), which come with
  an interact key; if no cog appears over your lure, the log says `watching the lure` but never
  `lure found`, and the sound still works on its own. Keep the mouse pointer off the lure: it is
  white, and crossing the lure came within 12 pixels of reading as spray.
- **Other places and sounds**: combat, other players' splashes, music, a city. Another player's
  bobber splashing nearby will sound like yours — there is no way to tell them apart by ear.
- **Other UI layouts or scales.** The templates were cut at 1920×1080. A different resolution is
  handled (the template is rescaled to the window width), a different *UI scale* or an addon that
  moves the cast bar is not — widen `search_region` in the `.json`, or re-cut the template.
- The "got away" template came from a cropped screenshot, assumed to be at 1920×1080 scale; it
  matched the video's own frames (0.77–0.86), which supports that.
- **macOS**: there is no system loopback, so it cannot hear the game. A virtual device such as
  BlackHole would be the way in (parked in `todolist.md`).

## Adding another sound

`core/sound_match.py` knows nothing about fishing. To listen for something else, put a few `.wav`
clips of it (16-bit, any sample rate, cut roughly — half a second either side is fine) in a folder
and hand that folder to `load_reference_folder()`. Check it with `python wow.py --replay` on a
recording first: the thresholds were tuned on a splash, and a different sound may need different
ones.
