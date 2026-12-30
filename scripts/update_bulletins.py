# -*- coding: utf-8 -*-
"""
목포평화교회 주보 자동 변환 및 홈페이지 반영 스크립트
- 원본 폴더: D:\\00 평화교회\\03 주보 (하위 폴더 포함 .hwpx 파일 자동 탐색)
- 오늘 날짜 이하(<= today)의 최신 주보 최대 3개를 선별
- 헌금 명단 및 온라인 헌금 안내는 개인정보 보호를 위해 자동 제외
- 2페이지 A4 가로 3단 주보 PDF 생성 (Microsoft Edge Headless 사용)
- data/bulletin.json 자동 업데이트
"""

import datetime
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

SOURCE_DIR = Path(r"D:\00 평화교회\03 주보")
SITE_DIR = Path(r"d:\목포평화교회 홈페이지")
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


def extract_hwpx_lines(hwpx_path: Path) -> list[str]:
    """HWPX 파일에서 텍스트를 추출하되 주일 헌금 명단 구간은 완전히 제외한다."""
    with zipfile.ZipFile(hwpx_path, "r") as z:
        xml_bytes = z.read("Contents/section0.xml")
    root = ET.fromstring(xml_bytes)

    raw_lines = []
    for elem in root.iter():
        if elem.tag.endswith("}t") and elem.text:
            t = elem.text.strip()
            if t:
                raw_lines.append(t)

    filtered = []
    skip_offering = False
    for t in raw_lines:
        if "주일 헌금" in t or t in ("십 일 조", "십일조"):
            skip_offering = True
            continue
        if "예배 및 기도회 안내" in t:
            skip_offering = False
        if not skip_offering:
            filtered.append(t)
    return filtered


