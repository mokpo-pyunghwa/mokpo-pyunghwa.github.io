# -*- coding: utf-8 -*-
"""
목포평화교회 주보 자동 변환 및 홈페이지 반영 스크립트
- 2027.01.03 연습 PDF 주보 포맷(2페이지 A4 가로 3단)과 동일한 레이아웃으로 변환
- 원본 폴더: D:\\00 평화교회\\03 주보 (하위 폴더 포함 .hwpx 파일 자동 탐색)
- 오늘 날짜 이하(<= today)의 최신 주보 최대 3개를 선별하여 PDF 생성
- data/bulletin.json 및 data/news.json 자동 업데이트
"""

import base64
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

SOURCE_DIR = Path(r"D:\00 평화교회\03 주보")
SITE_DIR = Path(r"d:\목포평화교회 홈페이지")
ASSETS_DIR = SITE_DIR / "scripts" / "assets"
BULLETINS_DIR = SITE_DIR / "bulletins"
DATA_FILE = SITE_DIR / "data" / "bulletin.json"
NEWS_FILE = SITE_DIR / "data" / "news.json"
MAX_BULLETINS = 3

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]

DATE_RE = re.compile(r"(\d{4})\.(\d{2})\.(\d{2})\.")


def find_browser() -> str:
    for p in EDGE_CANDIDATES:
        if os.path.exists(p):
            return p
    raise RuntimeError("PDF 변환용 Edge 또는 Chrome 브라우저를 찾을 수 없습니다.")


def img_to_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def extract_all_lines(hwpx_path: Path) -> list[str]:
    """HWPX의 각 문단(<hp:p>)에서 직속 <hp:run>/<hp:t>만 합쳐 단어 중간이 끊어지지 않게 추출한다."""
    with zipfile.ZipFile(hwpx_path, "r") as z:
        xml_bytes = z.read("Contents/section0.xml")
    root = ET.fromstring(xml_bytes)
    lines = []
    for p in root.iter():
        if p.tag.endswith("}p"):
            parts = []
            for child in p:
                if child.tag.endswith("}run"):
                    for sub in child:
                        if sub.tag.endswith("}t") and sub.text:
                            parts.append(sub.text)
            joined = "".join(parts).strip()
            if joined:
                lines.append(joined)
    return lines


