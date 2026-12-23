---
name: the-tamnan-video-producer
description: End-to-end 16:9 dark-cinema Thai documentary thriller video production workflow for "เดอะ ตำนาน - The Tamnan" (Sak Yant & Thai folklore series). Covers 30-scene 5-act HTML Script & Prompt Kit creation, consistent Thai Charon TTS narration generation, 16:9 Veo 3.1 Lite video generation via Google Flow, smooth cinematic ffmpeg audio/video muxing (full-quality YouTube MP4 + <50 MiB Facebook upload MP4), 16:9 thumbnail production, and YouTube + Facebook Page publishing.
---

# The Tamnan — 16:9 Dark-Cinema Thriller Video Producer Skill

Use this skill whenever producing a new episode for the **เดอะ ตำนาน - The Tamnan** YouTube channel (`https://www.youtube.com/channel/UC9Ps3Sk8avP7rPOL5-P_Bug`) and Facebook Page (`https://www.facebook.com/profile.php?id=61597133887908`).

## Episode Standard & Visual Identity
- **Format:** 16:9 Widescreen (`1280x720`, 24fps, H.264 `yuv420p`, AAC 48kHz stereo)
- **Structure:** 5 Acts, 30 Scenes (~6:25–6:50 total runtime)
- **Visual Style:** Photorealistic 35mm film grain, raw chiaroscuro candlelight/torchlight, natural skin texture, volumetric incense smoke, moody dark-cinema grading. **NO glowing CGI runes, NO on-screen text, NO subtitles, NO watermarks inside generated video clips.**
- **Narration Voice:** Gemini TTS **`Charon`** voice (deep, low-pitched, suspenseful, eerie Thai documentary thriller narrator) with automatic fallback chain:
  1. `gemini-3.8-flash-lite-tts` (Interactions REST)
  2. `gemini-3.8-flash-tts` (Interactions REST)
  3. `gemini-2.5-flash-preview-tts` / `gemini-2.5-pro-preview-tts` / `gemini-3.1-flash-tts-preview` (`generateContent` REST)

## Step-by-Step Production Pipeline

1. **Script & Prompt Kit (HTML)**
   - Create `sak_yant_ep<N>_<slug>_16x9_5min.html` with 30 scenes across 5 acts (`id`, `act`, `actName`, `time`, `title`, `voiceCue`, `narration`, `sfxCue`, `promptBase`).
   - Include interactive Act filters, 16:9 / 9:16 toggle (default 16:9), progress tracker (`localStorage`), and one-click Copy Prompt / Copy Narration buttons.
   - End Scene 30 with a comment-driving question and a cliffhanger tease for `EP.<N+1>`.

2. **TTS Narration Generation (30 WAVs)**
   - Run `python build_ep<N>_<slug>_16x9.py --tts-only --concurrency 3`.
   - Outputs `media_ep<N>_<slug>_16x9/audio/scene_01.wav` .. `scene_30.wav`.

3. **16:9 Video Generation (30 Clips via Google Flow)**
   - Stage all 30 prompts to `browser_sandbox/references/ep<N>_prompts.json`.
   - In Google Flow (`https://flow.google.com/`), create a new project with:
     - Mode: **Video (`วิดีโอ`)**
     - Aspect Ratio: **16:9 Landscape (`แนวนอน`)**
     - Outputs per prompt: **1 (`x1`)**
     - Model: **Veo 3.1 - Lite** (10 credits/clip = 300 credits per 30-scene episode)
   - Download all 30 720p MP4 clips and copy to `media_ep<N>_<slug>_16x9/scenes/scene_01.mp4` .. `scene_30.mp4`.

4. **Cinematic Muxing & Dual-Export**
   - Run `python build_ep<N>_<slug>_16x9.py --mux-only --force-mux --compress-upload`.
   - Smoothly stretches each 8s video clip via `setpts` (no frozen frames!) to match TTS duration + 0.75s breathing room, with 0.25s fade-in/out, ambient video audio at 28%, and Thai `Charon` narration at 135% + limiter.
   - Produces:
     - Full-quality YouTube MP4 (`~125–155 MB`, CRF 19)
     - Browser/Facebook upload MP4 (`< 45 MiB`, 800k video + 128k audio)

5. **16:9 Thumbnails (2 Variants)**
   - Produce both `ep<N>_thumbnail_16x9_with_text.jpg` (red `EP.<N>` badge + bold gold/white Thai title + crimson subtitle on dark left vignette) and `ep<N>_thumbnail_16x9_clean.jpg` (text-free key art).
   - Keep file size under 2 MB (YouTube thumbnail limit) and visually inspect Thai vowel/tone-mark shaping before publishing.

6. **Publishing (Facebook Page + YouTube Studio)**
   - Compute exact chapter timestamps from `media_ep<N>_<slug>_16x9/muxed/scene_*.mp4`.
   - Always include BOTH cross-channel links in every post/description:
     - YouTube: `https://www.youtube.com/channel/UC9Ps3Sk8avP7rPOL5-P_Bug`
     - Facebook Page: `https://www.facebook.com/profile.php?id=61597133887908`
   - Publish to Facebook Page first (automated upload of `_upload.mp4` + custom thumbnail), then open YouTube Studio Upload dialog for the user to select the full-quality MP4 and auto-fill metadata + Publish.
