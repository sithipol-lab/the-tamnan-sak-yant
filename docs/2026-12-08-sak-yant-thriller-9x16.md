# Sak Yant 5-Minute Thriller Video Prompt & Script Kit (9:16) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a standalone, dark-thriller HTML production workbook (`sak_yant_thriller_9x16_5min.html`) with 30 photorealistic 9:16 Veo/Flow video prompts, mysterious Thai narration with voice/pacing cues, SFX direction, and batch copy tools.

**Architecture:** Single self-contained HTML file using Tailwind CSS CDN and vanilla JavaScript, structured around a declarative `scenesData` array (30 scenes across 5 acts) rendered into interactive scene cards with 9:16/16:9 prompt formatting, act filtering, isolated `localStorage` progress tracking, and four clipboard export modes.

**Tech Stack:** HTML5, Tailwind CSS (CDN), Google Fonts (`Noto Sans Thai`, `Sarabun`, `JetBrains Mono`), Vanilla JavaScript, Node.js / PowerShell for automated verification.

**Spec:** `docs/superpowers/specs/2026-12-08-sak-yant-thriller-9x16-design.md`

## Global Constraints
- Must create `d:\Tattoo studio\sak_yant_thriller_9x16_5min.html` and MUST NOT modify `d:\Tattoo studio\sak_yant_video_prompts_5min.html`.
- Default aspect ratio must be `9:16` (`currentAspect = '9:16'`), with working toggle to `16:9`.
- Exactly 30 scenes (`id` 1..30) covering `0:00 – 5:00` in contiguous 10-second intervals across 5 Acts (1–4, 5–10, 11–18, 19–24, 25–30).
- Every scene must include `narration` (Thai thrilling/mysterious tone), `voiceCue` (Thai voice/pacing direction), `sfxCue` (ambient/SFX direction), and `promptBase` (English photorealistic 35mm dark-cinema Veo/Flow prompt).
- No fantasy/CGI glowing runes (`glowing`, `neon`, `magical aura`, `fantasy`) in any `promptBase`.
- Every formatted prompt must include framing for the active aspect ratio, dark mysterious Thai narrator voiceover direction, and `no on-screen text, no subtitles, no watermarks`.
- `localStorage` key must be `sak_yant_thriller_completed_scenes` (no scenes pre-checked by default).

## Review Focus
- Clipboard API fallback or error handling when opened via `file://` in browsers that restrict `navigator.clipboard` -> include a fallback using a temporary `<textarea>` + `document.execCommand('copy')` so copy buttons always work from local disk.
- Embedded JavaScript syntax errors (unescaped quotes or multiline template issues in Thai/English strings) -> parse and execute the extracted `<script>` data/functions in Node.js during verification.
- Missing or duplicated scene IDs / broken timestamp continuity across 30 scenes -> automated check asserts IDs `1..30` and contiguous `0:00` to `5:00`.
- Accidental glowing/fantasy keywords or missing anti-text/subtitle guardrails in formatted prompts -> automated regex check across all 30 scenes.
- `localStorage` collision with `sak_yant_video_prompts_5min.html` -> automated check verifies key `sak_yant_thriller_completed_scenes` and absence of `sak_yant_completed_scenes`.

---

### Task 1: Build HTML Shell, Dark Thriller UI & Interactive Controls

**Files:**
- Create: `d:\Tattoo studio\sak_yant_thriller_9x16_5min.html`

**Interfaces:**
- Produces:
  - DOM elements: `#btn-9-16`, `#btn-16-9`, `#scenes-container`, `#progress-text`, `#progress-bar`, `#toast`, `#toast-msg`, `#theme-icon`, `#theme-label`
  - JS functions: `getFormattedPrompt(scene)`, `renderScenes()`, `setAspectRatio(ratio)`, `filterAct(act)`, `toggleDone(id)`, `updateProgress()`, `copyText(text, successMsg)`, `copyPrompt(id)`, `copyFullScene(id)`, `copyAllNarration()`, `copyAllPrompts()`, `toggleTheme()`, `showToast(msg)`
  - Data hook: `const scenesData = [...]`