def parse_bulletin(hwpx_path: Path, date_str: str) -> dict:
    lines = extract_all_lines(hwpx_path)
    full_text = "\n".join(lines)

    dt = datetime.date.fromisoformat(date_str)
    display_date = f"{dt.year}년 {dt.month}월 {dt.day}일"

    # 통권 번호
    vol_match = re.search(r"통권\s*(\d+)\s*권\s*제\s*(\d+)\s*호", full_text)
    if vol_match:
        volume = f"통권 {vol_match.group(1)}권 제{vol_match.group(2)}호"
    else:
        num_match = re.search(r"주보\s*(\d+)", hwpx_path.name)
        issue = num_match.group(1) if num_match else "1"
        volume = f"통권 {dt.year - 1977}권 제{int(issue)}호"

    # 1) 주일 헌금 명단 파싱 (주일 헌금 ~ 예배 및 기도회 안내)
    offering_labels = [
        "십 일 조", "십일조", "감사헌금", "일천번제", "생일감사",
        "차량헌금", "선교헌금", "건축헌금", "목적헌금", "성탄감사", "추수감사", "신년감사", "절기헌금"
    ]
    offerings = []
    off_start = next((i for i, l in enumerate(lines) if "주일 헌금" in l), None)
    off_end = next((i for i, l in enumerate(lines) if "예배 및 기도회 안내" in l), None)
    if off_start is not None and off_end is not None and off_end > off_start:
        seg = lines[off_start + 1 : off_end]
        i = 0
        while i < len(seg):
            cur = seg[i]
            matched_label = next((lb for lb in offering_labels if cur.startswith(lb)), None)
            if matched_label:
                label = cur
                i += 1
                # 목적헌금 다음 줄이 (프로젝터) 같은 부제인 경우 합치기
                if i < len(seg) and seg[i].startswith("(") and seg[i].endswith(")"):
                    label = f"{label}<br/><small>{html.escape(seg[i])}</small>"
                    i += 1
                names = []
                while i < len(seg) and not any(seg[i].startswith(lb) for lb in offering_labels):
                    names.append(seg[i])
                    i += 1
                offerings.append((label, " ".join(names)))
            else:
                i += 1

    # 2) 수요 기도합주회
    wed_prayer = ""
    wed_word = ""
    for l in lines:
        if l.startswith("기도 :") and len(l) > 4:
            wed_prayer = l.replace("기도 :", "").strip()
        if l.startswith("말씀 :") and len(l) > 4:
            wed_word = l.replace("말씀 :", "").strip()

    # 3) 주일 예배 및 찬양 기도회 순서
    kyodok = next((l for l in lines if "교독문" in l), "* 교독문")
    kyodok = kyodok.lstrip("* ").strip()

    hymns = [l for l in lines if re.search(r"찬송\s*\d+\s*장", l) and "헌금" not in l]
    open_hymn = hymns[0].lstrip("* ").strip() if len(hymns) >= 1 else "찬송"
    close_hymn = hymns[-1].lstrip("* ").strip() if len(hymns) >= 2 else "찬송"

    offering_hymn = next((l for l in lines if "헌금 찬송" in l), "헌금 찬송")

    prayer = ""
    for i, l in enumerate(lines):
        if l.startswith("기도") and ("장로" in l or (i + 1 < len(lines) and "장로" in lines[i + 1])):
            prayer = l.replace("기도", "").strip(" :") or lines[i + 1].strip()
            break
    prayer = prayer.replace("나재절", "나재철") or "장로"

    # 오후 예배 제목 (찬양 기도회 / 선교부 헌신예배 등)
    afternoon_title = "찬양 기도회"
    afternoon_leader = "김현성 목사"
    for i, l in enumerate(lines):
        if "오후 2시 20분" in l and i > 0:
            afternoon_title = lines[i - 1]
            if i + 2 < len(lines):
                afternoon_leader = lines[i + 2]
            break

    # 성경봉독, 설교 제목, 오후 예배 상세
    scripture_parts = []
    sermon_parts = []
    sermon_sub = ""
    after_prayer = ""
    after_body = []

    for i, l in enumerate(lines):
        if l == "성경봉독":
            j = i + 1
            while j < len(lines):
                cand = lines[j]
                if cand in ("기도", "송년 예배 설교", "주일 예배 설교") or "헌금 찬송" in cand:
                    break
                if re.search(r"\d+:\d+", cand):
                    scripture_parts.append(cand)
                    j += 1
                else:
                    break
            if j < len(lines) and lines[j] == "기도" and j + 1 < len(lines):
                after_prayer = lines[j + 1]
                j += 2
            while j < len(lines):
                cand = lines[j]
                if "헌금 찬송" in cand or "치유 &" in cand:
                    break
                if cand in ("송년 예배 설교", "주일 예배 설교"):
                    sermon_sub = cand
                elif cand.startswith("(") and "동영상" in cand:
                    sermon_parts.append(cand)
                elif any(k in cand for k in ("3분 묵상", "셀안부", "셀원 기도", "주기도문", "마 6:34")):
                    after_body.append(cand)
                else:
                    sermon_parts.append(cand)
                j += 1
            break

    # 선교부 헌신예배 등 특수 오후예배 처리
    if "헌신예배" in afternoon_title:
        spec_start = next((i for i, l in enumerate(lines) if afternoon_title in l), None)
        if spec_start:
            for l in lines[spec_start : spec_start + 15]:
                if "기도" == l:
                    continue
                if "권사" in l and not after_prayer:
                    after_prayer = l
                elif any(k in l for k in ("특송", "말씀:", "선교사", "경계를")):
                    after_body.append(l)

    scripture = " / ".join(scripture_parts) if scripture_parts else "주일 본문"
    raw_sermon = " ".join(p for p in sermon_parts if not p.startswith("(")).strip()
    sermon_note = next((p for p in sermon_parts if p.startswith("(")), "")
    sermon_title = re.sub(r"\s+", " ", raw_sermon) or "주일예배 말씀"

    # 4) 성경일독 주간 계획
    bible_plan = {}
    bible_plan_title = f"{dt.year}년 성경일독 주간 계획"
    for i, l in enumerate(lines):
        if "성경일독 주간 계획" in l:
            bible_plan_title = l
            for k in range(i + 1, min(i + 18, len(lines) - 1)):
                if lines[k] in ("월", "화", "수", "목", "금", "토", "일"):
                    bible_plan[lines[k]] = lines[k + 1]
            break

    # 5) 중보기도 제목
    prayers = []
    prayer_title = f"{dt.month}월 중보기도 제목"
    for i, l in enumerate(lines):
        if "중보기도 제목" in l:
            prayer_title = l
            j = i + 1
            while j < len(lines) and "예배 섬김 위원" not in lines[j] and not re.match(r"^\d+월$", lines[j]):
                if re.match(r"^\d+\.$", lines[j]) and j + 1 < len(lines):
                    item_txt = lines[j + 1]
                    if j + 2 < len(lines) and not re.match(r"^\d+\.$", lines[j + 2]) and not re.match(r"^\d+월$", lines[j + 2]) and "예배 섬김 위원" not in lines[j + 2]:
                        item_txt += " " + lines[j + 2]
                        j += 3
                    else:
                        j += 2
                    prayers.append(item_txt)
                else:
                    j += 1
            break

    # 6) 예배 섬김 위원 테이블
    committee = {"month": f"{dt.month}월", "weeks": [], "rows": {}, "offering_officer": "", "usher": ""}
    comm_idx = next((i for i, l in enumerate(lines) if "예배 섬김 위원" in l), None)
    if comm_idx is not None:
        if comm_idx > 0 and lines[comm_idx - 1].endswith("월"):
            committee["month"] = lines[comm_idx - 1]
        seg = lines[comm_idx + 1 : comm_idx + 40]
        weeks = [w for w in seg[:6] if re.match(r"^\d+주$", w)]
        n_w = len(weeks) or 4
        committee["weeks"] = weeks or ["1주", "2주", "3주", "4주"]
        for role in ("주일예배", "찬양예배", "수요기도회"):
            if role in seg:
                r_i = seg.index(role)
                committee["rows"][role] = seg[r_i + 1 : r_i + 1 + n_w]
        if "헌금위원" in seg:
            committee["offering_officer"] = seg[seg.index("헌금위원") + 1]
        if "안내위원" in seg:
            committee["usher"] = seg[seg.index("안내위원") + 1]

    # 7) 목포평화교회 이야기 (목회 칼럼 또는 일정)
    story_lines = []
    start_idx = next((i + 1 for i, l in enumerate(lines) if "작은 일에 충성하는" in l), None)
    if start_idx is not None:
        for l in lines[start_idx:]:
            if "목포평화교회 표어" in l or re.match(r"^1\.$", l):
                break
            story_lines.append(l)

    # 8) 교회 소식 & 생일 축하 & 월간 일정
    news_items = []
    birthday = ""
    news_start = next((i + 1 for i, l in enumerate(lines) if "목포평화교회 표어" in l), None)
    if news_start is not None:
        j = news_start
        while j < len(lines):
            l = lines[j]
            if l.startswith("* 상황에 따라") or l == "12월":
                break
            if "생일 축하" in l:
                if j + 1 < len(lines) and not lines[j + 1].startswith("*"):
                    birthday = lines[j + 1]
                break
            if re.match(r"^\d+\.$", l):
                num = l.rstrip(".")
                title = lines[j + 1] if j + 1 < len(lines) else ""
                body_parts = []
                k = j + 2
                while k < len(lines) and not re.match(r"^\d+\.$", lines[k]) and "생일 축하" not in lines[k] and not lines[k].startswith("* 상황에 따라") and lines[k] != "●":
                    body_parts.append(lines[k])
                    k += 1
                news_items.append({"num": num, "title": title, "body": " ".join(body_parts)})
                j = k
                continue
            j += 1

    # 주보 카드 제목
    if dt.month == 12 and dt.day >= 26:
        bulletin_title = f"{dt.year}년 송년주일예배 주보"
    elif dt.month == 12 and 19 <= dt.day <= 25:
        bulletin_title = "성탄감사·대림절 주일예배 주보"
    else:
        bulletin_title = "주일예배 주보"

    return {
        "id": f"bulletin-{date_str}",
        "date": date_str,
        "year": dt.year,
        "displayDate": display_date,
        "volume": volume,
        "title": bulletin_title,
        "sermonTitle": sermon_title,
        "sermonSub": sermon_sub,
        "sermonNote": sermon_note,
        "scripture": scripture,
        "preacher": "김현성 담임목사",
        "kyodok": kyodok,
        "openHymn": open_hymn,
        "closeHymn": close_hymn,
        "offeringHymn": offering_hymn,
        "prayer": prayer,
        "afternoonTitle": afternoon_title,
        "afternoonLeader": afternoon_leader,
        "afterPrayer": after_prayer or "담당 권사",
        "afterBody": after_body,
        "wedPrayer": wed_prayer,
        "wedWord": wed_word,
        "offerings": offerings,
        "storyLines": story_lines,
        "newsItems": news_items,
        "birthday": birthday,
        "biblePlanTitle": bible_plan_title,
        "biblePlan": bible_plan,
        "prayerTitle": prayer_title,
        "prayers": prayers[:5],
        "committee": committee,
        "pdfUrl": f"bulletins/{date_str}.pdf",
    }


