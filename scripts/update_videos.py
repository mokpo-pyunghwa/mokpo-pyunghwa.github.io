# -*- coding: utf-8 -*-
"""
목포평화교회 유튜브(@평매묵) 롱폼 영상 자동 분류 및 업데이트 스크립트
- 공식 롱폼 전용 피드(UULFy3s12iYUP-836NzRQadOkQ) 사용 -> 쇼츠 자동 제외
- 영상 길이(15분 이상 = 주일 설교 / 15분 미만 = 평매묵 5분 묵상) + 제목 키워드로 설교와 평매묵 정확히 구별
- 최신 주일 설교 1편 + 최신 평매묵 롱폼 6편을 data/videos.json에 저장
- 새 영상이 없을 때는 파일을 건드리지 않고 NO_CHANGE 출력
"""

import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

CHANNEL_URL = "https://www.youtube.com/@%ED%8F%89%EB%A7%A4%EB%AC%B5"
LONGFORM_FEED_URL = "https://www.youtube.com/feeds/videos.xml?playlist_id=UULFy3s12iYUP-836NzRQadOkQ"
DATA_FILE = Path(r"d:\목포평화교회 홈페이지\data\videos.json")
BIBLE_MASTERY_FILE = Path(r"d:\목포평화교회 홈페이지\data\bible_mastery.json")
MAX_SERMONS = 6
MAX_MEDITATIONS = 6
SERMON_MIN_SECONDS = 900  # 15분 이상은 주일 설교로 분류

SERMON_KEYWORDS = ("설교", "주일예배", "신년예배", "송년예배", "성탄예배", "빛으로 오시는 주님")
MEDITATION_KEYWORDS = ("평매묵", "묵상", "예언서", "사사 이야기", "이사야", "창세기", "출애굽기")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}


def fetch_feed() -> list[dict]:
    req = urllib.request.Request(LONGFORM_FEED_URL, headers=HEADERS)
    xml_bytes = urllib.request.urlopen(req, timeout=15).read()
    root = ET.fromstring(xml_bytes)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
        "media": "http://search.yahoo.com/mrss/",
    }
    items = []
    for entry in root.findall("atom:entry", ns)[:15]:
        vid = entry.find("yt:videoId", ns).text
        pub = entry.find("atom:published", ns).text[:10]
        title = entry.find("atom:title", ns).text.strip()
        desc_el = entry.find("media:group/media:description", ns)
        desc = (desc_el.text or "").strip() if desc_el is not None else ""
        items.append({"videoId": vid, "date": pub, "title": title, "description": desc})
    return items


def fetch_duration_seconds(video_id: str) -> int:
    """유튜브 영상 페이지에서 lengthSeconds(초)를 조회한다."""
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        req = urllib.request.Request(url, headers=HEADERS)
        html_text = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")
        m = re.search(r'"lengthSeconds":"(\d+)"', html_text)
        if m:
            return int(m.group(1))
    except Exception:
        pass
    return 0


def classify_video(item: dict, duration_sec: int) -> str:
    title = item["title"]
    if any(k in title for k in SERMON_KEYWORDS):
        return "sermon"
    if any(k in title for k in MEDITATION_KEYWORDS):
        return "meditation"
    if duration_sec >= SERMON_MIN_SECONDS:
        return "sermon"
    return "meditation"


def extract_scripture_label(title: str, duration_sec: int) -> str:
    m = re.search(r"\(([^)]+)\)", title)
    if m:
        inside = m.group(1).strip()
        if len(inside) <= 22:
            return f"{inside} · 묵상"
    mins = max(1, round(duration_sec / 60)) if duration_sec else 5
    return f"평매묵 · {mins}분 묵상"


def clean_summary(desc: str, fallback: str) -> str:
    lines = [l.strip() for l in desc.splitlines() if l.strip() and not l.strip().startswith("#") and "http" not in l]
    if lines:
        text = " ".join(lines[:2])
        return text if len(text) <= 95 else text[:92].rstrip() + "..."
    return fallback


def format_korean_date(date_str: str) -> str:
    y, m, d = date_str.split("-")
    return f"{int(y)}년 {int(m)}월 {int(d)}일 주일예배"


