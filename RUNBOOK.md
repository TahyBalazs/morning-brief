# The Morning Brief – daily runbook

Produced every day for Balázs Tahy (Budapest-based M&A / PE professional, partner at an exit-advisory firm). Audience: sophisticated investors, PE firms, senior executives.

## 1. Setup (fresh cloud session)
- Attach the repo with push access (add_repo TahyBalazs/morning-brief, access "push"), then clone it to /home/claude/morning-brief (git clone --depth 1).
- `pip install --break-system-packages -q kokoro-onnx soundfile onnxruntime`
- Download models into /home/claude/models from GitHub releases:
  - https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
  - https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
- ffmpeg is preinstalled.

## 2. Research (last ~24 hours; weekend editions cover since the previous episode)
Use WebSearch (standard first, extended if thin) and WebFetch on the actual articles. Aim for 8–15 searches.
1. **Hungary – politics and economy.** Government, parliament, Fidesz/Tisza, accountability cases, budget/EU deficit procedure, MNB, forint, inflation, GDP, energy, major corporate/investment news, regulation affecting business. **Exclude anything about Debrecen or other purely local/municipal news** (city transport, local events). Good sources: telex.hu/english, hungarytoday, dailynewshungary, bbj.hu, portfolio.hu/en, euobserver "Day N of the Tisza government", kiszamoloblog daily summary (Hungarian), hvg, index.
2. **Europe – politics and economy.** EU institutions, ECB, euro-area data, national politics in major EU states, CEE neighbours, trade, energy, Ukraine-related EU decisions. Sources: euronews bulletins, Reuters/AP via Yahoo, euobserver, politico.eu, fxstreet/ING Think for macro.
3. **Private equity – lower to mid-market focus.** Buyouts, minority/growth deals, add-ons, exits, fundraises with ticket sizes roughly below €500m; prioritise Europe and especially CEE/DACH, then notable US lower-mid-market items; plus market themes (financing conditions, continuation vehicles, succession deals). Sources: realdeals.eu.com (deals €200m or less), middlemarketgrowth.org PE Weekly, themiddlemarket.com, unquote, privateequitywire, cfnews (headlines), firm press releases, bbj.hu for CEE.
Check every figure, name and date against a fetched source. Never invent facts. If a section is quiet, say so briefly and keep it short.

## 3. Script (save as scripts/YYYY-MM-DD.txt)
- English, written for the ear, 1,800–2,100 words (≈13–15 min).
- Tone: a seasoned financial journalist – confident, precise, neutral; no opinion on parties or candidates. Short sentences. Give the "so what" for investors where genuinely useful.
- Wording entirely your own; no quotes longer than a few words; no copying article structure.
- TTS rules: write numbers as words ("five and a half per cent", "thirty-one billion forints", "twenty twenty-seven"); no symbols (%, €, HUF, &), no abbreviations that need expanding except well-known ones (ECB, EU, IPO, GDP); no bullet points, headings or markdown.
- Structure, paragraphs separated by blank lines, a line containing only `[PAUSE]` between stories:
  - Open: "Good morning. This is The Morning Brief for <Weekday>, the <ordinal> of <Month>, <year in words>. Hungary, Europe, and private equity, in about fifteen minutes."
  - "Part one. Hungary." … "Part two. Europe." … "Part three. Private equity, with a focus on the lower and mid-market."
  - "And finally, a lighter note." A segment of 80–130 words, always placed after private equity and before the close:
    - **Name day:** today's Hungarian name day(s) (névnap). Use the main name(s) from a fetched Hungarian calendar (search "névnap <month in Hungarian> <day>", e.g. calendar.center/hu, hungarianreference.com, naptar sites). After each name, add an English respelling so the voice can say it, e.g. "Szilárda, pronounced SEEL-ar-dah". One short line on the name's origin or meaning if a fetched source gives it.
    - **On this day:** one verified historical fact for today's date, preferring Hungarian, European, financial or business history (check against a fetched page, e.g. the Wikipedia page for the date). If the date also carries a Hungarian folk custom (e.g. Luca day on 13 December), mention it instead of or alongside the history fact.
    - Keep it warm and light, but factual. Never guess a name day or a date.
  - Close: one line on what to watch in the coming days, then exactly: "This briefing is researched and written by AI from published news reports, and read by a synthetic voice. Please check the original sources before acting on anything you have heard." then "Have a good day."

## 4. Render and publish
```
cd /home/claude/morning-brief
python3 tools/render.py scripts/DATE.txt episodes/morning-brief-DATE.mp3 /home/claude/models   # ~5–6 min
python3 tools/build_feed.py . DATE "<one-sentence episode description, under 300 characters>"
python3 -c "import xml.dom.minidom as m; m.parse('feed.xml')"
git add -A && git -c user.name="Morning Brief Bot" -c user.email="tahybalazs@users.noreply.github.com" commit -m "Episode DATE"
git -c push.negotiate=true push origin HEAD:main
```
build_feed.py keeps the newest 14 episodes and deletes older MP3s.

## 5. Housekeeping
Check repo size with `gh api repos/TahyBalazs/morning-brief --jq .size` (KB). If above 600000, squash history: `git checkout --orphan fresh && git add -A && git commit -m "Squash history" && git push --force origin fresh:main`.

## 6. Failure handling
If any step fails, retry once. If the episode still cannot be published, send the user a short message saying what failed. Never publish a partial or unchecked script.
