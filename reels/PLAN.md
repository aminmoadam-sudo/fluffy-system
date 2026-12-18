# Daily Reels System: Plan

Goal: at least one finished reel, ready to post, **every day**. Claude does the work; you make two
calls a day: which ideas to make, and which videos go up.

Source: the free guide "How Claude runs my Instagram" (Omar, @omarontape), which reports 7.2M views and
31.7K follows in 28 days with this loop. Its paid kit (Reel Machine, $97) is the same loop already packaged.
This plan builds our own version from the free guide. It doesn't copy the kit.

---

## 1. The daily loop

| # | Step | Who | When | Output |
|---|------|-----|------|--------|
| 1 | **Find outliers**: videos in your niche that did ≥3× their account's median, ≥2,500 views, posted in the last 3 months (90 days) | Claude (scheduled) | 7:00 | `daily/YYYY-MM-DD/outliers.md`: new outliers first, earlier ones re-scored |
| 2 | **Pick**: you choose 1–3 ideas | **You** ✋ | morning | ticked list |
| 3 | **Break down + script**: why it worked (hook, beats, pace, captions), then your version of the idea in your voice | Claude | after pick | `breakdown.md`, `script.md` (3 hook options) |
| 4 | **Produce**: voiceover or your take, edit, captions, hook text, cover, caption with comment keyword | Claude (+ you film if talking-head) | midday | `final.mp4`, `cover.jpg`, `caption.txt` |
| 5 | **Approve + post** as a trial reel | **You** ✋ then Claude/you | afternoon | post log |
| 6 | **72-hour review**: read the numbers, make more of what won, re-hook what lost | Claude (scheduled) | daily | `reviews/…md` → feeds tomorrow's step 1 |

Nothing is posted without your OK.

---

## 2. Components to build

### A0. Sandcastles (main outlier source, added Dec 18, 2026)
Sandcastles is connected to Claude as a connector (Starter plan, workspace "My Workspace").
- Each 7:00 run calls `search_my_videos` (free) on the Sandcastles watchlist (45 accounts from adjacent niches, no direct competitors, listed in `brand/watchlist.txt`) and never `analyze_video`; spending is your choice on the dashboard (see A1). Filter: last 90 days, sorted by outlier score, kept if outlier ≥ 3 and views ≥ 2,500, and every one whose idea would transfer to coaches goes on the Ideas page (no daily cap). Ideas are borrowed from adjacent niches (agency, ecommerce, sales, productivity, SaaS, money, real estate, leadership, personal brand, AI) and retold for coaches, per the Packaging SOP: copying a direct competitor's idea reads as a copy to the same audience. The outlier score already compares each reel to its own creator's normal, so big and small accounts are judged fairly.
- Sandcastles returns hook type, format, topic and summary for free, so Claude writes the "why it worked" and "your version" without spending credits.
- Analysis credits (10 a month on Starter) are only spent on the one video that becomes the day's post, when its full transcript and structure are needed.
- Each pick is written to the dashboard as `outliers/{sandcastles video uuid}` with `source: "sandcastles"`.
- `search_all_videos` (search beyond the watchlist) needs a plan above Starter.
- The Graph API finder below stays as a backup and for your own reel stats.

### A1. Remake: keep the structure, tell your story (added Dec 18, 2026)
The point of an outlier is its shape, not its words.
1. **You choose, then a credit is spent.** The 7:00 run never spends credits. It lists 3 to 5 options on the Ideas page using Sandcastles' free fields (views, outlier ×, hook type, summary). You tap **Pick this · 1 credit** (twice, to confirm) and the dashboard itself calls Sandcastles through your connector: `analyze_video` (1 credit), then `get_video_details` every 20 seconds until the beat map is ready (about a minute). Credits left this month show on the Ideas page. A pick whose map is still running shows **Check again**.
   On the Ideas page each option shows its reel's cover (from Sandcastles, saved only in the private dashboard, never in this repo). Tapping it opens a viewer with the stats, why it worked, your version, the beats once mapped, and **Watch on Instagram** / **Open in Sandcastles**. The dashboard can't play the video inside itself: it runs in a locked frame that blocks other sites' players and outside video files, so the video opens in Instagram.
2. **Store only the shape.** The outlier doc gets `structure: [{name, job, from, to}]` and `hookMadlib`. Jobs are written in Claude's own words; the original transcript is never stored.
3. **Rewrite as yours.** "Make this" on the Ideas page asks Claude for the same beats in the same order and pace, filled only with your true stories, numbers and voice from Brain. Where Brain has nothing true for a beat, Claude writes a `[[question]]` for you to answer instead of inventing. The post lands in Script with 3 hooks, the script, the caption and the beat map in Notes.
4. **Never copy.** No sentences, facts, numbers, footage or audio from the original.