def main() -> None:
    existing = {}
    if DATA_FILE.exists():
        try:
            existing = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    feed_items = fetch_feed()
    sermons = []
    meditations = []

    for it in feed_items:
        dur = fetch_duration_seconds(it["videoId"])
        kind = classify_video(it, dur)
        it["durationSec"] = dur
        print(f"  [{kind:10s}] {it['videoId']} | {dur//60:2d}m{dur%60:02d}s | {it['date']} | {it['title']}")
        if kind == "sermon":
            sermons.append(it)
        else:
            meditations.append(it)

    # 주일 설교 누적 보관 (개수 제한 없이 기존 설교 + 새 설교 병합, 최신순 정렬)
    prev_sermon = existing.get("featuredSermon", {})
    prev_sermon_map = {s["videoId"]: s for s in existing.get("recentSermons", []) if "videoId" in s}
    merged_sermon_map = dict(prev_sermon_map)
    for s in sermons:
        if s["videoId"] not in merged_sermon_map:
            clean_title = re.sub(r"^\d{4}\.\d{2}\.\d{2}\.?\s*", "", s["title"]).strip()
            mins = max(1, round(s["durationSec"] / 60)) if s["durationSec"] else 25
            merged_sermon_map[s["videoId"]] = {
                "videoId": s["videoId"],
                "date": s["date"],
                "label": f"주일 설교 · {mins}분",
                "title": clean_title,
                "summary": clean_summary(s["description"], "목포평화교회 주일예배 생명의 말씀을 함께 나눕니다."),
            }
    recent_sermons = sorted(
        merged_sermon_map.values(),
        key=lambda x: x.get("date", ""),
        reverse=True,
    )

    if sermons:
        top = sermons[0]
        if prev_sermon.get("videoId") == top["videoId"]:
            featured_sermon = prev_sermon
        else:
            featured_sermon = {
                "videoId": top["videoId"],
                "badge": "최신 주일 설교",
                "date": format_korean_date(top["date"]),
                "title": top["title"],
                "scripture": "주일예배 말씀",
                "preacher": "김현성 담임목사",
                "excerpt": clean_summary(top["description"], "목포평화교회 주일예배 생명의 말씀을 함께 나눕니다."),
            }
    else:
        featured_sermon = prev_sermon

    # 최신 평매묵 6편 구성
    prev_med_map = {m["videoId"]: m for m in existing.get("meditations", []) if "videoId" in m}
    new_meditations = []
    for m in meditations[:MAX_MEDITATIONS]:
        if m["videoId"] in prev_med_map:
            new_meditations.append(prev_med_map[m["videoId"]])
        else:
            # 제목 앞의 날짜 접두사(예: 2026.12.11. )를 깔끔하게 정리
            clean_title = re.sub(r"^\d{4}\.\d{2}\.\d{2}\.?\s*", "", m["title"]).strip()
            new_meditations.append({
                "videoId": m["videoId"],
                "date": m["date"],
                "label": extract_scripture_label(clean_title, m["durationSec"]),
                "title": clean_title,
                "summary": clean_summary(
                    m["description"],
                    "하루를 말씀으로 여는 목포평화교회 평매묵(평화매일묵상) 5분 묵상입니다.",
                ),
            })

    new_payload = {
        "channelUrl": CHANNEL_URL,
        "featuredSermon": featured_sermon,
        "recentSermons": recent_sermons,
        "meditations": new_meditations,
    }

    old_ids = (
        existing.get("featuredSermon", {}).get("videoId"),
        [s.get("videoId") for s in existing.get("recentSermons", [])],
        [m.get("videoId") for m in existing.get("meditations", [])],
    )
    new_ids = (
        featured_sermon.get("videoId"),
        [s.get("videoId") for s in recent_sermons],
        [m.get("videoId") for m in new_meditations],
    )

    # 성경통달하기 9일 완성 시리즈 자동 영구 박제 (제목에 '통달' 포함 시 빈 회차에 자동 등록)
    bible_updated = False
    if BIBLE_MASTERY_FILE.exists():
        try:
            bdata = json.loads(BIBLE_MASTERY_FILE.read_text(encoding="utf-8"))
            episodes = bdata.get("episodes", [])
            existing_b_ids = {ep.get("videoId") for ep in episodes if ep.get("videoId")}
            # 오래된 순으로 정렬해서 1강부터 순서대로 채움
            bible_vids = [it for it in reversed(feed_items) if "통달" in it["title"] and it["videoId"] not in existing_b_ids]
            for bv in bible_vids:
                # 회차 번호(예: 1강, 2강, 1일차)가 제목에 있으면 해당 번호, 없으면 첫 빈 칸
                day_m = re.search(r"([1-9])\s*(강|일|편|화)", bv["title"])
                target_ep = None
                if day_m:
                    day_num = int(day_m.group(1))
                    target_ep = next((ep for ep in episodes if ep.get("day") == day_num and not ep.get("videoId")), None)
                if target_ep is None:
                    target_ep = next((ep for ep in episodes if not ep.get("videoId")), None)
                if target_ep is not None:
                    target_ep["videoId"] = bv["videoId"]
                    target_ep["title"] = re.sub(r"^\d{4}\.\d{2}\.\d{2}\.?\s*", "", bv["title"]).strip()
                    target_ep["summary"] = clean_summary(bv["description"], "목포평화교회 성경통달하기 9일 완성 강의입니다.")
                    bible_updated = True
                    print(f"  [bible_mastery] 제{target_ep['day']}강 영구 등록: {target_ep['title']}")
            if bible_updated:
                BIBLE_MASTERY_FILE.write_text(json.dumps(bdata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except Exception as ex:
            print("bible_mastery update skipped:", ex)

    if old_ids == new_ids and not bible_updated and DATA_FILE.exists():
        print("STATUS: NO_CHANGE")
        return

    DATA_FILE.write_text(json.dumps(new_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"STATUS: UPDATED (주일 설교 {len(recent_sermons)}편 + 평매묵 {len(new_meditations)}편 + 성경통달하기갱신={bible_updated})")


if __name__ == "__main__":
    main()
