# -*- coding: utf-8 -*-
"""
목포평화교회 연도별 사진 앨범 자동 선별·최적화 스크립트
- 연도별 영상용 폴더 및 주보/연말영상에서 확인된 정확한 행사명으로 분류
- 연사(중복 컷)를 피하기 위해 각 행사 내에서 균등 간격으로 대표 사진 추출
- 모바일 쾌속 로딩을 위해 최대 960px, JPEG quality=78 로 최적화
"""

import json
import shutil
import sys
from pathlib import Path
from PIL import Image, ImageOps

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(r"D:\00 평화교회\04 평화 행사 사진 동영상")
OUT_ROOT = Path(r"d:\목포평화교회 홈페이지\images\gallery")
DATA_FILE = Path(r"d:\목포평화교회 홈페이지\data\gallery.json")


def evenly_pick(paths: list[Path], count: int) -> list[Path]:
    paths = [p for p in paths if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png") and "ChatGPT" not in p.name]
    if not paths or count <= 0:
        return []
    if len(paths) <= count:
        return paths
    step = (len(paths) - 1) / float(count - 1) if count > 1 else 0
    return [paths[round(i * step)] for i in range(count)]


def collect_by_prefix(folder: Path, prefix: str) -> list[Path]:
    if not folder.exists():
        return []
    return sorted([p for p in folder.iterdir() if p.is_file() and p.name.startswith(prefix) and p.suffix.lower() in (".jpg", ".jpeg", ".png")])


def collect_all_images(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted([p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png") and "ChatGPT" not in p.name])


def main() -> None:
    if OUT_ROOT.exists():
        shutil.rmtree(OUT_ROOT)
    OUT_ROOT.mkdir(parents=True, exist_ok=True)

    f2026 = BASE / "2026. 전체 사진 및 영상 - 복사본"
    f2025 = BASE / "2025년도 사진" / "영상용 사진"
    f2024 = BASE / "2024. 창립 47주년 영상 사진"
    f2023 = BASE / "2023년도 사진"
    f2019 = BASE / "00 평화교회 사진 모음" / "2019년 송년예배 영상"

    # (year, date_label, event_title, caption, source_files_list, pick_count, extra_rot)
    plan = [
        # ================= 2026년 (30장, 연말영상 및 주보 기준 100% 검증) =================
        ("2026", "2026.12.20", "크리스마스 찬양 셀별 연습", "성탄의 기쁨을 담아 한마음으로 연습하는 평화 가족들입니다.", collect_by_prefix(f2026, "20261220"), 2, 0),
        ("2026", "2026.12.13", "선교부 헌신예배 및 특송", "복음의 사명을 되새기며 드린 선교부 헌신예배와 특송입니다.", collect_by_prefix(f2026, "20261213"), 4, 0),
        ("2026", "2026.11.29", "11월 셀예배", "말씀과 기도로 하나 되어 은혜를 나눈 11월 셀예배입니다.", collect_by_prefix(f2026, "20261129"), 2, 0),
        ("2026", "2026.11.22", "임직자 특송 및 주일예배", "교회를 섬기는 임직자분들이 하나님께 올려드린 특송입니다.", collect_by_prefix(f2026, "20261122"), 3, 0),
        ("2026", "2026.06.14", "임직자 헌신예배", "헌신과 사명을 다짐하며 드린 임직자 헌신예배와 특송입니다.", collect_by_prefix(f2026, "20260614"), 3, 0),
        ("2026", "2026.06.06", "남전도회 주관 남편 초청 모임", "귀한 발걸음을 환영하며 사랑을 나눈 따뜻한 저녁 모임입니다.", collect_by_prefix(f2026, "20260606"), 4, 0),
        ("2026", "2026.05.31", "5월 셀예배", "푸른 5월, 말씀 안에서 교제한 셀예배 모습입니다.", collect_by_prefix(f2026, "20260531"), 2, 0),
        ("2026", "2026.05.10", "평화 봄 야유회", "어버이주일, 따스한 햇살과 나무 그늘 아래 피어난 환한 미소입니다.", collect_by_prefix(f2026, "20260510"), 6, 0),
        ("2026", "2026.03.01", "교회 창문 공사 및 종탑 조명", "새롭게 단장한 본당과 밤하늘을 밝히는 목포평화교회 종탑입니다.", collect_by_prefix(f2026, "20260301"), 1, 0),
        ("2026", "2026.01.25", "1월 셀예배", "새해 말씀과 기도로 마음을 모은 1월 셀 모임입니다.", collect_by_prefix(f2026, "20260125"), 2, 0),

        # ================= 2025년 (28장, 2025 영상용 사진 폴더 기준) =================
        ("2025", "2025.11.23", "2025 추수감사주일 및 예배", "한 해 동안 인도하신 하나님께 감사를 올려드린 11월 예배입니다.", collect_by_prefix(f2025, "20251123"), 4, 0),
        ("2025", "2025.10.26", "2025 가을 교회 야유회", "가을빛 속에서 성도들이 함께 웃고 교제한 감사 야유회입니다.", collect_by_prefix(f2025, "20251026"), 6, 0),
        ("2025", "2025.08.31", "2025 여름 셀예배", "무더위 속에서도 말씀으로 힘을 얻은 8월 셀모임입니다.", collect_by_prefix(f2025, "20250831"), 2, 0),
        ("2025", "2025.07.27", "2025 7월 셀예배", "함께 모여 기도 제목을 나누고 축복한 7월 셀예배입니다.", collect_by_prefix(f2025, "20250727"), 2, 0),
        ("2025", "2025.05.25", "2025 5월 셀예배", "은혜와 기쁨을 나눈 5월 셀모임입니다.", collect_by_prefix(f2025, "20250525"), 2, 0),
        ("2025", "2025.05.18", "2025 가정의 달 친교", "따뜻한 사랑으로 함께한 5월 교회 친교 시간입니다.", collect_by_prefix(f2025, "20250518"), 3, 0),
        ("2025", "2025.05.11", "2025 봄 야외예배 · 야유회", "자연 속에서 온 교회가 함께 모여 드린 감사의 야외예배입니다.", collect_by_prefix(f2025, "20250511"), 6, 0),
        ("2025", "2025.02.23", "2025 2월 셀예배", "겨울의 끝자락, 말씀으로 하나 된 2월 셀예배입니다.", collect_by_prefix(f2025, "20250223"), 2, 0),
        ("2025", "2025.01.19", "2025 신년 셀예배", "새해의 소망을 함께 나누며 기도한 1월 셀예배입니다.", collect_by_prefix(f2025, "20250119"), 1, 0),

        # ================= 2024년 (26장, 창립 47주년 영상 사진 폴더 기준) =================
        ("2024", "2024.09.29", "2024 9월 셀예배", "가을의 문턱에서 은혜를 나눈 9월 셀모임입니다.", collect_by_prefix(f2024, "20240929"), 3, 0),
        ("2024", "2024.06.30", "2024 6월 셀예배", "상반기의 은혜를 나누고 감사한 6월 셀예배입니다.", collect_by_prefix(f2024, "20240630"), 2, 0),
        ("2024", "2024.05.19", "2024 5월 교회 친교", "성도들이 함께 모여 기쁨을 나눈 5월 친교 모습입니다.", collect_by_prefix(f2024, "20240519"), 4, 0),
        ("2024", "2024.05.12", "2024 봄 야유회 · 어버이주일", "화창한 봄날, 온 교회가 함께 웃음꽃을 피운 야유회입니다.", collect_by_prefix(f2024, "20240512"), 5, 0),
        ("2024", "2024.04.28", "2024 4월 셀예배", "봄기운 속에 말씀과 기도를 나눈 4월 셀모임입니다.", collect_by_prefix(f2024, "20240428"), 3, 0),
        ("2024", "2024.03.31", "2024 부활주일 · 셀예배", "부활의 기쁨을 함께 고백하며 나눈 3월 셀예배입니다.", collect_by_prefix(f2024, "20240331"), 3, 0),
        ("2024", "2024.02.25", "2024 2월 셀예배", "사랑과 격려로 세워가는 2월 셀모임입니다.", collect_by_prefix(f2024, "20240225"), 3, 0),
        ("2024", "2024.01.28", "2024 신년 셀예배", "새해를 말씀으로 열며 함께 기도한 1월 셀예배입니다.", collect_by_prefix(f2024, "20240128"), 3, 0),

        # ================= 2023년 (26장, 2023년도 행사 폴더 기준) =================
        ("2023", "2023.10.22", "2023 가을 국화축제 야유회", "국화 향기 가득한 가을날, 성도들과 함께한 즐거운 나들이입니다.", collect_by_prefix(f2023, "20231022"), 5, 0),
        ("2023", "2023.06.20", "2023 남전도회 모임", "믿음의 형제들이 한마음으로 교제한 남전도회 모임입니다.", collect_all_images(f2023 / "2023.06. 교회 남전도회"), 3, 0),
        ("2023", "2023.05.14", "2023 교회 임직자 교육", "건강한 교회를 세우기 위해 함께 배운 임직자 교육입니다.", collect_all_images(f2023 / "2023.05. 교회 임직자 교육"), 3, 0),
        ("2023", "2023.05.01", "2023 교회 현판 단장", "성도들의 손길로 정성껏 교회를 가꾼 현판 페인트 봉사입니다.", collect_all_images(f2023 / "2023.05. 교회 현판 페인트"), 2, 0),
        ("2023", "2023.04.23", "2023 봄 교회 야유회", "꽃피는 4월, 온 교회가 함께 걸으며 교제한 봄 야유회입니다.", collect_all_images(f2023 / "2023.04. 교회 야유회"), 6, 0),
        ("2023", "2023.04.18", "2023 남전도회 임자도 방문", "신앙의 유산을 돌아보며 교제한 남전도회 임자도 방문입니다.", collect_all_images(f2023 / "2023.04. 남전도회 임자도"), 4, 0),
        ("2023", "2023.02.25", "2023 남전도회 모임", "새해의 사명을 나누며 함께한 남전도회 모임입니다.", collect_all_images(f2023 / "2023.02. 남전도회 모임"), 3, 0),

        # ================= 2019년 (22장, 임직식·성탄찬양제·야유회 역사 앨범) =================
        ("2019", "2019.12", "2019 성탄 찬양제", "아기 예수님의 탄생을 기뻐하며 온 교회가 올려드린 성탄 찬양제입니다.", collect_all_images(f2019 / "성탄 찬양제"), 5, 0),
        ("2019", "2019.10.13", "2019 목포평화교회 임직식", "본당을 가득 채운 축하와 감사 속에 드린 감격의 임직식입니다.", collect_all_images(f2019 / "10.13. 임직식"), 7, 0),
        ("2019", "2019.04.19", "2019 임직자 수련회", "기도와 말씀으로 사명을 새롭게 한 임직자 수련회입니다.", collect_all_images(f2019 / "04.19. 임직자 수련회"), 4, 0),
        ("2019", "2019", "2019 봄·가을 교회 야유회", "기쁨과 웃음이 넘쳤던 2019년 봄·가을 교회 야유회입니다.", collect_all_images(f2019 / "봄 가을 야유회"), 6, 0),
    ]

    photos_json = []
    counts_by_year = {}
    total_kb = 0

    for year, date_label, title, caption, src_list, pick_count, extra_rot in plan:
        picked = evenly_pick(src_list, pick_count)
        yr_dir = OUT_ROOT / year
        yr_dir.mkdir(parents=True, exist_ok=True)
        for src in picked:
            counts_by_year[year] = counts_by_year.get(year, 0) + 1
            idx = counts_by_year[year]
            fname = f"{year}-{idx:02d}.jpg"
            dst = yr_dir / fname
            try:
                im = ImageOps.exif_transpose(Image.open(src))
                if extra_rot:
                    im = im.rotate(extra_rot, expand=True)
                im = im.convert("RGB")
                im.thumbnail((960, 960), Image.Resampling.LANCZOS)
                im.save(dst, "JPEG", quality=78, optimize=True)
                total_kb += dst.stat().st_size // 1024
                photos_json.append({
                    "id": f"photo-{year}-{idx:02d}",
                    "year": year,
                    "src": f"images/gallery/{year}/{fname}",
                    "title": title,
                    "date": date_label,
                    "category": f"{year}년",
                    "caption": caption,
                })
            except Exception as ex:
                print(f"[SKIP] {src}: {ex}")

    payload = {
        "featuredVideo": {
            "videoId": "Ce4yzK8Awr8",
            "title": "2026 목포평화교회 연말영상",
            "date": "2026년 12월",
            "description": "2026년 한 해 동안 목포평화교회와 함께하신 하나님의 은혜와 기쁨·나눔·회복의 발자취를 담았습니다.",
        },
        "photos": photos_json,
    }
    DATA_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DONE! Total photos:", len(photos_json), f"| Total size: {total_kb / 1024:.2f} MB")
    for y in sorted(counts_by_year.keys(), reverse=True):
        print(f"  {y}년: {counts_by_year[y]}장")


if __name__ == "__main__":
    main()
