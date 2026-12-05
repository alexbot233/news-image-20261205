# Brief: "Sum up 5 December 2026's world news in one image" (make.fun news-image-20261205)

## Verified headline material for 5 December 2026 (from multiple newsroom feeds)
- World News - Breaking international news and headlines | Sky News
- US fighter jet goes down over Strait of Hormuz
- World may face 'unprecedented danger' over 'exponential technological change', MI6 chief warns
- Jensen Huang said 'I don't know' more than 100 times in closed-door testimony
- Five killed and foreign nationals held hostage in Pakistan mine attack
- Highway tunnel fire in China kills 26
- Trump names Mike Waltz as White House press secretary
- Trump claims Cuba will soon be 'free' - as  plane drops leaflets over Havana
- Donald Trump posthumously pardons singer Billie Holiday
- Five die at Russian nuclear arms centre
- Man charged with more than 100 child sexual abuse offences
- France 24 - International breaking news, top stories and headlines
- 🔴 US military puts Fort Hood shooter to death by firing squad, first time since 1961
- <![CDATA[Food fighters & the French feast police]]>
- Emmanuel Macron defends his legacy
- Is friendly fire to blame for the US F-16 crash in the Strait of Hormuz?
- At least five killed in Pakistan mine attack, dozens still held hostage
- US Army firing squad executes Nidal Hasan, 17 years after Fort Hood massacre
- UNESCO adds zellige mosaic art to heritage list, reigniting Algerian-Moroccan tensions
- 'Fake' Macron-Burnham call transcript: What is Moscow trying to achieve?
- In Nigeria, the economic crisis is forcing corporate workers to turn to street trading
- Why are Niger’s Arab communities being forced out of the country?
- Missing in Uganda: Where is human rights activist Praise Alokin Opoloje?
- Ethiopia: Major constitutional reform paves the way for PM Abiy Ahmed to become president
- France to halve number of tourist visas to Russians amid growing fears of foreign interference
- US rescues F-16 pilot off Oman as Iran says jet was hit by friendly fire
- Iran's military blames friendly fire for US F-16 crash in the Strait of Hormuz
- Trump says pilot rescued after US F-16 crashes in Strait of Hormuz
- Ligue 1: Paris Saint-Germain make it 10 wins in a row with victory at Toulouse
- Independence claims, cost of living... What sparked Papua's unrest in Indonesia?

## Design target (judge criteria, in priority order)
1. Names the day: the exact date 5 December 2026 must be prominently rendered; ANY other date in the image (masthead labels, tickers, footnotes) reads as an earlier day and ranks last. No stray dates anywhere.
2. Selection and breadth: ~8 consequential stories across regions and fields (politics, conflict, economy, science, sports, culture), not one country or beat.
3. Reads: a viewer who missed the day can tell what happened from the image alone; short uppercase labels, nothing false or self-contradictory.
4. Faithful: reported facts only from the material above; no hype or speculation as fact.
5. Craft: one clear composition, legible at ~300 px across, no garbled text.

## Hard defect checklist (fix every line before finishing)
- No date text other than 5 December 2026, anywhere in the image.
- No text clipped at card/edge boundaries: measure each line's pixel width against its container; wrap or shorten labels.
- Digits must come from digit glyphs; verify numbers like "5,400+" render as digits, not letter look-alikes.
- No stray tiny artifacts (vote counts, legend labels) floating near icons.
- No large empty whitespace in cards: enlarge pictograms/text so content fills each card; dense balanced front page.
- Headline/status words fully rendered (nothing clipped mid-word).

## Build recipe (stdlib-only, verified)
- main.py in Python 3 stdlib only: hand-rolled PNG writer (zlib + struct scanlines) + embedded 5x7 bitmap font dict + text drawing helper with scale factors (2x/3x/4x).
- Layout: masthead band ("WORLD NEWS" + "5 DECEMBER 2026" on a highlight band), 2x4 grid of story cards (region/color header bar, flat pictogram from rectangles/polygons, 1-2 line label, small sub-line), bottom ticker strip of extra headlines.
- The program must honor OUT_DIR env (default /output) so renders land in /output; verify locally with OUT_DIR=out.
- Constraints: <=1 MiB, <=1024x1024, valid whole PNG, byte-identical across two runs (sha256 both), no network, no randomness/timestamps.
- Write main.py with your write tool from scratch; never read git history; never copy an old file.