- [ ] **Step 1: Create `d:\Tattoo studio\sak_yant_thriller_9x16_5min.html` with layout, dark thriller styling, and all interactive JS logic**
  - Sticky header with crimson/amber dark-thriller aesthetic, title ("ชุดพร้อมต์วิดีโอ 5 นาที (9:16): ปริศนาความเป็นมาลายสักไทย — แนวสมจริง ระทึกขวัญ ลึกลับ"), `9:16` active by default, `16:9` toggle, and Light/Dark theme toggle.
  - Act filter bar (`ทั้งหมด (30 ฉาก)`, `องก์ 1 (1–4)`, `องก์ 2 (5–10)`, `องก์ 3 (11–18)`, `องก์ 4 (19–24)`, `องก์ 5 (25–30)`) + progress counter (`0 / 30 ฉาก`) backed by `localStorage` key `sak_yant_thriller_completed_scenes`.
  - Top banner with usage guide + two batch buttons: **คัดลอกบทพากย์ล้วน (5 นาที สำหรับ TTS)** (`copyAllNarration()`) and **คัดลอกทุกฉากทั้งหมด** (`copyAllPrompts()`).
  - Scene card template displaying: checkbox, scene badge, timestamp, act label, title, **Voice & Pacing cue** + **Thai Narration** block, **SFX / Ambient cue** block, **Video Prompt** box, and buttons for `copyPrompt(id)` and `copyFullScene(id)`.
  - `copyText(text, successMsg)` using `navigator.clipboard.writeText` with `<textarea>` fallback for `file://` compatibility.
  - `getFormattedPrompt(scene)` appending aspect-ratio framing (`Vertical 9:16 aspect ratio, tall vertical cinematic composition...` vs `Widescreen 16:9 cinematic composition...`), `photorealistic 35mm film grain, raw realism, Thai narrator deep mysterious thriller voiceover, video language Thai, no on-screen text, no subtitles, no watermarks`.

- [ ] **Step 2: Populate `scenesData` with all 30 scenes across 5 Acts**
  - **Act 1 (Scenes 1–4, 0:00–0:40):** เปิดปมในความมืด — needle tapping in candlelight, ancient Samut Khoi in shadows, brewing dark herbal ink in brass bowl, first puncture on sweating skin.
  - **Act 2 (Scenes 5–10, 0:40–1:40):** สมรภูมิเลือดและเกราะล่องหน — misty Sukhothai/Ayutthaya ruins at dusk, Siamese warriors preparing by firelight, tense blade/battlefield invulnerability lore, elderly monk chanting in dark wooden hall, wrist branding/tattooing (`สักเลขไพร่`), transition to Rattanakosin twilight river.
  - **Act 3 (Scenes 11–18, 1:40–3:00):** รหัสลับแห่งอักขระและสัตว์อาถรรพ์ — Kao Yord macro skin texture, Paed Tidt dark ink parchment, Hah Taew vertical shoulder script, Suea Phen realistic tiger in night mist & ink, Hanuman dark ritual art, Hong Khu / Salika gold-leaf shadows, `สักหมึก` vs invisible `สักน้ำมัน` glistening on skin, secret transmission of lineage (`ครอบครู`).
  - **Act 4 (Scenes 19–24, 3:00–4:00):** พิธีไหว้ครู อาการ "ของขึ้น" และข้อห้าม — dawn fog gathering at Wat Bang Phra style courtyard, rhythmic chanting & trembling devotees, realistic dramatic `ของขึ้น` trance movement in slow motion, master calming a devotee with sacred water, ominous depiction of the sacred taboos (`ข้อห้าม 5 ประการ / ศีล`), tense consequence lore ("เมื่อผิดคำสาบาน... อาคมไม่เพียงเสื่อม").
  - **Act 5 (Scenes 25–30, 4:00–5:00):** ตำนานที่ยังไม่ตาย — modern night-time tattoo studio contrast, foreigners/modern youth seeking ancient Thai ink, close-up of traditional Khem Sak still piercing skin today, juxtaposition of ancient temple shadow and city night lights, philosophical question about faith vs fear, haunting closing hook inviting viewers to follow the page & YouTube channel.

---

### Task 2: Automated Verification of HTML, JS Logic, and Prompt Quality

**Files:**
- Verify: `d:\Tattoo studio\sak_yant_thriller_9x16_5min.html`
- Verify untouched: `d:\Tattoo studio\sak_yant_video_prompts_5min.html`

- [ ] **Step 1: Run automated Node.js / PowerShell validation script against `sak_yant_thriller_9x16_5min.html`**
  - Verify `sak_yant_thriller_9x16_5min.html` exists and is valid UTF-8 HTML.
  - Extract `<script>` block and evaluate `scenesData` and `getFormattedPrompt` in a sandboxed JS check (or PowerShell/Node check):
    - Assert `scenesData.length === 30` and IDs are strictly `1..30`.
    - Assert Act distribution: Act 1 = 4, Act 2 = 6, Act 3 = 8, Act 4 = 6, Act 5 = 6.
    - Assert timestamps run continuously from `0:00 – 0:10` to `4:50 – 5:00`.
    - Assert every scene has non-empty `title`, `narration`, `voiceCue`, `sfxCue`, `promptBase`.
    - Assert `currentAspect` defaults to `'9:16'`.
    - Assert `localStorage` uses `sak_yant_thriller_completed_scenes` and NOT `sak_yant_completed_scenes`.
    - Assert zero matches for banned fantasy words (`glowing`, `neon`, `magical aura`, `fantasy`) in `promptBase`.
    - Assert `getFormattedPrompt` includes `9:16` by default and `no on-screen text, no subtitles, no watermarks`.
    - Assert `copyAllNarration`, `copyAllPrompts`, `copyPrompt`, `copyFullScene`, and `<textarea>` clipboard fallback exist.
  - Expected: All assertions PASS with 0 errors.