def parse_bulletin(hwpx_path: Path, date_str: str) -> dict:
    """HWPX 텍스트 라인에서 주보 항목을 구조화한다."""
    lines = extract_hwpx_lines(hwpx_path)
    full_text = "\n".join(lines)

    # 날짜 포맷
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

    # 교독문 / 찬송 / 기도 / 성경봉독 / 설교 제목
    def find_after(keyword: str, default: str = "") -> str:
        for i, line in enumerate(lines):
            if keyword in line:
                cleaned = line.replace(keyword, "").strip(" :")
                if cleaned:
                    return cleaned
                if i + 1 < len(lines):
                    return lines[i + 1].strip()
        return default

    kyodok = next((l for l in lines if "교독문" in l), "교독문")
    kyodok = kyodok.lstrip("* ").strip()

    hymns = [l for l in lines if re.search(r"찬송\s*\d+\s*장", l) and "헌금" not in l]
    open_hymn = hymns[0].lstrip("* ").strip() if len(hymns) >= 1 else "찬송"
    close_hymn = hymns[-1].lstrip("* ").strip() if len(hymns) >= 2 else "찬송"

    prayer = ""
    for i, l in enumerate(lines):
        if l.startswith("기도") and ("장로" in l or (i + 1 < len(lines) and "장로" in lines[i + 1])):
            prayer = l.replace("기도", "").strip(" :") or lines[i + 1].strip()
            break
    if not prayer:
        prayer = "장로"

    # 성경봉독 및 설교 제목 추출
    scripture_parts = []
    sermon_parts = []
    after_prayer = ""
    after_meditation = ""

    for i, l in enumerate(lines):
        if l == "성경봉독":
            j = i + 1
            while j < len(lines) and lines[j] not in ("기도", "송년 예배 설교", "헌금 찬송", "설교") and "헌금 찬송" not in lines[j]:
                cand = lines[j]
                if cand == "기도":
                    break
                # 성경 구절 패턴 감지
                if re.search(r"\d+:\d+", cand):
                    scripture_parts.append(cand)
                else:
                    break
                j += 1
            # 오후 기도자
            if j < len(lines) and lines[j] == "기도" and j + 1 < len(lines):
                after_prayer = lines[j + 1]
                j += 2
            # 설교 제목 수집
            while j < len(lines):
                cand = lines[j]
                if "헌금 찬송" in cand or "치유 &" in cand or "3분 묵상" in cand or "셀안부" in cand or "주기도문" in cand:
                    if "3분 묵상" in cand and j + 1 < len(lines):
                        after_meditation = f"3분 묵상 ({lines[j + 1]})"
                    elif "셀안부" in cand:
                        after_meditation = cand
                    break
                if cand not in ("송년 예배 설교", "주일 예배 설교", "(26년 동영상 상영)"):
                    sermon_parts.append(cand)
                j += 1
            break

    scripture = " / ".join(scripture_parts) if scripture_parts else "주일 본문"
    sermon_title = " ".join(sermon_parts).strip()
    sermon_title = re.sub(r"\s+", " ", sermon_title)
    if not sermon_title:
        sermon_title = "주일예배 말씀"

    # 수요 기도합주회
    wed_prayer = ""
    wed_word = ""
    for l in lines:
        if l.startswith("기도 :") and len(l) > 5:
            wed_prayer = l.replace("기도 :", "").strip()
        if l.startswith("말씀 :") and len(l) > 5:
            wed_word = l.replace("말씀 :", "").strip()

    # 성경일독 주간 계획
    bible_plan = {}
    for i, l in enumerate(lines):
        if "성경일독 주간 계획" in l:
            for k in range(i + 1, min(i + 18, len(lines) - 1)):
                if lines[k] in ("월", "화", "수", "목", "금", "토", "일"):
                    bible_plan[lines[k]] = lines[k + 1]
            break

    # 중보기도 제목
    prayers = []
    for i, l in enumerate(lines):
        if "중보기도 제목" in l:
            j = i + 1
            while j < len(lines) and "예배 섬김 위원" not in lines[j] and not re.match(r"^\d+월$", lines[j]):
                if re.match(r"^\d+\.$", lines[j]) and j + 1 < len(lines):
                    prayers.append(lines[j + 1])
                    j += 2
                else:
                    j += 1
            break

    # 목회 이야기 / 칼럼 (작은 일에 충성하는 자에게... 이후 ~ 표어 이전)
    story_lines = []
    start_idx = None
    for i, l in enumerate(lines):
        if "작은 일에 충성하는" in l:
            start_idx = i + 1
            break
    if start_idx is not None:
        for l in lines[start_idx:]:
            if "목포평화교회 표어" in l or re.match(r"^1\.$", l):
                break
            story_lines.append(l)

    # 교회 소식 (1. ~ * 상황에 따라 일정이 변경될 수 있음을 공지합니다.)
    news_items = []
    birthday = ""
    news_start = None
    for i, l in enumerate(lines):
        if "목포평화교회 표어" in l:
            news_start = i + 1
            break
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
                body_text = " ".join(body_parts)
                # 헌금 관련 안내 문구가 있으면 개인정보/헌금 제외 원칙에 따라 건너뜀
                if "목적헌금" not in body_text and "헌금에 함께" not in body_text:
                    news_items.append({"num": num, "title": title, "body": body_text})
                j = k
                continue
            j += 1

    # 주보 제목 라벨
    if dt.month == 12 and dt.day >= 26:
        bulletin_title = f"{dt.year}년 송년주일예배 주보"
    elif dt.month == 12 and 19 <= dt.day <= 25:
        bulletin_title = "성탄감사·대림절 주일예배 주보"
    else:
        bulletin_title = "주일예배 주보"

    return {
        "id": f"bulletin-{date_str}",
        "date": date_str,
        "displayDate": display_date,
        "volume": volume,
        "title": bulletin_title,
        "sermonTitle": sermon_title,
        "scripture": scripture,
        "preacher": "김현성 담임목사",
        "kyodok": kyodok,
        "openHymn": open_hymn,
        "closeHymn": close_hymn,
        "prayer": prayer,
        "afterPrayer": after_prayer or "담당 권사",
        "afterMeditation": after_meditation or "찬양과 말씀 나눔",
        "wedPrayer": wed_prayer,
        "wedWord": wed_word,
        "storyLines": story_lines[:18],
        "newsItems": news_items[:6],
        "birthday": birthday,
        "biblePlan": bible_plan,
        "prayers": prayers[:5],
        "pdfUrl": f"bulletins/{date_str}.pdf",
    }