### A. Outlier finder (`reels/tools/outliers/`)
- `watchlist.txt`: 10–30 accounts your size or a little ahead (not giants), posting weekly, same viewer as you.
- **Source 1, YouTube Shorts (free, no setup):** `yt-dlp --flat-playlist` lists each channel's last 30 Shorts
  with views and dates, without downloading.
- **Source 2, Instagram (free, official):** the Graph API **Business Discovery** lookup with your own
  professional account's token. It reads public reels of the accounts you name. No logged-in browsing or scraping,
  which can get your account restricted.
- Optional paid: Sandcastles connector (finds creators you don't know yet, covers all three platforms).
- Logic: median views per account → multiple = views ÷ median → filter (≥3×, ≥2,500, ≤90 d) → rank →
  mark *new* vs *seen before* → re-score earlier finds ("still climbing?"). State in `outliers/seen.json`.

### B. Breakdown tool (`reels/tools/breakdown/`)
- Download once (no login, no cookies) → `ffmpeg` stills (every 0.5 s for the first 3 s, every cut, 2/s overall)
  → `faster-whisper` transcript with word timings → measured cuts per 10 s and words per minute.
- Writes `breakdown.md`: format, hook (spoken line, on-screen text, hook type), beats with timestamps,
  edit style, 2–3 reasons it worked, CTA. Measured facts are kept separate from judgment calls.

### C. Script writer (Claude skill + `reels/brand/`)
- `brand/voice.md`: 3–5 of your own scripts or captions so Claude writes in your words.
- `brand/niche.md`: niche, viewer, offers, comment keyword(s), and claims that are true for you.
- Output: same idea and same beats, in your words. `{{number}}` placeholders wherever a fact is needed from you.
  One sentence per line, 3 hook options, plus a "stranger test" on each hook (would a stranger stop scrolling?).
- Rule: **copy the idea and the structure, never the footage, audio, logo or exact wording.**

### D. Production: one pipeline, two formats
Shared: `brand/STYLE.md`, the house style as numeric rules: caption words, case, font, size, colour, outline,
position; hook text; cuts per 10 s; longest pause; zooms; music level. Every correction you give is written back
into it ("captions too low" → new rule).
**Day-one safe-zone rule:** on 1080×1920, keep text out of the top 13%, out of the bottom 25%, and away from
the right-edge buttons. Never cover eyes or mouth.

- **Faceless (no camera):** script → voiceover (ElevenLabs if you want your cloned voice, otherwise a free local
  TTS) → word timings → scene graphics per line (HTML/CSS frames rendered to video, or ffmpeg drawtext/overlay)
  → captions → music bed → master to −14 LUFS → 1080×1920 MP4.
- **Talking head (you film one vertical take):** cut silences, fillers and retakes without clipping words →
  re-transcribe and confirm every scripted word survived → word-timed captions, hook text, punch-in zooms →
  loudness master.
- Always: render **6 stills first**, check faces and safe zones, show them before the full export.
- Cover: frame + short title. Caption: opens with the comment keyword (for ManyChat-style DM automation).

### E. Posting + analytics (`reels/tools/publish/`)
- Recommended: **Instagram Graph API content publishing** (official) for Reels, after you approve each video by
  number ("post 1 and 3"). It needs a Business/Creator account linked to a Facebook Page and a public URL for the
  video file. *To verify during build: whether the API exposes the "trial reel" option for your account.
  If it doesn't, Claude prepares everything and you tap Post with Trial on.*
- Instagram caps trial reels at 240 per 30 days (about 8/day).
- 72 h after each post, the Insights API pulls views, likes, comments, shares and saves into `reviews/`. Winners
  get 3 new idea variants, losers get 3 new hooks to retest the same clip.

### F. The daily run (orchestration)
- A `/run-my-day` skill chains A → (✋ pick) → B → C → D → (✋ approve) → E.
- A **scheduled task** fires every morning: it runs the outlier report and the 72 h review, then messages you the
  pick list. After you reply with picks, the rest runs.
- Content tracker: a Notion database (connected) with one row per reel. Status goes
  Idea → Picked → Scripted → Rendered → Approved → Posted → Reviewed. Video files go in Google Drive
  (connected), not git.

---

## 3. Repo layout

```
reels/
  PLAN.md
  brand/        niche.md  voice.md  STYLE.md  watchlist.txt
  tools/        outliers/  breakdown/  produce/  publish/  (Python + ffmpeg, with tests)
  skills/       run-my-day, breakdown, script, edit, review  (Claude Code skills)
  daily/        YYYY-MM-DD/ outliers.md, picks, scripts, renders manifest
  reviews/
  .env.example  IG_TOKEN, IG_USER_ID, ELEVENLABS_API_KEY (keys never committed or pasted in chat)
```

---

## 4. Build phases

| Phase | Delivers | You can do after it |
|-------|----------|---------------------|
| **0. Setup** (day 1) | niche/voice/watchlist files, starter STYLE.md, tool install, keys via secure form | — |
| **1. Ideas engine** | outlier report (Shorts + IG), breakdown tool, script writer | get 1–3 scripted ideas every morning |
| **2. Faceless production** | TTS + graphics + captions + cover + caption | post daily with no filming |
| **3. Talking-head editor** | cut + captions + zooms + hook from your take | post your own face videos |
| **4. Post + review** | API posting after approval, 72 h insights loop | closed loop: results drive tomorrow |
| **5. Autopilot** | scheduled morning run, Notion tracker, Drive in/out folders | the system runs itself; you approve twice a day |

Start with phase 1 + 2. That's the shortest path to "a reel every day".

---

## 5. Decisions

**Locked (Dec 8, 2026):**
- **Format: talking head.** You film one vertical take a day on your phone; Claude does everything else.
  The faceless track (D, faceless) is dropped for now, and so is TTS: the voice is your own recording.
- **Runs in the cloud, on a schedule.** No computer needs to be on. You work from the Claude app on your phone.
- **Posting: auto-post through the official Instagram API**, only the videos you approve by number
  ("post 1"). Briefly switched to manual on Dec 8, 2026, then back: the same token also powers the outlier report
  and the 72 h review.

**How footage gets to the cloud:** a Google Drive folder `Reels/Inbox` (connected). You film, then upload from
your phone. The daily run picks up new takes, edits them, and puts `final.mp4` + cover + caption into
`Reels/Ready`. After you approve, it posts through the Graph API. Reels support direct resumable upload, so no
public video URL is needed (to confirm in phase 4).

**Revised daily flow:**
1. 7:00: outlier report + 72 h review → pick list sent to you.
2. You pick 1–3 → Claude sends breakdowns + scripts (3 hooks each), formatted to read off your phone.
3. You film and drop the takes into `Reels/Inbox`.
4. Claude edits (cuts, captions, hook text, zooms, loudness) → 6 stills for a quick check → final render → `Reels/Ready`.
5. You reply "post 1" → Claude posts it through the API. 72 h later Claude reads its numbers itself, and they feed tomorrow's picks.

**Revised phases:** 0 Setup → 1 Ideas engine → 2 **Talking-head editor** → 3 Drive inbox/outbox →
4 API posting + 72 h review → 5 Morning schedule + Notion tracker.

- **Repo:** lives in `fluffy-system/reels/`, next to the sales app.
- **Brand:** Growth Ops for coaches, @aminctp, 1 reel/day, 7:00 Eastern, keyword `$100k` (see `brand/niche.md`).

**Still needed from you:**
1. **Watchlist:** 10–30 Instagram/YouTube accounts your size or a little ahead.
2. **Instagram API token**, entered through the secure form.
3. **3–5 of your own scripts or captions** (for `voice.md`) and, if you have them, your **5 best + 2 flopped reels**
   (to build STYLE.md from your own winners).
4. Your training material on finding outliers.

## 6. Accounts and keys
- Instagram professional account (Creator/Business) linked to a Facebook Page, plus a Meta app for the Graph API
  token (renews about every 60 days). This drives both outliers and posting.
- Optional: ManyChat Pro (comment-keyword DMs), Sandcastles.
- Network: the cloud environment needs `graph.facebook.com`, YouTube and video CDN hosts
  allowed. Some CDNs need wildcard hosts, which you set in environment settings.

## 7. Risks and rules
- Claude can't watch or listen. Its checks are transcripts, measurements and stills, so your eyes are the final review.
- No automated logged-in browsing of Instagram. Official API only.
- Use music only if you have the rights to it. Never reuse another creator's footage, voice or exact words.
- Plan usage: a full video can use a good part of a day's Pro allowance. Max gives more room for several reels a day.

## 8. Dashboard: Content studio (built Dec 18, 2026)

One page for the whole loop: **Today** (idea box → Claude drafts hooks, script or slides, caption),
**Pipeline** (reels: Idea → Script → Film → Edit → Trial reels → Post; carousels: Idea → Slides → Design → Post,
with an Approve button at each step), **Calendar** (next 14 days, open slots), **Ideas** (outlier inbox),
**Brain** (profile, voice, stories, styles) and **Review** (results 72 h after posting).
Carousels are in scope. Details and the data layout: `dashboard/README.md`.