def build_story_column_html(b: dict, pastor_uri: str) -> str:
    """1페이지 왼쪽 단(목포평화교회 이야기)을 1월 3일 PDF 포맷 그대로 구성."""
    e = html.escape
    lines = [l for l in b["storyLines"] if l != "김현성목사 드림" and l != "김현성 목사 드림"]

    # 송년 일정 안내 형식인지 일반 목회 칼럼인지 자동 판별
    if any("2026년 12월" in l or "2027년 1월" in l for l in lines):
        return f"""
        <div class="story-card story-card-navy">
          <div class="story-card-title">2026년 12월 일정</div>
          <p><strong>25일</strong> : 예산 편성 모임 2 및 회계 감사</p>
          <p><strong>25일 : 성탄절 예배 (오전 11:00)</strong><br/><span class="indent-sub">기도: 나재철 장로 (점심 식사는 있습니다.)</span></p>
          <p><strong>31일 : 송구영신 예배 (밤 11:00)</strong><br/><span class="indent-sub">기도: 문태인 장로 · 친교 (저녁 9:00–11:00)</span></p>
          <div class="alert-red">목요일 밤 11:00 기도합주회와 송구영신예배를 함께 하겠습니다.</div>
        </div>

        <div class="story-card story-card-gold">
          <div class="story-card-title">2027년 1월 일정</div>
          <p><strong>3일</strong> : 신년예배, 성경일독 시상</p>
          <p><strong>3일 : 사무총회 (오후 2:30)</strong></p>
          <p><strong>4일(월)–8일(금) : 신년 특별새벽기도회</strong></p>
          <div class="dawn-grid">
            <span><strong>월</strong> : 나재철 장로</span>
            <span><strong>화</strong> : 문태인 장로</span>
            <span><strong>수</strong> : 김미림 권사</span>
            <span><strong>목</strong> : 최미숙 권사</span>
            <span><strong>금</strong> : 배금란 권사</span>
          </div>
        </div>

        <div class="story-card story-card-gold" style="margin-top:0;">
          <div class="pastor-closing-row">
            <div class="pastor-closing-text">
              <p>※ <strong>12/21일부터 1/1일까지</strong>는 신년 교회 행정과 사무총회 준비로 평매묵을 쉽니다.</p>
              <p>이 기간 동안 성경일독표를 중심으로 영성훈련을 계속하시기를 바랍니다. 특별히 성경일독에 힘써 주시기 바랍니다.</p>
            </div>
            <div class="pastor-pic-card">
              <img src="{pastor_uri}" alt="김현성 목사" />
              <span>김현성 목사 드림</span>
            </div>
          </div>
        </div>
        """

    # 일반 목회 칼럼 (원본 HWPX에서 문장 중간에 줄바꿈된 경우 자동 연결 + 캐리커처만 별도 칸)
    col_title = lines[0] if lines else "목포평화교회 이야기"
    raw_body = lines[1:] if len(lines) > 1 else []
    col_body = []
    for p in raw_body:
        if col_body and not re.search(r"[.?!\"”’)\]]$", col_body[-1]):
            col_body[-1] = col_body[-1] + p
        else:
            col_body.append(p)
    if len(col_body) >= 2:
        main_paras = "".join(f"<p>{e(p)}</p>" for p in col_body[:-1])
        last_para = f"<p>{e(col_body[-1])}</p>"
    else:
        main_paras = ""
        last_para = "".join(f"<p>{e(p)}</p>" for p in col_body)
    return f"""
    <div class="story-card story-card-navy" style="flex-grow:1; display:flex; flex-direction:column;">
      <div class="story-card-title">{e(col_title)}</div>
      <div class="column-body" style="flex-grow:1;">
        {main_paras}
        <div class="pastor-closing-row">
          <div class="pastor-closing-text">{last_para}</div>
          <div class="pastor-pic-card">
            <img src="{pastor_uri}" alt="김현성 목사" />
            <span>김현성 목사 드림</span>
          </div>
        </div>
      </div>
    </div>
    """


