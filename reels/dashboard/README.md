# Content studio (dashboard)

Live page: https://claude.ai/artifact/XfBmjBj1LdP1TQJfAMn6vW (private to the owner)
Artifact slug: `f8470f9f-3a0f-436d-9386-9e77179419bb`. Source: `index.html` (republish with `publish_files`).

Capabilities: `db` (read: view, write: admin), `sample` (Claude drafts hooks, scripts, slides, captions), `ui`.

## Data the daily run reads and writes (artifact db)

| Path | Written by | Fields |
|------|-----------|--------|
| `brain/profile` | you (Brain tab) | name, handle, niche, viewer, keyword, offer, perDay, voice, stories, avoid |
| `styles/{id}` | you / Claude | name, format (`reel`/`carousel`), rules |
| `outliers/{reelId}` | Claude, 7:00 run | account, url, views, normal, multiple, firstLine, why, idea, day, status (`new`/`used`/`skipped`), post |
| `posts/{id}` | both | see below |

`posts/{id}`: title, format (`reel`/`carousel`), stage, ready, idea, source (`mine`/`outlier`), sourceUrl,
hooks[], hook (index), script, slides[{h,b}], caption, trials[{label, methods[]}], footage, editUrl,
date (YYYY-MM-DD), notes, approvedToPost, postedUrl, metrics{views,likes,comments,shares,saves,at}, created, updated.

Stages: reel `idea → script → film → edit → trials → post → posted`;
carousel `idea → slides → design → post → posted`.
The page's **Approve** moves a post one stage on. Claude sets `ready: true` when its own work for the
current stage (edit, trials, design) is done, which puts the post in "Needs your OK".
A post moved to `posted` with `approvedToPost` and no `postedUrl` is waiting for Claude to post it.
