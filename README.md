# เดอะ ตำนาน - The Tamnan (Sak Yant Dark-Cinema Series)

คลังเก็บ **Story / Script & Prompt Kits**, **ภาพประกอบปกคลิป (Thumbnails 16:9)**, **สคริปต์ระบบผลิตวิดีโออัตโนมัติ (Python + Gemini TTS + FFmpeg)** และ **Agent Skills** สำหรับช่อง **เดอะ ตำนาน - The Tamnan**

- **YouTube Channel:** https://www.youtube.com/channel/UC9Ps3Sk8avP7rPOL5-P_Bug
- **Facebook Page:** https://www.facebook.com/profile.php?id=61597133887908

---

## Episodes Published

| EP | หัวข้อ | สัดส่วน | YouTube | Facebook | Story / Prompt Kit |
|---|---|---|---|---|---|
| **EP.1** | ปริศนาความเป็นมาลายสักไทย (สักยันต์โบราณ) | 9:16 | [Watch on YouTube](https://www.youtube.com/watch?v=LJobZEcJUZI) | — | `stories/sak_yant_thriller_9x16_5min.html` |
| **EP.2** | ยันต์สัตว์อาถรรพ์ (เสือเผ่น หนุมาน พญานาค สิงห์ ครุฑ) | 16:9 | [Watch on YouTube](https://youtu.be/ycQLrn_6F5Q) | [Watch on Facebook](https://www.facebook.com/reel/1791096108645210) | `stories/sak_yant_ep2_beasts_16x9_5min.html` |
| **EP.3** | อาถรรพ์ข้อห้ามสักยันต์ & ตำนานของเสื่อม / ของเข้าตัว | 16:9 | [Watch on YouTube](https://youtu.be/weMCJFBISfM) | [Watch on Facebook](https://www.facebook.com/reel/1656675382275556/) | `stories/sak_yant_ep3_taboos_16x9_5min.html` |
| **EP.4** | สูตรลับหมึกสักโบราณ & ตำนานสักน้ำมันล่องหน | 16:9 | [Watch on YouTube](https://youtu.be/74BoK-1wcnU) | [Watch on Facebook](https://www.facebook.com/reel/1715265376621835) | `stories/sak_yant_ep4_ink_oil_16x9_5min.html` |

---

## Thumbnails (ภาพประกอบ 16:9)

### EP.2 — ยันต์สัตว์อาถรรพ์
![EP.2 Thumbnail](thumbnails/ep2_thumbnail_16x9_with_text.jpg)

### EP.3 — อาถรรพ์ข้อห้าม ของเสื่อม • ของเข้าตัว
![EP.3 Thumbnail](thumbnails/ep3_thumbnail_16x9_with_text.jpg)

### EP.4 — สูตรลับหมึกโบราณ สักหมึก • สักน้ำมัน
![EP.4 Thumbnail](thumbnails/ep4_thumbnail_16x9_with_text.jpg)

---

## Repository Structure

```text
├── README.md
├── stories/                              # Interactive HTML Script & 30-Scene Prompt Kits (EP.1–EP.4)
├── thumbnails/                           # 16:9 YouTube & Facebook Thumbnails (with text + clean key art)
├── scripts/                              # Python TTS + FFmpeg cinematic assembly pipelines
├── skills/
│   ├── the-tamnan-video-producer/        # Reusable Agent Skill for producing new episodes
│   ├── banana3-25d-parallax/             # 2.5D Parallax video skill
│   ├── voxcpm/                           # VoxCPM2 multilingual TTS skill
│   └── drawio-diagrams/                  # Draw.io diagram skill
└── docs/                                 # Design specs & production plans
```
