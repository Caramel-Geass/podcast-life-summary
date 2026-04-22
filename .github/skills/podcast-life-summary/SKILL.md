---
name: podcast-life-summary
description: >
  Check the latest episode of 肥话连篇, decide whether it is a 生活分享 episode,
  and if so organize shownotes into 好物推荐、美食分享、影音推荐、其他 with
  timestamps and images preserved.
argument-hint: >
  Use for 肥话连篇 latest episode checks, life-sharing 判断, and Markdown
  recommendation summaries.
metadata:
  requires:
    bins:
      - python3
      - node
    python_stdlib_only: true
  dependencies:
    - name: amap-lbs
      path: deps/amap-lbs
      setup: "cd deps/amap-lbs && npm install"
---

# 肥话连篇生活分享整理

Use this skill when the user wants to inspect an episode of **肥话连篇**, decide
whether it is a 生活分享 episode, and organize the shownotes into four categories
in Markdown.

> **Path convention**: In all commands below, `<SKILL_DIR>` refers to the
> directory containing this SKILL.md file. Resolve it to the actual absolute
> path before running any command.

---

## Prerequisites

| Dependency | Purpose | Setup |
|---|---|---|
| Python 3.10+ | RSS fetch, HTML parse | Pre-installed (stdlib only, no pip packages) |
| Node.js 18+ | AMap POI search for city resolution | `cd <SKILL_DIR>/deps/amap-lbs && npm install` |
| 高德 Web Service Key | POI lookup for restaurant city | User provides per-run; **never persist** |

Run the one-time setup before first use:

```bash
cd <SKILL_DIR>/deps/amap-lbs && npm install
```

---

## Directory Layout

```
<SKILL_DIR>/
├── SKILL.md
├── assets/
│   ├── category-rules.md
│   └── output-template.md
├── scripts/
│   └── fetch_latest.py
└── deps/
    └── amap-lbs/
        ├── package.json
        ├── index.js
        └── scripts/
            └── poi-search.js
```

---

## Step 0 — Determine target episode

- If the user specifies an episode number (e.g. "第 222 期", "VOL.222", "222"), pass `--episode {N}` to `fetch_latest.py`.
- If no episode is specified, omit `--episode`; the script defaults to the latest episode.

---

## Procedure

1. **First pass — metadata only** (no images downloaded):

   ```bash
   python3 <SKILL_DIR>/scripts/fetch_latest.py --skip-images
   python3 <SKILL_DIR>/scripts/fetch_latest.py --skip-images --episode {N}
   ```

   The script outputs JSON with these key fields:

   - `title`, `vol_number`, `clean_title`, `pub_date` — episode metadata
   - `paths` — pre-computed output paths:
     - `episode_dir`: `output/podcast-life-summary/VOL.{N} | {clean_title}`
     - `images_dir`: inside episode_dir, named `VOL.{N} | 图片`
     - `summary_path`: inside episode_dir, named `VOL.{N} | {clean_title}.md`
   - `content_items` — array of `{"text", "images"}` blocks (images NOT yet downloaded)
   - `shownotes_lines` — flat text lines for quick scanning

   Lines matching 本期BGM are automatically filtered out.

2. Decide whether the episode is a 生活分享 episode. Treat it as 生活分享 when
   the title or shownotes clearly focus on life updates, recommendations,
   consumption experiences, dining, entertainment, or similar personal sharing.

3. If the episode is **NOT** a 生活分享 episode, **stop immediately**. Do not
   create any files or directories. Return a single sentence:

   > 「{title}」不是生活分享期，跳过。

4. **Second pass — download images** (only reached for 生活分享):

   ```bash
   python3 <SKILL_DIR>/scripts/fetch_latest.py [--episode {N}]
   ```

   This creates the directory structure and downloads images into the images dir.

5. Classify each content item using [the category rules](./assets/category-rules.md).

   - Keep timestamps.
   - Put sponsor or ad-related content under 其他 and append（广告）.
   - For each item that has `images`, include the image as a Markdown image using
     a **relative path** from the summary .md to the images folder, e.g.
     `![](VOL.222 | 图片/img_0.jpg)`.

6. **美食分享 extra step — city resolution**:

   For every item classified as 美食分享, extract the **restaurant name** and
   **city** from the shownotes text.

   Resolution order:

   a. Look in the same line or adjacent lines of shownotes for city names.

   b. Check the episode title or opening description.

   c. If still unknown, use the **embedded AMap POI search**:

   ```bash
   node <SKILL_DIR>/deps/amap-lbs/scripts/poi-search.js --keywords="餐厅名" --key={TEMP_AMAP_KEY}
   ```

   Extract `cityname` from the first POI result.

   d. If the POI search also returns no result, mark the city as 未知.

   Ask the user for a **temporary 高德 Web Service Key** before the first POI
   call. Do not persist the key.

7. Write the final Markdown to the `summary_path` from the JSON output (i.e.
   `VOL.{N} | {clean_title}.md` inside the episode directory), following
   [the output template](./assets/output-template.md).
   Do not invent items not present in the shownotes.

---

## Output Structure

```
output/podcast-life-summary/
└── VOL.222 | 槽点满满的生活，竟然更值得一过/
    ├── VOL.222 | 槽点满满的生活，竟然更值得一过.md
    └── VOL.222 | 图片/
        ├── img_0.jpg
        ├── img_1.jpg
        └── ...
```

---

## Notes

- Prefer section-level grouping when the shownotes already contain section headers.
- If a single bullet matches multiple categories, use the priority defined in the rules.
- If the shownotes are sparse, use conservative classification and place uncertain items under 其他.
- `fetch_latest.py` uses **stdlib only** — no pip install required.
- The embedded `deps/amap-lbs/` is the sole external npm dependency; run `npm install` once after cloning.
