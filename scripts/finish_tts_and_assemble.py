#!/usr/bin/env python3
"""
Finish generating any missing Thai thriller TTS WAVs via REST (hard 45s timeout)
and assemble all 30 Google Flow 9:16 clips + narration into the final ~5-min MP4.
"""

import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
import wave

import imageio_ffmpeg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

sys.path.insert(0, r"d:\Tattoo studio")
import build_thriller_video as btv

API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
TTS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


def generate_missing_tts(scenes: list[dict]) -> None:
    btv.AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for s in scenes:
        sid = s["id"]
        out = btv.AUDIO_DIR / f"scene_{sid:02d}.wav"
        if out.exists() and out.stat().st_size > 1000:
            continue
        voice_cue = s["voiceCue"]
        style = (
            "Deep, low-pitched, suspenseful, eerie, mysterious Thai documentary thriller narrator. "
            f"Moderate-slow crisp pacing with subtle dramatic pauses. Specific direction: {voice_cue}"
        )
        ok = False
        # Try Interactions TTS models first, then fallback to generateContent TTS (same Charon voice!)
        tts_models = ["gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts"]
        for model_name in tts_models:
            if ok:
                break
            body = json.dumps({
                "model": model_name,
                "input": [{
                    "type": "user_input",
                    "content": [{
                        "type": "text",
                        "text": s["narration"],
                        "annotations": [{"type": "speech_metadata", "style": style}],
                    }],
                }],
                "response_format": {"type": "audio"},
                "generation_config": {"speech_config": [{"voice": "Charon"}]},
            }).encode("utf-8")

            try:
                req = urllib.request.Request(
                    TTS_URL,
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
                    raise RuntimeError("No audio payload")
                out.write_bytes(base64.b64decode(audio_b64))
                dur = btv.get_wav_duration(out)
                print(f"[TTS] Scene {sid:02d} ({model_name}): generated ({dur:.2f}s)")
                ok = True
                time.sleep(1.5)
            except Exception as e:
                print(f"[TTS] Scene {sid:02d} ({model_name}) failed: {e}")

        if not ok:
            # Fallback to generateContent TTS (24kHz 16-bit mono PCM -> WAV) with same Charon voice
            for gc_model in ["gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts", "gemini-3.1-flash-tts-preview"]:
                if ok:
                    break
                gc_url = f"https://generativelanguage.googleapis.com/v1beta/models/{gc_model}:generateContent"
                gc_body = json.dumps({
                    "contents": [{"parts": [{"text": f"Speak in a deep, mysterious, suspenseful Thai thriller narrator tone ({voice_cue}): {s['narration']}"}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Charon"}}},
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
                    dur = btv.get_wav_duration(out)
                    print(f"[TTS] Scene {sid:02d} ({gc_model}): generated ({dur:.2f}s)")
                    ok = True
                    time.sleep(2.0)
                except Exception as e:
                    print(f"[TTS] Scene {sid:02d} ({gc_model}) failed: {e}")
                    time.sleep(4)
        if not ok:
            raise RuntimeError(f"Failed TTS for scene {sid}")
    print(f"[TTS] All {len(scenes)} WAV files ready!")


def get_duration(ffmpeg_exe: str, path: Path) -> float:
    res = subprocess.run([ffmpeg_exe, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 8.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def mux_cinematic_scene(ffmpeg_exe: str, sid: int) -> tuple[Path, float]:
    vid = btv.SCENES_DIR / f"scene_{sid:02d}.mp4"
    aud = btv.AUDIO_DIR / f"scene_{sid:02d}.wav"
    out = btv.MUXED_DIR / f"scene_{sid:02d}_final.mp4"
    btv.MUXED_DIR.mkdir(parents=True, exist_ok=True)

    vid_dur = get_duration(ffmpeg_exe, vid)
    tts_raw_dur = btv.get_wav_duration(aud)

    # Slightly tighten very long slow-cadence TTS (e.g. 16-20s -> ~11-14s) so total video is ~5:00-5:45
    # while keeping deep thriller tone natural (atempo capped at 1.32x).
    if tts_raw_dur > 13.5:
        atempo = min(1.32, tts_raw_dur / 11.2)
    elif tts_raw_dur > 10.5:
        atempo = min(1.18, tts_raw_dur / 10.0)
    else:
        atempo = 1.0

    tts_eff_dur = tts_raw_dur / atempo
    target_dur = max(vid_dur, tts_eff_dur + 0.75)

    # Smooth cinematic slow-motion stretch (no frozen frames!)
    pts_factor = target_dur / vid_dur
    fade_out_start = max(0.0, target_dur - 0.30)

    v_filter = (
        f"[0:v]setpts={pts_factor:.4f}*PTS,"
        f"scale=720:1280:force_original_aspect_ratio=decrease,"
        f"pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p,"
        f"fade=t=in:st=0:d=0.25,fade=t=out:st={fade_out_start:.2f}:d=0.25[vout]"
    )

    # Ambient video audio gently slowed/looped at 28% volume under clear Thai thriller narration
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


def main():
    scenes = btv.extract_scenes(btv.HTML_PATH)
    print(f"Loaded {len(scenes)} scenes.")
    generate_missing_tts(scenes)

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    muxed = []
    total_dur = 0.0
    for s in scenes:
        p, d = mux_cinematic_scene(ffmpeg_exe, s["id"])
        muxed.append(p)
        total_dur += d

    out_mp4 = btv.FINAL_MP4
    btv.concat_final(ffmpeg_exe, muxed, out_mp4)
    actual_dur = get_duration(ffmpeg_exe, out_mp4)
    mins = int(actual_dur // 60)
    secs = actual_dur % 60
    print(f"[SUMMARY] Final 9:16 Video: {out_mp4}")
    print(f"[SUMMARY] Duration: {mins}m {secs:05.2f}s ({actual_dur:.2f}s total) | Size: {out_mp4.stat().st_size / (1024*1024):.2f} MB")


if __name__ == "__main__":
    main()