def render_bulletin_html(b: dict) -> str:
    """참조 PDF(2페이지 A4 가로 3단 레이아웃) 스타일의 HTML을 생성한다. (헌금 명단 제외)"""
    e = html.escape

    story_html = "".join(
        f"<p>{e(line)}</p>" for line in b["storyLines"]
    ) or "<p>기쁨·나눔·회복이 있는 목포평화교회입니다.</p>"

    news_html = "".join(
        f"""
        <div class="news-row">
          <div class="news-head"><span class="num-dot">{e(item['num'])}</span><strong>{e(item['title'])}</strong></div>
          <p class="news-desc">{e(item['body'])}</p>
        </div>
        """
        for item in b["newsItems"]
    )

    birthday_html = (
        f'<div class="birthday-box">● 생일 축하합니다 : <strong>{e(b["birthday"])}</strong></div>'
        if b["birthday"]
        else ""
    )

    days_left = ["월", "화", "수"]
    days_right = ["목", "금", "토", "일"]
    plan = b["biblePlan"]
    bible_rows = ""
    for idx in range(4):
        l_day = days_left[idx] if idx < len(days_left) else ""
        l_val = plan.get(l_day, "") if l_day else ""
        r_day = days_right[idx]
        r_val = plan.get(r_day, "")
        bible_rows += f"<tr><th>{l_day}</th><td>{e(l_val)}</td><th>{r_day}</th><td>{e(r_val)}</td></tr>"

    prayers_html = "".join(
        f"<li>{e(p)}</li>" for p in b["prayers"]
    ) or "<li>교회와 가정, 다음 세대의 부흥과 평안을 위해 기도합니다.</li>"

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<style>
  @page {{
    size: A4 landscape;
    margin: 9mm;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif;
    color: #1F2937;
    font-size: 9.2pt;
    line-height: 1.48;
    background: #FFFFFF;
  }}
  .page {{
    width: 100%;
    height: 190mm;
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 7mm;
    page-break-after: always;
  }}
  .page:last-child {{ page-break-after: auto; }}
  .col {{
    display: flex;
    flex-direction: column;
    border-right: 1px dashed #CBD5E1;
    padding-right: 6mm;
  }}
  .col:last-child {{ border-right: none; padding-right: 0; }}
  .bar {{
    background: #102A43;
    color: #FFFFFF;
    padding: 6px 10px;
    border-radius: 4px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
  }}
  .bar h2 {{ font-size: 10.5pt; font-weight: 700; }}
  .bar span {{ font-size: 7.5pt; color: #FDE68A; letter-spacing: 0.05em; }}
  .section-box {{
    border: 1px solid #D9E2EC;
    border-radius: 5px;
    padding: 8px 10px;
    margin-bottom: 9px;
    background: #FBFDFE;
  }}
  .section-title {{
    font-size: 9pt;
    font-weight: 700;
    color: #102A43;
    border-left: 3px solid #C6922B;
    padding-left: 6px;
    margin-bottom: 6px;
  }}
  .story p {{ margin-bottom: 5px; font-size: 8.6pt; color: #334155; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 8.2pt; }}
  th, td {{ border: 1px solid #DCE4EC; padding: 4px 6px; text-align: left; }}
  th {{ background: #F0F4F8; color: #102A43; font-weight: 700; text-align: center; }}
  .brand-head {{
    text-align: center;
    padding-bottom: 8px;
    border-bottom: 2px solid #102A43;
    margin-bottom: 8px;
  }}
  .brand-head .sub {{ font-size: 8pt; color: #C6922B; font-weight: 700; }}
  .brand-head h1 {{ font-size: 16pt; color: #102A43; letter-spacing: -0.02em; margin: 2px 0; }}
  .brand-head .en {{ font-size: 7.5pt; color: #64748B; }}
  .issue-row {{
    display: flex;
    justify-content: space-between;
    font-size: 8.5pt;
    font-weight: 700;
    color: #102A43;
    background: #FEF9E7;
    border: 1px solid #F3D98B;
    padding: 4px 8px;
    border-radius: 4px;
    margin-bottom: 8px;
  }}
  .worship-grid {{
    display: grid;
    grid-template-columns: 1.35fr 0.85fr;
    border: 1px solid #102A43;
    border-radius: 4px;
    overflow: hidden;
    flex-grow: 1;
    margin-bottom: 8px;
  }}
  .wg-head {{
    background: #102A43;
    color: #FFFFFF;
    text-align: center;
    padding: 5px;
    font-size: 8.8pt;
    font-weight: 700;
  }}
  .wg-head small {{ display: block; font-size: 7.4pt; font-weight: 400; color: #FDE68A; }}
  .wg-body {{ padding: 6px 8px; font-size: 8.2pt; border-right: 1px solid #CBD5E1; }}
  .wg-body:last-child {{ border-right: none; }}
  .wg-item {{ padding: 3px 0; border-bottom: 1px dotted #E2E8F0; text-align: center; }}
  .wg-item:last-child {{ border-bottom: none; }}
  .sermon-highlight {{
    margin: 5px 0;
    padding: 6px;
    background: #FFFBEB;
    border: 1px solid #F3D98B;
    border-radius: 4px;
    text-align: center;
  }}
  .sermon-highlight .sc {{ font-size: 7.8pt; color: #64748B; }}
  .sermon-highlight .st {{ font-size: 9.5pt; font-weight: 700; color: #991B1B; margin-top: 2px; }}
  .foot-card {{
    background: #F8FAFC;
    border-top: 2px solid #102A43;
    padding: 6px 8px;
    font-size: 7.8pt;
    text-align: center;
    color: #334155;
  }}
  .foot-card strong {{ color: #102A43; }}
  .motto-box {{
    background: linear-gradient(135deg, #102A43, #1E3A5F);
    color: #FFFFFF;
    padding: 12px 10px;
    border-radius: 6px;
    text-align: center;
    margin-bottom: 10px;
  }}
  .motto-box .yr {{ font-size: 7.8pt; color: #FDE68A; font-weight: 700; }}
  .motto-box .tx {{ font-size: 13pt; font-weight: 700; margin: 4px 0; }}
  .motto-box .sm {{ font-size: 7.6pt; color: #E2E8F0; }}
  .news-row {{ margin-bottom: 8px; }}
  .news-head {{ display: flex; align-items: center; gap: 5px; margin-bottom: 2px; font-size: 8.8pt; color: #102A43; }}
  .num-dot {{
    display: inline-flex; width: 15px; height: 15px; border-radius: 50%;
    background: #102A43; color: #FFFFFF; font-size: 7.5pt; align-items: center; justify-content: center;
  }}
  .news-desc {{ font-size: 8.2pt; color: #334155; padding-left: 20px; }}
  .birthday-box {{
    margin-top: 6px;
    padding: 6px 8px;
    background: #FEF9E7;
    border: 1px solid #F3D98B;
    border-radius: 4px;
    font-size: 8.4pt;
  }}
  .memo-area {{
    flex-grow: 1;
    border: 1px solid #D9E2EC;
    border-radius: 5px;
    padding: 10px;
    margin-bottom: 10px;
    background: repeating-linear-gradient(#FFFFFF, #FFFFFF 22px, #E2E8F0 23px);
  }}
  .memo-title {{
    background: #FFFFFF;
    text-align: center;
    font-size: 10.5pt;
    font-weight: 700;
    color: #102A43;
    padding: 4px 0 8px;
    border-bottom: 1.5px solid #102A43;
    margin-bottom: 10px;
  }}
  .prayer-list {{ padding-left: 16px; font-size: 8.2pt; color: #334155; }}
  .prayer-list li {{ margin-bottom: 4px; }}
  .bottom-quote {{
    margin-top: auto;
    background: #102A43;
    color: #FFFFFF;
    text-align: center;
    padding: 7px;
    border-radius: 4px;
    font-size: 8.4pt;
    font-weight: 700;
  }}
</style>
</head>
<body>
  <!-- PAGE 1 -->
  <div class="page">
    <!-- 1단: 목포평화교회 이야기 -->
    <div class="col">
      <div class="bar"><h2>목포평화교회 이야기</h2><span>기쁨 · 나눔 · 회복</span></div>
      <div class="section-box story" style="flex-grow:1;">
        {story_html}
      </div>
      <div class="foot-card">
        <strong>“기대하고 예배드리면 기대 이상으로 부어주신다.”</strong>
      </div>
    </div>

    <!-- 2단: 교회 비전 · 예배 안내 · 섬기는 사람들 (헌금 명단 제외) -->
    <div class="col">
      <div class="bar"><h2>예배 및 교회 안내</h2><span>WORSHIP &amp; INFO</span></div>

      <div class="motto-box">
        <div class="yr">2027년 목포평화교회 표어</div>
        <div class="tx">성령충만! 은혜충만!</div>
        <div class="sm">① 말씀과 기도로 채우는 영성 · ② 성령의 열매를 맺는 인격 · ③ 권능으로 증인되는 사명</div>
      </div>

      <div class="section-box">
        <div class="section-title">예배 및 기도회 안내</div>
        <table>
          <tr><th>주일예배</th><td>오전 11:00</td><th>유초등부</th><td>주일 오전 11:00</td></tr>
          <tr><th>주일찬양예배</th><td>오후 2:20</td><th>중·고·청년부</th><td>주일 오전 11:00</td></tr>
          <tr><th>수요기도회</th><td>오후 7:30</td><th>특별새벽기도회</th><td>연중 2회</td></tr>
          <tr><th>주중기도회</th><td colspan="3">월~금 새벽 6:00 ~ 밤 10:00 (본당 및 가정)</td></tr>
        </table>
      </div>

      <div class="section-box">
        <div class="section-title">수요 기도합주회</div>
        <table>
          <tr><th>시간</th><td>수요일 저녁 7:30 (본당)</td></tr>
          <tr><th>기도</th><td>{e(b['wedPrayer'] or '담당자')}</td></tr>
          <tr><th>말씀</th><td>{e(b['wedWord'] or '김현성 담임목사')}</td></tr>
        </table>
      </div>

      <div class="section-box" style="margin-bottom:0;">
        <div class="section-title">섬기는 사람들</div>
        <table>
          <tr><th>담임목사</th><td>김현성</td><th>명예장로</th><td>장명회</td></tr>
          <tr><th>원로목사</th><td>김신배</td><th>지 휘</th><td>나재철</td></tr>
          <tr><th>시무장로</th><td>나재철 문태인</td><th>반 주</th><td>조은아</td></tr>
          <tr><th>원로장로</th><td colspan="3">염주섭</td></tr>
        </table>
      </div>
    </div>

    <!-- 3단: 표지 및 주일 예배 순서 -->
    <div class="col">
      <div class="brand-head">
        <div class="sub">기쁨·나눔·회복이 있는</div>
        <h1>목포평화교회</h1>
        <div class="en">기독교대한성결교회 · Mokpo Pyunghwa Church</div>
      </div>

      <div class="issue-row">
        <span>({e(b['volume'])})</span>
        <span>{e(b['displayDate'])}</span>
      </div>

      <div class="worship-grid">
        <div class="wg-head">주일 예배<small>오전 11시</small></div>
        <div class="wg-head" style="border-left:1px solid #334E68;">찬양 기도회<small>오후 2시 20분</small></div>

        <div class="wg-body">
          <div class="wg-item">사회/환영 · 김현성 목사</div>
          <div class="wg-item">찬양팀과 함께</div>
          <div class="wg-item">* 살아계신 성령님 / 참회의 기도</div>
          <div class="wg-item">* 신앙고백 (사도신경)</div>
          <div class="wg-item">* {e(b['kyodok'])}</div>
          <div class="wg-item">{e(b['openHymn'])}</div>
          <div class="wg-item">기도 · <strong>{e(b['prayer'])}</strong></div>
          <div class="wg-item">할렐루야 성가대 찬양</div>
          <div class="sermon-highlight">
            <div class="sc">성경봉독: {e(b['scripture'])}</div>
            <div class="st">{e(b['sermonTitle'])}</div>
          </div>
          <div class="wg-item">치유 &amp; 기도</div>
          <div class="wg-item">환영 &amp; 교회소식</div>
          <div class="wg-item">* {e(b['closeHymn'])}</div>
          <div class="wg-item">* 축도</div>
        </div>

        <div class="wg-body" style="display:flex; flex-direction:column; justify-content:space-around;">
          <div class="wg-item">인도 · 김현성 목사</div>
          <div class="wg-item">찬양팀과 함께</div>
          <div class="wg-item">기도<br/><strong>{e(b['afterPrayer'])}</strong></div>
          <div class="wg-item">{e(b['afterMeditation'])}</div>
          <div class="wg-item">찬양과 합심기도</div>
          <div class="wg-item">주기도문</div>
        </div>
      </div>

      <div class="foot-card">
        <strong>기독교대한성결교회 목포평화교회</strong> (1977년 10월 7일 창립)<br/>
        전남 목포시 용당로 17 (산정동) 58744 · ☎ 061-244-9128 / 010-5910-0191<br/>
        유튜브 채널 : <strong>평매묵 (평화매일묵상)</strong>
      </div>
    </div>
  </div>

  <!-- PAGE 2 -->
  <div class="page">
    <!-- 1단: 목포평화교회 소식 -->
    <div class="col">
      <div class="bar"><h2>목포평화교회 소식</h2><span>CHURCH NEWS</span></div>
      <div class="section-box" style="flex-grow:1;">
        {news_html}
        {birthday_html}
      </div>
    </div>

    <!-- 2단: 주일 말씀 메모 -->
    <div class="col">
      <div class="bar"><h2>주일 말씀 메모</h2><span>SERMON NOTES</span></div>
      <div class="memo-area">
        <div class="memo-title">{e(b['sermonTitle'])}</div>
      </div>
      <div class="section-box" style="margin-bottom:0;">
        <div class="section-title">여전도회 조편성 및 교회 청소</div>
        <table>
          <tr><th>1조</th><td>김미림 · 김진숙 · 박경숙</td></tr>
          <tr><th>2조</th><td>배금란 · 고향순 · 최미숙</td></tr>
          <tr><th>3조</th><td>장덕순 · 김향임 · 백애순</td></tr>
        </table>
      </div>
    </div>

    <!-- 3단: 선교지 · 성경일독 · 중보기도 -->
    <div class="col">
      <div class="bar"><h2>교회 안내 및 기도</h2><span>MINISTRY &amp; PRAYER</span></div>

      <div class="section-box">
        <div class="section-title">후원하는 선교지 및 교회</div>
        <ol class="prayer-list">
          <li>유동교회 (국내 선교)</li>
          <li>호주 원주민 선교 (허유신 선교사)</li>
          <li>일본 선교</li>
        </ol>
      </div>

      <div class="section-box">
        <div class="section-title">성경일독 주간 계획</div>
        <table>{bible_rows}</table>
      </div>

      <div class="section-box" style="flex-grow:1;">
        <div class="section-title">중보기도 제목</div>
        <ol class="prayer-list">{prayers_html}</ol>
      </div>

      <div class="bottom-quote">작은 일에 충성하는 자에게 큰일을 맡기십니다.</div>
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


def collect_latest_hwpx(today: datetime.date) -> list[tuple[str, Path]]:
    by_date: dict[str, Path] = {}
    for p in SOURCE_DIR.rglob("*.hwpx"):
        m = DATE_RE.search(p.name)
        if not m:
            continue
        date_str = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        try:
            dt = datetime.date.fromisoformat(date_str)
        except ValueError:
            continue
        # 미래 날짜(아직 배포 전 주보)는 제외
        if dt > today:
            continue
        # 같은 날짜 파일이 여러 개 있으면 더 최근에 수정된 파일 선택
        if date_str not in by_date or p.stat().st_mtime > by_date[date_str].stat().st_mtime:
            by_date[date_str] = p

    sorted_items = sorted(by_date.items(), key=lambda x: x[0], reverse=True)
    return sorted_items[:MAX_BULLETINS]


def classify_news_category(title: str, body: str) -> str:
    text = f"{title} {body}"
    if any(k in text for k in ("기도회", "새벽", "기도합주", "송구영신")):
        return "기도회"
    if any(k in text for k in ("시상", "생일", "축하", "헌신예배", "성탄", "신년예배", "행사", "수련회")):
        return "행사"
    return "공지"


def build_news_from_latest_bulletin(latest: dict) -> list[dict]:
    """최신 주보의 교회 소식 항목을 홈페이지 data/news.json 형식으로 변환한다. (헌금 관련 제외)"""
    news_entries = []
    date_str = latest["date"]
    display_date = latest["displayDate"]

    for idx, item in enumerate(latest.get("newsItems", []), start=1):
        title = item.get("title", "").strip()
        body = item.get("body", "").strip()
        if not title:
            continue
        # 헌금 관련 문구가 포함된 경우 제외
        if "헌금" in title or "헌금" in body:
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

    # 생일 축하가 있으면 따뜻한 행사 소식으로 추가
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
    targets = collect_latest_hwpx(today)
    if not targets:
        print("변환할 주보(.hwpx) 파일을 찾지 못했습니다.")
        return

    json_entries = []
    valid_pdf_names = set()
    latest_parsed = None

    for idx, (date_str, hwpx_path) in enumerate(targets):
        parsed = parse_bulletin(hwpx_path, date_str)
        if idx == 0:
            latest_parsed = parsed
        pdf_path = BULLETINS_DIR / f"{date_str}.pdf"
        html_str = render_bulletin_html(parsed)
        html_to_pdf(browser, html_str, pdf_path)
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
        print(f"[완료] {date_str} ({parsed['volume']}) - {parsed['sermonTitle']} -> {pdf_path.name}")

    # 2027-01-03 같은 임시/미래 샘플 PDF 제거
    for old_pdf in BULLETINS_DIR.glob("*.pdf"):
        if old_pdf.name not in valid_pdf_names:
            old_pdf.unlink()
            print(f"[정리] 미사용 주보 PDF 제거: {old_pdf.name}")

    DATA_FILE.write_text(json.dumps(json_entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[완료] {DATA_FILE} 업데이트 ({len(json_entries)}건)")

    # 최신 주보 기준으로 교회 소식 게시판(data/news.json) 자동 동기화
    if latest_parsed:
        news_entries = build_news_from_latest_bulletin(latest_parsed)
        if news_entries:
            NEWS_FILE.write_text(json.dumps(news_entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[완료] {NEWS_FILE} 자동 동기화 ({len(news_entries)}건)")


if __name__ == "__main__":
    main()
