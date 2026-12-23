#!/usr/bin/env python3
"""
End-to-end resumable pipeline to generate Episode 2 (16:9 Widescreen Thriller):
"ยันต์สัตว์อาถรรพ์: เสือเผ่น หนุมาน พญานาค สิงห์"
from sak_yant_ep2_beasts_16x9_5min.html:
1. Extracts the 30 scenes from sak_yant_ep2_beasts_16x9_5min.html.
2. Generates consistent Thai thriller narration WAVs (Charon voice) via Gemini TTS.
3. Generates 16:9 720p photorealistic 10-15s clips via gemini-omni-1.2-flash.
4. Mixes narration + ambient video SFX at 1280x720 24fps with smooth fades and concatenates into final MP4.
"""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
import wave

from google import genai
from google.genai import types
import imageio_ffmpeg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

WORKSPACE = Path(r"d:\Tattoo studio")
HTML_PATH = WORKSPACE / "sak_yant_ep2_beasts_16x9_5min.html"
MEDIA_DIR = WORKSPACE / "media_ep2_beasts_16x9"
SCENES_DIR = MEDIA_DIR / "scenes"
AUDIO_DIR = MEDIA_DIR / "audio"
MUXED_DIR = MEDIA_DIR / "muxed"
FINAL_MP4 = WORKSPACE / "sak_yant_ep2_beasts_16x9.mp4"

API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
TTS_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


