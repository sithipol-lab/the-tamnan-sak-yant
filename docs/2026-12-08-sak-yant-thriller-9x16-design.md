# Sak Yant 5-Minute Thriller Video Prompt & Script Kit (9:16) — Design

**Date:** 2026-12-08  
**Status:** Approved

## Intent & Why
Create a realistic, suspenseful, mysterious 5-minute vertical (9:16) sample video production kit telling the history and lore of Thai tattoos (Sak Yant), serving as the flagship sample video for launching a tattoo-focused Facebook Page and YouTube channel.

## Goals, Non-Goals, Anti-Goals
- **Goals:**
  - Standalone browser-ready HTML workbook (`sak_yant_thriller_9x16_5min.html`) containing 30 scenes (~10s each, 5:00 total).
  - Photorealistic 35mm dark-cinema visual prompts (chiaroscuro candlelight, natural skin texture, volumetric incense smoke, moody dark color grading) ready for Google Flow / Veo.
  - Thrilling, mysterious Thai narration with voice/pacing cues and SFX/ambient design cues per scene.
  - Default 9:16 vertical aspect ratio (with 16:9 toggle retained for optional horizontal repurposing).
  - Dedicated one-click copy actions: Video Prompt only, Full Scene (narration + voice/SFX + prompt), All Narration Only (for batch TTS), and All Prompts.
- **Non-Goals:**
  - Automated video/audio generation or `.mp4` rendering via API in this phase.
  - Full Facebook Page / YouTube channel content calendar or brand strategy (deferred by user).
- **Anti-Goals:**
  - Overwriting or altering the existing documentary file `sak_yant_video_prompts_5min.html`.
  - Fantasy/CGI glowing runes or serene textbook documentary tone.
  - On-screen text/subtitles generated inside AI video clips.

## Approaches Considered
1. **Standalone HTML Script & Prompt Kit (Selected):** Fast, full manual control over Google Flow/Veo credits and per-scene retries, zero API setup friction.
2. **Automated API Video/Audio Generation & Assembly:** Produces `.mp4` directly, but high API cost/quota and slower iteration across 30 scenes.

## Narrative Structure (5 Acts, 30 Scenes)
- **Act 1 (0:00–0:40 | Scenes 1–4):** เปิดปมในความมืด — The sound of the needle in darkness and the forbidden question behind ancient ink.
- **Act 2 (0:40–1:40 | Scenes 5–10):** สมรภูมิเลือดและเกราะล่องหน — Battlefield invulnerability (`คงกระพันชาตรี`), warriors in firelight, and `สักเลขไพร่`.
- **Act 3 (1:40–3:00 | Scenes 11–18):** รหัสลับแห่งอักขระและสัตว์อาถรรพ์ — Kao Yord, Paed Tidt, Hah Taew, Suea Phen, Hanuman, Hong Khu/Salika, and invisible oil tattooing (`สักน้ำมัน`).
- **Act 4 (3:00–4:00 | Scenes 19–24):** พิธีไหว้ครู อาการ "ของขึ้น" และข้อห้าม — Climax: Wai Kru ceremony, trance state (`ของขึ้น`), and sacred taboos/precepts (`ข้อห้าม`) whose breach breaks or rebounds the spell.
- **Act 5 (4:00–5:00 | Scenes 25–30):** ตำนานที่ยังไม่ตาย — From ancient temples to modern skin worldwide, ending with a haunting hook to follow the page/channel.

## Technical Constraints & Builder Calls
- **Output file:** `d:\Tattoo studio\sak_yant_thriller_9x16_5min.html`
- **Tech stack:** Single-file HTML + Tailwind CSS CDN + vanilla JS (matching `sak_yant_video_prompts_5min.html` for zero-install opening).
- **Storage isolation:** `localStorage` key `sak_yant_thriller_completed_scenes` (separate from `sak_yant_completed_scenes`).
- **Prompt suffix rules:** Always append aspect ratio framing (`Vertical 9:16 framing, ...` or `Cinematic 16:9 widescreen, ...`), photorealism/dark-thriller audio cue, and `no on-screen text, no subtitles, no watermarks`.
