# Budapest Morning Brief – daily runbook

Produced every day for Balázs Tahy (Budapest-based M&A / PE professional, partner at an exit-advisory firm). Audience: sophisticated investors, PE firms, senior executives.
Format: **bilingual**. Part one (Hungary) and the name-day segment are in **Hungarian**; the episode then switches to **English** for Europe and European private equity.

## 1. Setup (fresh cloud session)
- Attach the repo with push access (add_repo TahyBalazs/morning-brief, access "push"), then clone it to /home/claude/morning-brief (git clone --depth 1).
- `pip install --break-system-packages -q kokoro-onnx soundfile onnxruntime sherpa-onnx`
- Download models into /home/claude/models (all from GitHub releases):
  - https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
  - https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
  - https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2 → extract with `tar xjf` so that /home/claude/models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11/voice.bin exists (Hungarian voice)
- ffmpeg is preinstalled.

## 2. Research (last ~24 hours; weekend editions cover since the previous episode)
Use WebSearch (standard first, extended if thin) and WebFetch on the actual articles. Aim for 8–15 searches. Hungarian-language sources are welcome for part one.
1. **Hungary – politics and economy.** Government, parliament, Fidesz/Tisza, accountability cases, budget/EU deficit procedure, MNB, forint, inflation, GDP, energy, major corporate/investment news, regulation affecting business. **Exclude anything about Debrecen or other purely local/municipal news.** Sources: telex.hu, hvg.hu, index.hu, portfolio.hu, bbj.hu, kiszamoloblog daily summary, hungarytoday, dailynewshungary, euobserver "Day N of the Tisza government".
2. **Europe – politics and economy.** EU institutions, ECB, euro-area data, national politics in major EU states, CEE neighbours, trade, energy, Ukraine-related EU decisions. Sources: euronews, Reuters/AP via Yahoo, euobserver, politico.eu, fxstreet/ING Think.
3. **European private equity only – lower to mid-market focus.** Buyouts, minority/growth deals, add-ons, exits and fundraises involving European targets or European managers (UK, DACH, France, Benelux, Nordics, Southern Europe, CEE), ticket sizes roughly below €500m. **No US or Asian deals.** Market themes only where they concern Europe (financing conditions, continuation vehicles, succession deals). Sources: realdeals.eu.com (deals €200m or less), unquote, privateequitywire.co.uk, cfnews.net, pe-magazin.de / Finance Magazin, bbj.hu and CEE outlets, firm press releases.
4. **Name day and "on this day".** Today's Hungarian name day(s) from a fetched calendar (search "névnap <hónap> <nap>"); one verified historical fact for today's date, preferring Hungarian, European or business history (check against a fetched page); or a Hungarian folk custom tied to the date.

Check every figure, name and date against a fetched source. Never invent facts. If a section is quiet, say so briefly.

## 3. Script (save as scripts/YYYY-MM-DD.txt)
- Length ≈1,900–2,200 words in total (≈20 min at the slower pace Balázs approved on 15 December 2026): Hungarian part ≈800–900 words, English part ≈1,000–1,200 words.
- Tone: seasoned financial journalist – confident, precise, neutral; no opinion on parties or candidates. Short sentences. The investor "so what" where genuinely useful.
- Wording entirely your own; no copying article structure.
- **Hungarian part:** natural, idiomatic Hungarian in the register of a quality news programme (e.g. InfoRádió). Numbers, dates and percentages written out in Hungarian words ("öt és fél százalék", "harmincegymilliárd forint", "december tizennegyedike"). No symbols; spell out institutions ("Európai Központi Bank", "Magyar Nemzeti Bank") rather than abbreviations, except EU.
- **English part:** numbers as words ("five and a half per cent", "twenty twenty-seven"); no symbols (%, €, &); well-known abbreviations only (ECB, EU, IPO, GDP).
- **Foreign names in the English part:** for names an English voice would misread, add an entry to tools/names.json ("Name": "IPA", American-English phonemes as in the existing entries). This only affects pronunciation; keep the correct spelling in the script.
- No bullet points, headings or markdown. Paragraphs separated by blank lines; a line containing only `[PAUSE]` between stories (it plays a soft chime, so use it only where one item ends and the next begins); a line containing only `[HU]` or `[EN]` switches language and voice.

Structure:
```
[HU]

Jó reggelt! Ez a Budapest Morning Brief, <év szóval> <hónap> <nap sorszáma>, <hét napja>. Magyarország, Európa és az európai magántőke-piac, nagyjából húsz percben.

[PAUSE]

Első rész: Magyarország.

… Hungarian stories, separated by [PAUSE] …

[PAUSE]

Végül egy kis könnyedség.   (80–130 words: today's name day(s), one line on the name's origin if sourced, then the "ezen a napon" fact or folk custom)

[PAUSE]

A folytatásban angolra váltunk.

[EN]

Part two. Europe.

… English stories, separated by [PAUSE] …

[PAUSE]

Part three. European private equity, with a focus on the lower and mid-market.

… stories …

[PAUSE]

One line on what to watch in the coming days, then exactly:
This briefing is researched and written by AI from published news reports, and read by synthetic voices. Please check the original sources before acting on anything you have heard.

Have a good day.
```

## 4. Render and publish
```
cd /home/claude/morning-brief
python3 tools/render.py scripts/DATE.txt episodes/morning-brief-DATE.mp3 /home/claude/models   # ~6 min; run with a 10-minute timeout or in the background
python3 tools/build_feed.py . DATE "<one-sentence English episode description, under 300 characters>"
python3 -c "import xml.dom.minidom as m; m.parse('feed.xml')"
git add -A && git -c user.name="Morning Brief Bot" -c user.email="tahybalazs@users.noreply.github.com" commit -m "Episode DATE"
git -c push.negotiate=true push origin HEAD:main
```
build_feed.py keeps the newest 14 episodes and deletes older MP3s.

## 5. Housekeeping
Check repo size with `gh api repos/TahyBalazs/morning-brief --jq .size` (KB). If above 600000, squash history: `git checkout --orphan fresh && git add -A && git commit -m "Squash history" && git push --force origin fresh:main`.

## 6. Failure handling
If any step fails, retry once. If the episode still cannot be published, send the user a short message saying what failed. Never publish a partial or unchecked script.