def extract_scenes(html_path: Path) -> list[dict]:
    """Extract scenesData array from HTML using Node."""
    node_code = (
        "const fs=require('fs'), vm=require('vm');"
        f"const html=fs.readFileSync({json.dumps(str(html_path))},'utf8');"
        "const m=[...html.matchAll(/<script>([\\s\\S]*?)<\\/script>/g)].pop()[1];"
        "const cut=m.slice(0, m.indexOf('let currentAspect'));"
        "const ctx=vm.createContext({});"
        "vm.runInContext(cut,ctx);"
        "const data=vm.runInContext('scenesData',ctx);"
        "console.log(JSON.stringify(data));"
    )
    res = subprocess.run(
        ["node", "-e", node_code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(res.stdout)


def parse_scene_range(spec: str, max_id: int) -> list[int]:
    ids = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            for i in range(int(a), int(b) + 1):
                if 1 <= i <= max_id:
                    ids.add(i)
        else:
            i = int(part)
            if 1 <= i <= max_id:
                ids.add(i)
    return sorted(ids)


def get_wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as w:
        frames = w.getnframes()
        rate = w.getframerate()
        return frames / float(rate) if rate else 0.0


def get_media_duration(ffmpeg_exe: str, path: Path) -> float:
    res = subprocess.run(
        [ffmpeg_exe, "-i", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 10.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def generate_tts_for_scene(scene: dict, voice: str = "Charon") -> Path:
    sid = scene["id"]
    out = AUDIO_DIR / f"scene_{sid:02d}.wav"
    if out.exists() and out.stat().st_size > 1000:
        print(f"[TTS] Scene {sid:02d}: cached ({get_wav_duration(out):.2f}s)")
        return out

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    voice_cue = scene["voiceCue"]
    style = (
        "Deep, low-pitched, suspenseful, eerie, mysterious Thai documentary thriller narrator. "
        f"Moderate-slow crisp pacing with subtle dramatic pauses. Specific direction: {voice_cue}"
    )

    # 1) Try Interactions TTS models first
    for model_name in ["gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts"]:
        body = json.dumps({
            "model": model_name,
            "input": [{
                "type": "user_input",
                "content": [{
                    "type": "text",
                    "text": scene["narration"],
                    "annotations": [{"type": "speech_metadata", "style": style}],
                }],
            }],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]},
        }).encode("utf-8")
        try:
            req = urllib.request.Request(
                TTS_INTERACTIONS_URL,
                data=body,
                headers={"x-goog-api-key": API_KEY, "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            audio_b64 = None
            for step in data.get("steps", []):
                if step.get("type") == "model_output":
                    for c in step.get("content", []):
                        if c.get("type") == "audio" and c.get("data"):
                            audio_b64 = c["data"]
            if not audio_b64:
                raise RuntimeError("No audio payload returned")
            out.write_bytes(base64.b64decode(audio_b64))
            print(f"[TTS] Scene {sid:02d} ({model_name}): generated ({get_wav_duration(out):.2f}s)")
            return out
        except Exception as e:
            print(f"[TTS] Scene {sid:02d} ({model_name}) failed: {e}")

    # 2) Fallback to generateContent TTS models with same voice
    for gc_model in ["gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts", "gemini-3.1-flash-tts-preview"]:
        gc_url = f"https://generativelanguage.googleapis.com/v1beta/models/{gc_model}:generateContent"
        gc_body = json.dumps({
            "contents": [{
                "parts": [{
                    "text": f"Speak in a deep, mysterious, suspenseful Thai thriller narrator tone ({voice_cue}): {scene['narration']}"
                }]
            }],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
            },
        }).encode("utf-8")
        try:
            req = urllib.request.Request(
                gc_url,
                data=gc_body,
                headers={"x-goog-api-key": API_KEY, "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
            raw = base64.b64decode(part["data"])
            if raw[:4] == b"RIFF":
                out.write_bytes(raw)
            else:
                with wave.open(str(out), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(raw)
            print(f"[TTS] Scene {sid:02d} ({gc_model}): generated ({get_wav_duration(out):.2f}s)")
            return out
        except Exception as e:
            print(f"[TTS] Scene {sid:02d} ({gc_model}) failed: {e}")
            time.sleep(3)

    raise RuntimeError(f"All TTS models failed for scene {sid}")


def build_video_prompt(scene: dict) -> str:
    """Build a photorealistic 16:9 widescreen thriller prompt with atmospheric SFX only (no spoken voice)."""
    return (
        f"{scene['promptBase']}. "
        f"Single continuous unbroken shot, photorealistic 35mm film grain, raw chiaroscuro realism, "
        f"dark suspenseful thriller atmosphere, cinematic 16:9 widescreen framing. "
        f"Sound design: {scene['sfxCue']}. "
        f"No dialogue, no narration, no spoken voice, no on-screen text, no subtitles, no watermarks."
    )


def generate_video_for_scene(scene: dict, resolution: str = "720p", retries: int = 3) -> Path:
    sid = scene["id"]
    out_mp4 = SCENES_DIR / f"scene_{sid:02d}.mp4"
    if out_mp4.exists() and out_mp4.stat().st_size > 10000:
        print(f"[VID] Scene {sid:02d}: cached ({out_mp4.name})")
        return out_mp4

    aud_path = AUDIO_DIR / f"scene_{sid:02d}.wav"
    tts_dur = get_wav_duration(aud_path) if aud_path.exists() else 10.0
    # Match video duration tightly to TTS so slow-mo stretch is minimal
    vid_dur = min(15, max(10, math.ceil(tts_dur + 0.5)))

    client = genai.Client(http_options=types.HttpOptions(api_version="v1beta", timeout=900 * 1000))
    prompt_text = build_video_prompt(scene)

    last_err = None
    for attempt in range(1, retries + 1):
        try:
            print(f"[VID] Scene {sid:02d}: generating {vid_dur}s {resolution} 16:9 (attempt {attempt})...")
            interaction = client.interactions.create(
                model="gemini-omni-1.2-flash",
                input=[{"type": "text", "text": prompt_text}],
                response_format={
                    "type": "video",
                    "delivery": "uri",
                    "aspect_ratio": "16:9",
                    "resolution": resolution,
                    "duration": f"{vid_dur}s",
                },
            )
            out_video = interaction.output_video
            if not out_video or not out_video.uri:
                raise RuntimeError("No output_video URI returned")

            file_match = re.search(r"files/[a-zA-Z0-9_-]+", out_video.uri)
            file_ref = file_match.group(0) if file_match else out_video.uri
            video_bytes = client.files.download(file=file_ref)
            out_mp4.parent.mkdir(parents=True, exist_ok=True)
            out_mp4.write_bytes(video_bytes)
            mb = out_mp4.stat().st_size / (1024 * 1024)
            print(f"[VID] Scene {sid:02d}: saved {out_mp4.name} ({mb:.2f} MB, {vid_dur}s)")
            return out_mp4
        except Exception as e:
            last_err = e
            print(f"[VID] Scene {sid:02d} attempt {attempt} failed: {e}")
            if attempt < retries:
                time.sleep(6 * attempt)
    raise RuntimeError(f"Video generation failed for scene {sid}: {last_err}")


def mux_cinematic_scene(ffmpeg_exe: str, sid: int, force: bool = False) -> tuple[Path, float]:
    vid = SCENES_DIR / f"scene_{sid:02d}.mp4"
    aud = AUDIO_DIR / f"scene_{sid:02d}.wav"
    out = MUXED_DIR / f"scene_{sid:02d}_final.mp4"
    MUXED_DIR.mkdir(parents=True, exist_ok=True)

    if out.exists() and out.stat().st_size > 10000 and not force:
        return out, get_media_duration(ffmpeg_exe, out)

    if not vid.exists():
        raise FileNotFoundError(f"Missing video clip: {vid}")
    if not aud.exists():
        raise FileNotFoundError(f"Missing TTS audio: {aud}")

    vid_dur = get_media_duration(ffmpeg_exe, vid)
    tts_raw_dur = get_wav_duration(aud)

    # Gently tighten overly slow TTS cadences while preserving deep Charon tone
    if tts_raw_dur > 13.5:
        atempo = min(1.30, tts_raw_dur / 11.2)
    elif tts_raw_dur > 10.5:
        atempo = min(1.16, tts_raw_dur / 10.0)
    else:
        atempo = 1.0

    tts_eff_dur = tts_raw_dur / atempo
    target_dur = max(vid_dur, tts_eff_dur + 0.75)

    # Smooth cinematic slow-motion stretch (zero frozen frames)
    pts_factor = target_dur / vid_dur
    fade_out_start = max(0.0, target_dur - 0.30)

    v_filter = (
        f"[0:v]setpts={pts_factor:.4f}*PTS,"
        f"scale=1280:720:force_original_aspect_ratio=decrease,"
        f"pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p,"
        f"fade=t=in:st=0:d=0.25,fade=t=out:st={fade_out_start:.2f}:d=0.25[vout]"
    )

    amb_tempo = max(0.55, vid_dur / target_dur)
    a_filter = (
        f"[0:a]aresample=48000,atempo={amb_tempo:.4f},volume=0.28,apad[amb];"
        f"[1:a]aresample=48000,atempo={atempo:.4f},adelay=250|250,volume=1.35,apad[vo];"
        f"[amb][vo]amix=inputs=2:duration=longest:dropout_transition=2,"
        f"atrim=0:{target_dur:.2f},afade=t=in:st=0:d=0.15,afade=t=out:st={fade_out_start:.2f}:d=0.25,"
        f"alimiter=limit=0.95[aout]"
    )

    cmd = [
        ffmpeg_exe, "-y",
        "-i", str(vid),
        "-i", str(aud),
        "-filter_complex", f"{v_filter};{a_filter}",
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", f"{target_dur:.2f}",
        "-movflags", "+faststart",
        str(out),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on scene {sid}: {res.stderr[-800:]}")
    print(f"[MUX] Scene {sid:02d}: {target_dur:.2f}s (vid={vid_dur:.1f}s slow={1/pts_factor:.2f}x, tts={tts_raw_dur:.1f}s -> {tts_eff_dur:.1f}s)")
    return out, target_dur


def concat_final(ffmpeg_exe: str, muxed_paths: list[Path], out_mp4: Path) -> Path:
    list_file = MEDIA_DIR / "concat_list.txt"
    lines = [
        f"file '{str(p.resolve()).replace(chr(39), chr(39)+chr(92)+chr(39)+chr(39))}'"
        for p in muxed_paths
    ]
    list_file.write_text("\n".join(lines), encoding="utf-8")

    cmd = [
        ffmpeg_exe, "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_file),
        "-c", "copy",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg concat failed: {res.stderr[-800:]}")
    actual_dur = get_media_duration(ffmpeg_exe, out_mp4)
    mins = int(actual_dur // 60)
    secs = actual_dur % 60
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[DONE] Final 16:9 Video: {out_mp4}")
    print(f"[SUMMARY] Duration: {mins}m {secs:05.2f}s ({actual_dur:.2f}s) | Size: {size_mb:.2f} MB")
    return out_mp4


def main():
    parser = argparse.ArgumentParser(description="Generate Episode 2 (16:9) Sak Yant Beasts Thriller Video")
    parser.add_argument("--scenes", default="1-30", help="Scene IDs or ranges, e.g. '1-30'")
    parser.add_argument("--concurrency", type=int, default=4, help="Parallel workers")
    parser.add_argument("--resolution", default="720p", choices=["360p", "720p", "1080p"])
    parser.add_argument("--voice", default="Charon", help="Gemini TTS voice (default: Charon)")
    parser.add_argument("--output", default=str(FINAL_MP4), help="Final output MP4 path")
    parser.add_argument("--tts-only", action="store_true")
    parser.add_argument("--video-only", action="store_true")
    parser.add_argument("--mux-only", action="store_true")
    parser.add_argument("--force-mux", action="store_true")
    args = parser.parse_args()

    all_scenes = extract_scenes(HTML_PATH)
    target_ids = parse_scene_range(args.scenes, len(all_scenes))
    selected = [s for s in all_scenes if s["id"] in target_ids]
    print(f"Loaded {len(all_scenes)} scenes. Selected {len(selected)} scene(s): {target_ids[0]}..{target_ids[-1]}")

    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    MUXED_DIR.mkdir(parents=True, exist_ok=True)

    run_tts = args.tts_only or (not args.video_only and not args.mux_only)
    run_vid = args.video_only or (not args.tts_only and not args.mux_only)
    run_mux = args.mux_only or (not args.tts_only and not args.video_only)

    if run_tts:
        print("=== STAGE 1: Generating Thai Thriller TTS (Charon) ===")
        with ThreadPoolExecutor(max_workers=min(args.concurrency, 3)) as ex:
            futs = {ex.submit(generate_tts_for_scene, s, args.voice): s["id"] for s in selected}
            for fut in as_completed(futs):
                fut.result()

    if run_vid:
        print("=== STAGE 2: Generating 16:9 720p Photorealistic Videos ===")
        with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            futs = {ex.submit(generate_video_for_scene, s, args.resolution): s["id"] for s in selected}
            for fut in as_completed(futs):
                fut.result()

    if run_mux:
        print("=== STAGE 3: Muxing & Assembling Final 16:9 MP4 ===")
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        muxed_paths = []
        for s in selected:
            p, _ = mux_cinematic_scene(ffmpeg_exe, s["id"], force=args.force_mux)
            muxed_paths.append(p)
        concat_final(ffmpeg_exe, muxed_paths, Path(args.output))


if __name__ == "__main__":
    main()
