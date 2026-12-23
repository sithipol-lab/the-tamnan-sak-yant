#!/usr/bin/env python3
"""
End-to-end resumable pipeline to generate the 5-minute 9:16 realistic thriller
Sak Yant video from sak_yant_thriller_9x16_5min.html:
1. Extracts the 30 scenes from sak_yant_thriller_9x16_5min.html.
2. Generates consistent Thai thriller narration WAVs via gemini-3.8-flash-tts.
3. Generates 9:16 720p photorealistic 10s clips via gemini-omni-1.2-flash
   (using the official generate_video.py batch script).
4. Mixes narration + ambient video SFX and concatenates into the final MP4 via ffmpeg.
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
import wave

from google import genai
from google.genai import types
import imageio_ffmpeg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

WORKSPACE = Path(r"d:\Tattoo studio")
HTML_PATH = WORKSPACE / "sak_yant_thriller_9x16_5min.html"
MEDIA_DIR = WORKSPACE / "media_thriller_9x16"
SCENES_DIR = MEDIA_DIR / "scenes"
AUDIO_DIR = MEDIA_DIR / "audio"
MUXED_DIR = MEDIA_DIR / "muxed"
FINAL_MP4 = WORKSPACE / "sak_yant_thriller_9x16_5min.mp4"

GEN_VIDEO_SCRIPT = Path(
    r"C:\Users\sithipol.s\.gemini\config\plugins\gemini-api\skills\gemini-omni-flash-api\scripts\video\generate_video.py"
)


def extract_scenes(html_path: Path) -> list[dict]:
    """Extract scenesData array from sak_yant_thriller_9x16_5min.html using Node."""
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


def generate_tts_for_scene(scene: dict, voice: str, out_path: Path, retries: int = 3) -> Path:
    if out_path.exists() and out_path.stat().st_size > 1000:
        print(f"[TTS] Scene {scene['id']:02d}: cached ({out_path.name})")
        return out_path

    client = genai.Client(http_options=types.HttpOptions(api_version="v1beta", timeout=60 * 1000))
    style = (
        "Deep, low-pitched, suspenseful, eerie, mysterious Thai documentary thriller narrator. "
        f"Slow deliberate pacing with dramatic pauses. Specific direction: {scene['voiceCue']}"
    )

    last_err = None
    for attempt in range(1, retries + 1):
        try:
            interaction = client.interactions.create(
                model="gemini-3.8-flash-tts",
                input=[{
                    "type": "user_input",
                    "content": [{
                        "type": "text",
                        "text": scene["narration"],
                        "annotations": [{
                            "type": "speech_metadata",
                            "style": style,
                        }],
                    }],
                }],
                response_format={"type": "audio"},
                generation_config={
                    "speech_config": [
                        {"voice": voice},
                    ]
                },
            )
            audio_b64 = interaction.output_audio.data
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(base64.b64decode(audio_b64))
            dur = get_wav_duration(out_path)
            print(f"[TTS] Scene {scene['id']:02d}: generated ({dur:.2f}s) -> {out_path.name}")
            return out_path
        except Exception as e:
            last_err = e
            print(f"[TTS] Scene {scene['id']:02d} attempt {attempt} failed: {e}")
            if attempt < retries:
                time.sleep(3 * attempt)
    raise RuntimeError(f"TTS failed for scene {scene['id']}: {last_err}")


def build_video_prompt(scene: dict) -> str:
    """Build a photorealistic 9:16 thriller prompt with atmospheric SFX only (no spoken voice)."""
    return (
        f"{scene['promptBase']}. "
        f"Single continuous unbroken shot, photorealistic 35mm film grain, raw chiaroscuro realism, "
        f"dark suspenseful thriller atmosphere, vertical 9:16 framing. "
        f"Sound design: {scene['sfxCue']}. "
        f"No dialogue, no narration, no spoken voice, no on-screen text, no subtitles, no watermarks."
    )


def generate_video_for_scene(scene: dict, resolution: str, retries: int = 3) -> Path:
    out_mp4 = SCENES_DIR / f"scene_{scene['id']:02d}.mp4"
    if out_mp4.exists() and out_mp4.stat().st_size > 10000:
        print(f"[VID] Scene {scene['id']:02d}: cached ({out_mp4.name})")
        return out_mp4

    aud_path = AUDIO_DIR / f"scene_{scene['id']:02d}.wav"
    tts_dur = get_wav_duration(aud_path) if aud_path.exists() else 10.0
    vid_dur = min(15, max(10, math.ceil(tts_dur + 0.5)))

    client = genai.Client(http_options=types.HttpOptions(api_version="v1beta", timeout=900 * 1000))
    prompt_text = build_video_prompt(scene)

    last_err = None
    for attempt in range(1, retries + 1):
        try:
            print(f"[VID] Scene {scene['id']:02d}: generating {vid_dur}s {resolution} 9:16 (attempt {attempt})...")
            interaction = client.interactions.create(
                model="gemini-omni-1.2-flash",
                input=[{"type": "text", "text": prompt_text}],
                response_format={
                    "type": "video",
                    "delivery": "uri",
                    "aspect_ratio": "9:16",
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
            print(f"[VID] Scene {scene['id']:02d}: saved {out_mp4.name} ({mb:.2f} MB, {vid_dur}s)")
            return out_mp4
        except Exception as e:
            last_err = e
            print(f"[VID] Scene {scene['id']:02d} attempt {attempt} failed: {e}")
            if attempt < retries:
                time.sleep(5 * attempt)
    raise RuntimeError(f"Video generation failed for scene {scene['id']}: {last_err}")


def generate_videos_batch(scenes: list[dict], resolution: str, concurrency: int) -> None:
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=concurrency) as ex:
        futs = {
            ex.submit(generate_video_for_scene, s, resolution): s["id"]
            for s in scenes
        }
        for fut in as_completed(futs):
            fut.result()


def get_media_duration(ffmpeg_exe: str, path: Path) -> float:
    res = subprocess.run([ffmpeg_exe, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 10.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def mux_scene(ffmpeg_exe: str, scene_id: int, force: bool = False) -> Path:
    vid_path = SCENES_DIR / f"scene_{scene_id:02d}.mp4"
    aud_path = AUDIO_DIR / f"scene_{scene_id:02d}.wav"
    out_path = MUXED_DIR / f"scene_{scene_id:02d}_muxed.mp4"
    MUXED_DIR.mkdir(parents=True, exist_ok=True)

    if out_path.exists() and out_path.stat().st_size > 10000 and not force:
        return out_path

    if not vid_path.exists():
        raise FileNotFoundError(f"Missing video clip: {vid_path}")
    if not aud_path.exists():
        raise FileNotFoundError(f"Missing TTS audio: {aud_path}")

    tts_dur = get_wav_duration(aud_path)
    vid_dur = get_media_duration(ffmpeg_exe, vid_path)
    target_dur = max(vid_dur, tts_dur + 0.5)
    pad_sec = max(0.0, target_dur - vid_dur)

    v_filter = (
        f"[0:v]scale=720:1280:force_original_aspect_ratio=decrease,"
        f"pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p"
    )
    if pad_sec > 0.05:
        v_filter += f",tpad=stop_mode=clone:stop_duration={pad_sec:.2f}"
    v_filter += "[vout]"

    # Mix original ambient video audio (low volume 0.30) + Thai TTS narration (delayed 0.25s, volume 1.35)
    a_filter = (
        "[0:a]aresample=48000,volume=0.30,apad[amb];"
        "[1:a]aresample=48000,adelay=250|250,volume=1.35,apad[vo];"
        f"[amb][vo]amix=inputs=2:duration=longest:dropout_transition=2,atrim=0:{target_dur:.2f},alimiter=limit=0.95[aout]"
    )

    cmd = [
        ffmpeg_exe,
        "-y",
        "-i", str(vid_path),
        "-i", str(aud_path),
        "-filter_complex", f"{v_filter};{a_filter}",
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-ac", "2",
        "-t", f"{target_dur:.2f}",
        "-movflags", "+faststart",
        str(out_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg mux failed for scene {scene_id}: {res.stderr[-800:]}")
    print(f"[MUX] Scene {scene_id:02d}: muxed ({target_dur:.2f}s, TTS={tts_dur:.2f}s) -> {out_path.name}")
    return out_path


def concat_final(ffmpeg_exe: str, muxed_paths: list[Path], out_mp4: Path) -> Path:
    list_file = MEDIA_DIR / "concat_list.txt"
    lines = [f"file '{str(p.resolve()).replace(chr(39), chr(39)+chr(92)+chr(39)+chr(39))}'" for p in muxed_paths]
    list_file.write_text("\n".join(lines), encoding="utf-8")

    cmd = [
        ffmpeg_exe,
        "-y",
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
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[DONE] Final video saved: {out_mp4} ({size_mb:.2f} MB)")
    return out_mp4


def main():
    parser = argparse.ArgumentParser(description="Generate 9:16 Sak Yant Thriller Video")
    parser.add_argument("--scenes", default="1-30", help="Scene IDs or ranges, e.g. '1' or '1-4' or '1-30'")
    parser.add_argument("--concurrency", type=int, default=4, help="Parallel workers for video & TTS")
    parser.add_argument("--resolution", default="720p", choices=["360p", "720p", "1080p"])
    parser.add_argument("--voice", default="Charon", help="Gemini TTS voice name (default: Charon)")
    parser.add_argument("--output", default=str(FINAL_MP4), help="Final output MP4 path")
    parser.add_argument("--force-mux", action="store_true", help="Re-mux even if muxed files exist")
    args = parser.parse_args()

    all_scenes = extract_scenes(HTML_PATH)
    target_ids = parse_scene_range(args.scenes, len(all_scenes))
    selected = [s for s in all_scenes if s["id"] in target_ids]
    print(f"Loaded {len(all_scenes)} scenes. Selected {len(selected)} scene(s): {target_ids[0]}..{target_ids[-1]}")

    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    MUXED_DIR.mkdir(parents=True, exist_ok=True)

    # Step 1: Generate TTS in parallel
    with ThreadPoolExecutor(max_workers=min(args.concurrency, 5)) as ex:
        futs = {
            ex.submit(generate_tts_for_scene, s, args.voice, AUDIO_DIR / f"scene_{s['id']:02d}.wav"): s["id"]
            for s in selected
        }
        for fut in as_completed(futs):
            fut.result()

    # Step 2: Generate Videos via official generate_video.py batch
    generate_videos_batch(selected, args.resolution, args.concurrency)

    # Step 3: Mux each scene
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    muxed_paths = []
    for s in selected:
        muxed_paths.append(mux_scene(ffmpeg_exe, s["id"], force=args.force_mux))

    # Step 4: Concatenate into final MP4
    out_mp4 = Path(args.output)
    concat_final(ffmpeg_exe, muxed_paths, out_mp4)


if __name__ == "__main__":
    main()