def render_bulletin_html(b: dict, assets: dict) -> str:
    """2027.01.03 연습 PDF와 동일한 2페이지 A4 가로 3단 주보 HTML."""
    e = html.escape

    # 헌금 표 행 (1월 3일 주보처럼 이름 간격은 촘촘하게, 이름 중간 줄바꿈만 방지)
    offering_rows = ""
    for label, names in b["offerings"]:
        tokens = [tok for tok in re.split(r"\s+", names.strip()) if tok]
        if tokens:
            names_html = "".join(f'<span class="person-name">{e(tok)}</span>' for tok in tokens)
        else:
            names_html = ""
        offering_rows += f"<tr><th>{label}</th><td>{names_html}</td></tr>"
    if not offering_rows:
        offering_rows = "<tr><th>주일헌금</th><td>감사함으로 드립니다.</td></tr>"

    # 오후 찬양기도회 중간 내용
    after_mid_html = "<br/>".join(e(x) for x in b["afterBody"]) if b["afterBody"] else "말씀과 찬양"

    # 교회 소식 (원형 번호)
    news_html = "".join(
        f"""
        <div class="news-item">
          <div class="news-head"><span class="circ-num">{e(it['num'])}</span><strong>{e(it['title'])}</strong></div>
          <p class="news-body">{e(it['body'])}</p>
        </div>
        """
        for it in b["newsItems"][:6]
    )

    birthday_html = (
        f'<div class="birthday-bar">● <strong>생일 축하합니다.</strong> &nbsp; {e(b["birthday"])}</div>'
        if b["birthday"]
        else ""
    )

    # 성경일독 주간 계획 (토=파랑, 일=빨강)
    plan = b["biblePlan"]
    pairs = [("월", "목"), ("화", "금"), ("수", "토"), ("", "일")]
    bible_rows = ""
    for l_d, r_d in pairs:
        r_cls = "sat" if r_d == "토" else ("sun" if r_d == "일" else "")
        bible_rows += (
            f"<tr>"
            f"<th>{l_d}</th><td>{e(plan.get(l_d, '')) if l_d else ''}</td>"
            f"<th class='{r_cls}'>{r_d}</th><td class='{r_cls}'>{e(plan.get(r_d, ''))}</td>"
            f"</tr>"
        )

    prayers_html = "".join(f"<li>{e(p)}</li>" for p in b["prayers"])

    # 예배 섬김 위원 표
    comm = b["committee"]
    weeks = comm["weeks"]
    w_headers = "".join(f"<th>{e(w)}</th>" for w in weeks)
    comm_rows = ""
    for role in ("주일예배", "찬양예배", "수요기도회"):
        vals = comm["rows"].get(role, [""] * len(weeks))
        tds = "".join(f"<td>{e(v)}</td>" for v in vals)
        comm_rows += f"<tr><th>{role}</th>{tds}</tr>"

    # 표어 배너
    banner_html = (
        f'<div class="motto-banner"><img src="{assets["motto"]}" alt="목포평화교회 표어" /></div>'
        if assets["motto"]
        else '<div class="motto-fallback">2027년 표어 : 성령충만! 은혜충만!</div>'
    )

    # 설교 메모 줄 13개
    memo_lines = "".join('<div class="memo-line"></div>' for _ in range(13))

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<style>
  @page {{
    size: A4 landscape;
    margin: 7mm 8mm;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Malgun Gothic', 'Pretendard', sans-serif;
    color: #1E293B;
    font-size: 8.6pt;
    line-height: 1.44;
    background: #FFFFFF;
    word-break: keep-all;
    overflow-wrap: break-word;
  }}
  .page {{
    width: 100%;
    height: 194mm;
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 6.5mm;
    page-break-after: always;
    overflow: hidden;
  }}
  .page:last-child {{ page-break-after: auto; }}
  .col {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
    position: relative;
  }}
  .col-body {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    flex-grow: 1;
    gap: 6px;
  }}
  .col:not(:last-child)::after {{
    content: "";
    position: absolute;
    top: 0;
    right: -3.25mm;
    height: 100%;
    border-right: 1px dashed #E2E8F0;
  }}

  /* 상단 다크네이비 헤더 바 (1월 3일 PDF 동일) */
  .top-bar {{
    background: #1B2A4A;
    color: #FFFFFF;
    padding: 5.5px 11px;
    border-bottom: 2.5px solid #C6922B;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }}
  .top-bar h2 {{ font-size: 10.5pt; font-weight: 700; letter-spacing: -0.02em; }}
  .top-bar span {{ font-size: 7.4pt; color: #CBD5E1; letter-spacing: 0.04em; }}

  /* 섹션 소제목 (왼쪽 네이비/골드 수직 바) */
  .sec-head {{
    font-size: 9pt;
    font-weight: 700;
    color: #1B2A4A;
    border-left: 3.5px solid #1B2A4A;
    padding-left: 6px;
    margin: 7px 0 4px;
  }}
  .sec-head.gold {{ border-left-color: #C6922B; }}

  /* 1단 이야기 카드 */
  .story-card {{
    border: 1px solid #CBD5E1;
    border-radius: 3px;
    padding: 10px 12px;
    margin-bottom: 0;
    background: #FFFFFF;
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }}
  .story-card-navy {{ border-top: 2.5px solid #1B2A4A; }}
  .story-card-gold {{ border-top: 2.5px solid #C6922B; }}
  .story-card-title {{
    font-size: 10.2pt;
    font-weight: 700;
    color: #1B2A4A;
    padding-bottom: 5px;
    margin-bottom: 7px;
    border-bottom: 1px solid #E2E8F0;
  }}
  .story-card p {{ margin-bottom: 5.5px; font-size: 8.8pt; line-height: 1.52; }}
  .indent-sub {{ display: inline-block; padding-left: 8px; color: #475569; font-size: 8.3pt; }}
  .alert-red {{
    margin-top: 7px;
    padding: 6px 9px;
    border-left: 3px solid #B91C1C;
    background: #FEF2F2;
    color: #991B1B;
    font-weight: 700;
    font-size: 8.4pt;
  }}
  .dawn-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px 10px;
    margin-top: 6px;
    padding: 7px 9px;
    background: #F8FAFC;
    border-radius: 3px;
    font-size: 8.5pt;
  }}
  .pastor-closing-row {{
    display: flex;
    gap: 10px;
    align-items: flex-end;
    background: #FFFFFF;
  }}
  .pastor-closing-text {{
    flex: 1;
    background: #FFFFFF;
  }}
  .pastor-closing-text p {{
    font-size: 8.5pt;
    line-height: 1.56;
    color: #334155;
    margin-bottom: 4px;
  }}
  .pastor-closing-text p:last-child {{ margin-bottom: 0; }}
  .pastor-pic-card {{
    width: 96px;
    padding: 5px 5px 4px;
    border: 1px solid #E5D5B5;
    border-top: 2.5px solid #C6922B;
    border-radius: 3px;
    background: #FCF9F2;
    text-align: center;
    flex-shrink: 0;
  }}
  .pastor-pic-card img {{
    width: 84px;
    height: 102px;
    object-fit: cover;
    border: 1px solid #E2E8F0;
    background: #FFFFFF;
    margin: 0 auto 3px;
    display: block;
  }}
  .pastor-pic-card span {{ font-size: 7.7pt; font-weight: 700; color: #1B2A4A; display: block; white-space: nowrap; }}
  .column-body {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    flex-grow: 1;
  }}
  .column-body > p {{ font-size: 8.5pt; line-height: 1.56; margin-bottom: 4px; color: #334155; }}
  .pastor-sign-inline {{
    margin-top: 6px;
    padding-top: 6px;
    border-top: 1px solid #E2E8F0;
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
  }}
  .pastor-sign-inline img {{ width: 42px; height: 50px; object-fit: cover; border: 1px solid #E2E8F0; }}
  .pastor-sign-inline span {{ font-size: 8.2pt; font-weight: 700; color: #1B2A4A; }}

  /* 공통 테이블 (1월 3일 PDF의 깔끔한 수평선 스타일) */
  table {{ width: 100%; border-collapse: collapse; }}
  .t-clean {{ border-top: 1.5px solid #1B2A4A; border-bottom: 1.5px solid #1B2A4A; font-size: 7.8pt; }}
  .t-clean th, .t-clean td {{
    padding: 2.8px 5px;
    border-bottom: 1px solid #E2E8F0;
    vertical-align: middle;
  }}
  .t-clean th {{
    background: #F4F6F9;
    color: #1B2A4A;
    font-weight: 700;
    text-align: center;
    white-space: nowrap;
  }}
  .t-offering {{ flex-grow: 0; }}
  .t-offering th {{ width: 56px; border-right: 1px solid #E2E8F0; font-size: 7.6pt; padding: 3.2px 4px; }}
  .t-offering td {{
    font-size: 7.6pt;
    line-height: 1.4;
    color: #1E293B;
    word-break: keep-all;
    padding: 3.2px 6px;
  }}
  .person-name {{
    display: inline-block;
    white-space: nowrap;
    margin-right: 4px;
  }}
  .person-name:last-child {{ margin-right: 0; }}

  /* 주중/수요 기도회 2열 카드 */
  .pray-2col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
    margin: 1px 0;
  }}
  .pray-box {{
    border: 1px solid #CBD5E1;
    border-top: 2px solid #1B2A4A;
    background: #F8FAFC;
    padding: 6px 8px;
    font-size: 7.7pt;
    text-align: center;
  }}
  .pray-box.gold {{ border-top-color: #C6922B; background: #FCF9F2; }}
  .pray-box h4 {{ font-size: 8.6pt; color: #1B2A4A; margin-bottom: 4px; }}
  .pray-box .left {{ text-align: left; margin-top: 4px; color: #334155; }}

  /* 3단: 표지 및 예배 순서 */
  .cover-logo {{
    text-align: center;
    padding: 2px 0 4px;
  }}
  .cover-logo img {{ height: 42px; margin: 0 auto; object-fit: contain; }}
  .cover-slogan {{
    text-align: center;
    font-size: 8.5pt;
    font-weight: 700;
    color: #9A3412;
    margin-bottom: 4px;
  }}
  .cover-issue {{
    display: flex;
    justify-content: space-between;
    font-size: 8.2pt;
    font-weight: 700;
    color: #1B2A4A;
    border-top: 1.5px solid #1B2A4A;
    border-bottom: 1.5px solid #1B2A4A;
    padding: 3px 4px;
    margin-bottom: 5px;
  }}

  .worship-table {{
    width: 100%;
    border-collapse: collapse;
    border-top: 1.5px solid #1B2A4A;
    border-bottom: 1.5px solid #1B2A4A;
    font-size: 8.2pt;
    flex-grow: 1;
  }}
  .worship-table thead th {{
    background: #1B2A4A;
    color: #FFFFFF;
    padding: 5px 4px;
    text-align: center;
    font-size: 8.8pt;
  }}
  .worship-table thead th small {{
    display: block;
    font-weight: 400;
    font-size: 7.4pt;
    color: #CBD5E1;
  }}
  .worship-table tbody td {{
    padding: 2.8px 5px;
    text-align: center;
    border-bottom: 1px solid #E2E8F0;
    vertical-align: middle;
  }}
  .worship-table tbody td.right-col {{
    border-left: 1px solid #CBD5E1;
    width: 36%;
  }}
  .sermon-cell {{
    background: #FCF9F2;
    padding: 7px 6px !important;
  }}
  .sermon-cell .sub {{ font-size: 7.5pt; color: #475569; margin-bottom: 2px; }}
  .sermon-cell .main {{ font-size: 9.6pt; font-weight: 700; color: #9A3412; line-height: 1.32; }}
  .sermon-cell .note {{ font-size: 7.3pt; color: #64748B; margin-top: 2px; }}

  .stand-note {{
    font-size: 7.4pt;
    color: #B91C1C;
    margin-top: 3px;
  }}
  .quote-line {{
    text-align: center;
    font-size: 8.5pt;
    font-weight: 700;
    color: #1B2A4A;
    padding: 3px 0 4px;
    border-bottom: 1.5px solid #1B2A4A;
    margin-bottom: 4px;
  }}
  .cover-footer {{
    text-align: center;
    font-size: 7.5pt;
    color: #334155;
    line-height: 1.42;
  }}
  .cover-footer .yt-line {{
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-weight: 700;
    color: #1B2A4A;
    margin-top: 2px;
  }}
  .cover-footer .yt-line img {{ height: 11px; }}

  /* PAGE 2 */
  .motto-banner {{
    margin-bottom: 6px;
    border-radius: 4px;
    overflow: hidden;
    border: 1px solid #E2E8F0;
  }}
  .motto-banner img {{ width: 100%; height: 78px; object-fit: cover; display: block; }}
  .motto-fallback {{
    background: #1B2A4A; color: #FDE68A; text-align: center; padding: 12px;
    font-weight: 700; font-size: 11pt; border-radius: 4px; margin-bottom: 8px;
  }}
  .news-wrap {{
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-evenly;
    padding: 2px 0;
  }}
  .news-item {{ margin-bottom: 0; }}
  .news-head {{ display: flex; align-items: center; gap: 6px; font-size: 9pt; color: #1B2A4A; margin-bottom: 2px; }}
  .circ-num {{
    display: inline-flex; width: 15px; height: 15px; border-radius: 50%;
    background: #1B2A4A; color: #FFFFFF; font-size: 7.6pt; font-weight: 700;
    align-items: center; justify-content: center; flex-shrink: 0;
  }}
  .news-body {{ padding-left: 21px; font-size: 8.4pt; color: #334155; line-height: 1.48; }}
  .birthday-bar {{
    margin: 4px 0 6px;
    padding: 7px 10px;
    border: 1px solid #E5D5B5;
    border-left: 3.5px solid #C6922B;
    background: #FCF9F2;
    font-size: 8.5pt;
    color: #1B2A4A;
  }}
  .cal-note {{ font-size: 7.2pt; color: #64748B; margin-bottom: 3px; }}
  .cal-table {{ border-bottom: 1.5px solid #1B2A4A; font-size: 7.9pt; }}
  .cal-table th {{ background: #1B2A4A; color: #FFFFFF; padding: 4.5px; text-align: center; font-size: 8.4pt; }}
  .cal-table td {{ padding: 6px 8px; vertical-align: top; line-height: 1.52; border-right: 1px solid #E2E8F0; }}
  .cal-table td:last-child {{ border-right: none; }}

  /* PAGE 2 - 2단 말씀 메모 */
  .memo-header {{
    text-align: center;
    font-size: 10.2pt;
    font-weight: 700;
    color: #1B2A4A;
    padding: 7px 4px;
    background: #FCF9F2;
    border-top: 1px solid #E5D5B5;
    border-bottom: 1.5px solid #C6922B;
    margin-bottom: 4px;
  }}
  .memo-lines {{ flex-grow: 1; display: flex; flex-direction: column; justify-content: space-between; margin-bottom: 8px; }}
  .memo-line {{ border-bottom: 1px dashed #CBD5E1; flex-grow: 1; }}
  .clean-groups {{
    padding: 6px 8px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    font-size: 7.9pt;
    line-height: 1.5;
    margin-bottom: 5px;
  }}

  /* PAGE 2 - 3단 선교/성경일독/기도/위원 */
  .mission-box {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    padding: 8px 10px;
    font-size: 8.3pt;
    line-height: 1.58;
  }}
  .sat {{ color: #1D4ED8 !important; font-weight: 700; }}
  .sun {{ color: #DC2626 !important; font-weight: 700; }}
  .prayer-box {{
    background: #FCF9F2;
    border: 1px solid #E5D5B5;
    padding: 8px 10px 8px 23px;
    font-size: 8pt;
    line-height: 1.55;
    color: #334155;
  }}
  .prayer-box li {{ margin-bottom: 4px; }}
  .prayer-box li:last-child {{ margin-bottom: 0; }}
  .comm-table {{ border-top: 1.5px solid #1B2A4A; border-bottom: 1.5px solid #1B2A4A; font-size: 7.9pt; text-align: center; }}
  .comm-table th, .comm-table td {{ padding: 4.5px 3px; border-bottom: 1px solid #E2E8F0; text-align: center; }}
  .comm-table th {{ background: #F4F6F9; color: #1B2A4A; font-weight: 700; }}
  .bottom-bar {{
    margin-top: 0;
    background: #1B2A4A;
    color: #FFFFFF;
    text-align: center;
    padding: 7.5px;
    font-size: 8.8pt;
    font-weight: 700;
    border-radius: 3px;
  }}
</style>
</head>
<body>
  <!-- ==================== PAGE 1 ==================== -->
  <div class="page">
    <!-- 1단: 목포평화교회 이야기 -->
    <div class="col">
      <div class="top-bar"><h2>목포평화교회 이야기</h2><span>기쁨 · 나눔 · 회복</span></div>
      <div class="col-body">
        {build_story_column_html(b, assets["pastor"])}
      </div>
    </div>

    <!-- 2단: 주일 헌금 · 교회 안내 -->
    <div class="col">
      <div class="top-bar"><h2>주일 헌금 · 교회 안내</h2><span>OFFERING &amp; INFO</span></div>
      <div class="col-body">
        <table class="t-clean t-offering">
          {offering_rows}
        </table>

        <div>
          <div class="sec-head" style="margin-top:2px;">예배 및 기도회 안내</div>
          <table class="t-clean">
            <tr><th>주 일 예 배</th><td>오전 11시</td><th>유 초 등 부</th><td>주일 오전 11시</td></tr>
            <tr><th>주일찬양예배</th><td>오후 2시20분</td><th>중·고·청년부</th><td>주일 오전 11시</td></tr>
            <tr><th>수요기도회</th><td>오후 7시30분</td><th>특별새벽기도회</th><td>연중 2회</td></tr>
            <tr><th>주중기도회</th><td colspan="3">월–금 새벽 6:00–밤 10:00 (교회본당 &amp; 가정)</td></tr>
          </table>
        </div>

        <div class="pray-2col">
          <div class="pray-box">
            <h4>주중 기도회</h4>
            <div>월–금 새벽 6:00–밤 10:00<br/>본당 / 가정</div>
            <div style="margin-top:4px; color:#64748B; font-size:7.4pt;">편한 시간에 나오셔서<br/>기도하시길 바랍니다.</div>
          </div>
          <div class="pray-box gold">
            <h4>수요 기도합주회</h4>
            <div>저녁 7:30 · 본당</div>
            <div class="left">기도 : {e(b['wedPrayer'])}<br/>말씀 : {e(b['wedWord'])}</div>
          </div>
        </div>

        <div>
          <div class="sec-head gold" style="margin-top:0;">섬기는 사람들</div>
          <table class="t-clean">
            <tr><th>담임목사</th><td><strong>김현성</strong></td><th>명예장로</th><td>장명회</td></tr>
            <tr><th>원로목사</th><td>김신배</td><th>지 휘</th><td>나재철</td></tr>
            <tr><th>시무장로</th><td>나재철 문태인</td><th>반 주</th><td>조은아</td></tr>
            <tr><th>원로장로</th><td colspan="3">염주섭</td></tr>
          </table>
        </div>
      </div>
    </div>

    <!-- 3단: 표지 및 예배 순서 -->
    <div class="col">
      <div class="cover-logo"><img src="{assets['logo']}" alt="목포평화교회" /></div>
      <div class="cover-slogan">우리는 기쁨, 나눔, 회복이 있는 교회입니다.</div>
      <div class="cover-issue">
        <span>({e(b['volume'])})</span>
        <span>{e(b['displayDate'])}</span>
      </div>

      <table class="worship-table">
        <thead>
          <tr>
            <th>주일 예배<small>오전 11시</small></th>
            <th>{e(b['afternoonTitle'])}<small>오후 2시 20분</small></th>
          </tr>
        </thead>
        <tbody>
          <tr><td>사회/환영 <strong>김현성목사</strong></td><td class="right-col">{e(b['afternoonLeader'])}</td></tr>
          <tr><td>찬양팀과 함께</td><td class="right-col" rowspan="4">찬양팀과 함께</td></tr>
          <tr><td>* 살아계신 성령님/참회의 기도</td></tr>
          <tr><td>* 신앙고백 (사도신경)</td></tr>
          <tr><td>* {e(b['kyodok'])}</td></tr>
          <tr><td>{e(b['openHymn'])}</td><td class="right-col" rowspan="3">기도<br/><strong>{e(b['afterPrayer'])}</strong></td></tr>
          <tr><td>기도 &nbsp; <strong>{e(b['prayer'])}</strong></td></tr>
          <tr><td>할렐루야 성가대 찬양</td></tr>
          <tr><td>성경봉독<br/><strong>{e(b['scripture'])}</strong></td><td class="right-col" rowspan="2">{after_mid_html}</td></tr>
          <tr>
            <td class="sermon-cell">
              {f'<div class="sub">{e(b["sermonSub"])}</div>' if b["sermonSub"] else ''}
              <div class="main">{e(b['sermonTitle'])}</div>
              {f'<div class="note">{e(b["sermonNote"])}</div>' if b["sermonNote"] else ''}
            </td>
          </tr>
          <tr><td>{e(b['offeringHymn'])}</td><td class="right-col" rowspan="4">찬양팀과 함께</td></tr>
          <tr><td>치유 &amp; 헌금기도</td></tr>
          <tr><td>환영 &amp; 교회소식</td></tr>
          <tr><td>* {e(b['closeHymn'])}</td></tr>
          <tr><td><strong>* 축 도</strong></td><td class="right-col"><strong>주기도문</strong></td></tr>
        </tbody>
      </table>

      <div class="stand-note">* 표는 일어서서</div>
      <div class="quote-line">“기대하고 예배드리면 기대 이상으로 부어주신다.”</div>
      <div class="cover-footer">
        <strong>기독교대한성결교회 목포평화교회</strong><br/>
        교회창립 1977년 10월 7일<br/>
        주소: 목포시 용당로 17 (산정동) 58744<br/>
        전화: 061) 244-9128, 010-5910-0191<br/>
        <span class="yt-line"><img src="{assets['youtube']}" alt="YouTube" /> : 평매묵</span>
      </div>
    </div>
  </div>

  <!-- ==================== PAGE 2 ==================== -->
  <div class="page">
    <!-- 1단: 목포평화교회 소식 -->
    <div class="col">
      <div class="top-bar"><h2>목포평화교회 소식</h2><span>CHURCH NEWS</span></div>
      {banner_html}
      <div class="news-wrap">{news_html}</div>
      {birthday_html}
      <div>
        <div class="cal-note">* 상황에 따라 일정이 변경될 수 있음을 공지합니다.</div>
        <table class="cal-table">
          <tr><th>12월</th><th>1월</th></tr>
          <tr>
            <td>
              6. 성찬식<br/>
              13. 선교부 헌신예배, 당회<br/>
              20. 월례회, 기관보고 마감<br/>
              20. 예산편성 모임 1차<br/>
              25. 성탄절 예배<br/>
              27. 예산편성 2차, 재정 감사<br/>
              31. 송구영신예배
            </td>
            <td>
              3. 성경 일독 시상<br/>
              3. 사무총회(예정)<br/>
              4–8. 신년특별새벽기도회<br/>
              11–15. 목회설교 기획주간<br/>
              31. 셀예배
            </td>
          </tr>
        </table>
      </div>
    </div>

    <!-- 2단: 주일 말씀 메모 -->
    <div class="col">
      <div class="top-bar"><h2>주일 말씀 메모</h2><span>SERMON NOTES</span></div>
      <div class="memo-header">{e(b['sermonTitle'])}</div>
      <div class="memo-lines">{memo_lines}</div>

      <div class="sec-head gold">여전도회 조편성 및 교회 청소 담당</div>
      <div class="clean-groups">
        1조 : 김미림 김진숙 박경숙<br/>
        2조 : 배금란 고향순 최미숙<br/>
        3조 : 장덕순 김향임 백애순
      </div>
      <table class="t-clean">
        <tr><th>12/5</th><td>여전도회 1조</td><th>1/2</th><td>여전도회 1조</td></tr>
        <tr><th>12</th><td>여전도회 2조</td><th>9</th><td>여전도회 2조</td></tr>
        <tr><th>19</th><td>여전도회 3조</td><th>16</th><td>여전도회 3조</td></tr>
        <tr><th>26</th><td>남전도회</td><th>23</th><td>남전도회</td></tr>
        <tr><th></th><td></td><th>30</th><td>여전도회 1조</td></tr>
      </table>
    </div>

    <!-- 3단: 교회 안내 및 예배 위원 -->
    <div class="col">
      <div class="top-bar"><h2>교회 안내 및 예배 위원</h2><span>MINISTRY &amp; PRAYER</span></div>
      <div class="col-body">
        <div>
          <div class="sec-head" style="margin-top:0;">후원하는 선교지 및 교회 (개인 후원 포함)</div>
          <div class="mission-box">
            1. 유동교회 (지도, 강은택 목사)<br/>
            2. 원주민 선교 (호주, 허유신 선교사)<br/>
            3. 일본 선교
          </div>
        </div>

        <div>
          <div class="sec-head gold" style="margin-top:0;">{e(b['biblePlanTitle'])}</div>
          <table class="t-clean">{bible_rows}</table>
        </div>

        <div>
          <div class="sec-head" style="margin-top:0;">{e(b['prayerTitle'])}</div>
          <ol class="prayer-box">{prayers_html}</ol>
        </div>

        <div>
          <div class="sec-head gold" style="margin-top:0;">{e(comm['month'])} 예배 섬김 위원</div>
          <table class="comm-table">
            <thead><tr><th>구 분</th>{w_headers}</tr></thead>
            <tbody>
              {comm_rows}
              <tr>
                <th>헌금위원</th><td colspan="2">{e(comm['offering_officer'])}</td>
                <th rowspan="2">청 소</th><td colspan="{max(1, len(weeks)-2)}" rowspan="2">토요일</td>
              </tr>
              <tr>
                <th>안내위원</th><td colspan="2">{e(comm['usher'])}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="bottom-bar">작은 일에 충성하는 자에게 큰일을 맡기십니다.</div>
      </div>
    </div>
  </div>
</body>
</html>
"""


def html_to_pdf(browser_path: str, html_str: str, pdf_path: Path) -> None:
    BULLETINS_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html_str)
        temp_html = tf.name
    try:
        cmd = [
            browser_path,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={str(pdf_path)}",
            Path(temp_html).as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
    finally:
        if os.path.exists(temp_html):
            os.remove(temp_html)


def collect_latest_bulletins(today: datetime.date) -> list[dict]:
    """
    D:\\00 평화교회\\03 주보 에서 오늘 날짜 이하(<= today)의 최신 주보 최대 3개를 수집한다.
    - 같은 날짜에 사용자가 직접 만든 PDF 파일('연습' 제외)이 있으면 그 PDF를 그대로 우선 사용한다.
    - PDF가 없고 HWPX만 있는 경우(예: 2026년 주보) HWPX를 1월 3일 포맷 PDF로 변환한다.
    """
    by_date: dict[str, dict] = {}

    for p in SOURCE_DIR.rglob("*"):
        if not p.is_file():
            continue
        ext = p.suffix.lower()
        if ext not in (".pdf", ".hwpx"):
            continue
        if ext == ".pdf" and "연습" in p.name:
            continue
        m = DATE_RE.search(p.name)
        if not m:
            continue
        date_str = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        try:
            dt = datetime.date.fromisoformat(date_str)
        except ValueError:
            continue
        if dt > today:
            continue

        slot = by_date.setdefault(date_str, {"date": date_str, "pdf": None, "hwpx": None})
        key = "pdf" if ext == ".pdf" else "hwpx"
        if slot[key] is None or p.stat().st_mtime > slot[key].stat().st_mtime:
            slot[key] = p

    sorted_items = sorted(by_date.values(), key=lambda x: x["date"], reverse=True)
    return sorted_items[:MAX_BULLETINS]


def classify_news_category(title: str, body: str) -> str:
    text = f"{title} {body}"
    if any(k in text for k in ("기도회", "새벽", "기도합주", "송구영신")):
        return "기도회"
    if any(k in text for k in ("시상", "생일", "축하", "헌신예배", "성탄", "신년예배", "행사", "수련회")):
        return "행사"
    return "공지"


def build_news_from_latest_bulletin(latest: dict) -> list[dict]:
    news_entries = []
    date_str = latest["date"]
    display_date = latest["displayDate"]

    for idx, item in enumerate(latest.get("newsItems", []), start=1):
        title = item.get("title", "").strip()
        body = item.get("body", "").strip()
        if not title or "헌금" in title or "헌금" in body:
            continue
        category = classify_news_category(title, body)
        summary = body if len(body) <= 95 else body[:92].rstrip() + "..."
        news_entries.append({
            "id": f"news-{date_str}-{idx:02d}",
            "category": category,
            "title": title,
            "date": date_str,
            "period": f"{display_date} 주보 기준",
            "location": "목포평화교회",
            "summary": summary,
            "content": f"{body}\n\n※ {display_date} 주보({latest['volume']}) 교회 소식 안내입니다."
        })

    if latest.get("birthday"):
        bday = latest["birthday"].strip()
        news_entries.append({
            "id": f"news-{date_str}-bday",
            "category": "행사",
            "title": f"생일 축하합니다 ({bday})",
            "date": date_str,
            "period": f"{display_date} 주보",
            "location": "목포평화교회",
            "summary": f"{bday} 성도님의 생일을 온 교회가 함께 축하하고 축복합니다.",
            "content": f"이번 주 생일을 맞이하신 {bday} 성도님을 주님의 이름으로 진심으로 축하하고 축복합니다.\n하나님의 크신 은혜와 평강이 가정 위에 늘 충만하시기를 기도합니다."
        })
    return news_entries


def main() -> None:
    today = datetime.date.today()
    browser = find_browser()
    targets = collect_latest_bulletins(today)
    if not targets:
        print("반영할 주보(.pdf / .hwpx) 파일을 찾지 못했습니다.")
        return

    assets = {
        "logo": img_to_data_uri(ASSETS_DIR / "image1.PNG"),
        "youtube": img_to_data_uri(ASSETS_DIR / "image2.PNG"),
        "pastor": img_to_data_uri(ASSETS_DIR / "image3.JPG"),
        "motto": img_to_data_uri(ASSETS_DIR / "motto2027.png"),
    }

    json_entries = []
    valid_pdf_names = set()
    latest_parsed = None

    for idx, item in enumerate(targets):
        date_str = item["date"]
        src_pdf: Path | None = item["pdf"]
        src_hwpx: Path | None = item["hwpx"]
        pdf_path = BULLETINS_DIR / f"{date_str}.pdf"
        BULLETINS_DIR.mkdir(parents=True, exist_ok=True)

        if src_hwpx is not None:
            parsed = parse_bulletin(src_hwpx, date_str)
        else:
            dt = datetime.date.fromisoformat(date_str)
            vol_m = re.search(r"통권\s*(\d+)\s*권\s*제\s*(\d+)\s*호", src_pdf.name if src_pdf else "")
            volume = f"통권 {vol_m.group(1)}권 제{vol_m.group(2)}호" if vol_m else f"통권 {dt.year - 1977}권"
            parsed = {
                "id": f"bulletin-{date_str}",
                "date": date_str,
                "displayDate": f"{dt.year}년 {dt.month}월 {dt.day}일",
                "volume": volume,
                "title": "주일예배 주보",
                "sermonTitle": "주일예배 말씀",
                "scripture": "주보 참조",
                "preacher": "김현성 담임목사",
                "newsItems": [],
                "birthday": "",
                "pdfUrl": f"bulletins/{date_str}.pdf",
            }

        if idx == 0:
            latest_parsed = parsed

        # 1월 3일 주보부터 사용자가 직접 만든 PDF가 폴더에 있으면 그대로 복사
        if src_pdf is not None:
            shutil.copy2(src_pdf, pdf_path)
            mode = "원본 PDF 직접 사용"
        else:
            html_str = render_bulletin_html(parsed, assets)
            html_to_pdf(browser, html_str, pdf_path)
            mode = "HWPX → 1월3일 포맷 PDF 변환"

        valid_pdf_names.add(pdf_path.name)
        json_entries.append({
            "id": parsed["id"],
            "date": parsed["date"],
            "displayDate": parsed["displayDate"],
            "volume": parsed["volume"],
            "title": parsed["title"],
            "sermonTitle": parsed["sermonTitle"],
            "scripture": parsed["scripture"],
            "preacher": parsed["preacher"],
            "pdfUrl": parsed["pdfUrl"],
            "isLatest": idx == 0,
        })
        print(f"[완료] {date_str} ({parsed['volume']}) [{mode}] -> {pdf_path.name}")

    for old_pdf in BULLETINS_DIR.glob("*.pdf"):
        if old_pdf.name not in valid_pdf_names:
            old_pdf.unlink()

    DATA_FILE.write_text(json.dumps(json_entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[완료] {DATA_FILE} 업데이트 ({len(json_entries)}건)")

    if latest_parsed:
        news_entries = build_news_from_latest_bulletin(latest_parsed)
        if news_entries:
            NEWS_FILE.write_text(json.dumps(news_entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[완료] {NEWS_FILE} 자동 동기화 ({len(news_entries)}건)")


if __name__ == "__main__":
    main()
