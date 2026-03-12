from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from PIL import Image
from pykakasi import kakasi
from rapidfuzz import fuzz


ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "pdf"
TMP_DIR = ROOT / "tmp"
DIST_DIR = ROOT / "dist"
DIST_ASSET_DIR = DIST_DIR / "assets" / "questions"
DIST_DATA_DIR = DIST_DIR / "data"
SRC_DIR = ROOT / "src"

RE_KANA = re.compile(r"^[ぁ-ゖゝゞァ-ヺー]+$")
RE_KANJI = re.compile(r"[一-龯々〆ヶ]")


@dataclass(frozen=True)
class SectionSpec:
    id: str
    label: str
    kind: str
    total_count: int
    question_bbox: tuple[int, int, int, int]
    answers: dict[int, str]


@dataclass(frozen=True)
class ExamSpec:
    year: str
    level: str
    label: str
    question_pdf: str
    sections: tuple[SectionSpec, ...]


EXAMS: tuple[ExamSpec, ...] = (
    ExamSpec(
        year="2019",
        level="準1級",
        label="2019年度第1回 準1級",
        question_pdf="2019第1回問題.pdf",
        sections=(
            SectionSpec(
                id="reading",
                label="読み",
                kind="kana",
                total_count=30,
                question_bbox=(240, 40, 2325, 700),
                answers={
                    1: "けんちゅう",
                    2: "きしょう",
                    3: "ひんぽ",
                    4: "きょうりん",
                    5: "しんがん",
                    6: "れんり",
                    7: "ちんじ",
                    8: "けんしょく",
                    9: "さまつ",
                    10: "れんじゅ",
                },
            ),
            SectionSpec(
                id="writing",
                label="書き取り",
                kind="kanji",
                total_count=20,
                question_bbox=(120, 1130, 2530, 1880),
                answers={
                    1: "煤煙",
                    2: "姑息",
                    3: "余禄",
                    4: "流暢",
                    5: "捌",
                    6: "舌鋒",
                    7: "晩餐",
                    8: "所縁",
                    9: "憧憬",
                    10: "淘汰",
                    11: "怯",
                    12: "繋縛",
                    13: "襖",
                    14: "窄",
                    15: "灸",
                    16: "惚",
                    17: "賑",
                    18: "罫紙",
                    19: "曙光",
                    20: "初更",
                },
            ),
        ),
    ),
    ExamSpec(
        year="2020",
        level="準1級",
        label="2020年度第3回 準1級",
        question_pdf="2020第3回問題.pdf",
        sections=(
            SectionSpec(
                id="reading",
                label="読み",
                kind="kana",
                total_count=30,
                question_bbox=(240, 40, 2325, 700),
                answers={
                    1: "ふんごう",
                    2: "ふりえ",
                    3: "くり",
                    4: "おうせん",
                    5: "けんどう",
                    6: "さりゅう",
                    8: "だいこう",
                    9: "けいほ",
                    10: "じじょ",
                    12: "たいせい",
                },
            ),
            SectionSpec(
                id="writing",
                label="書き取り",
                kind="kanji",
                total_count=20,
                question_bbox=(120, 1130, 2530, 1880),
                answers={
                    1: "良辰",
                    2: "揺曳",
                    3: "相槌",
                    4: "牢記",
                    5: "禽獣",
                    6: "啓蒙",
                    7: "箪笥",
                    8: "華僑",
                    9: "閏年",
                    10: "年甲斐",
                    11: "煉瓦",
                    12: "寛恕",
                    13: "馬蹄",
                    14: "巷説",
                    15: "約款",
                    16: "孤高",
                    17: "虎口",
                    18: "糊口",
                    19: "蛭",
                    20: "蒜",
                },
            ),
        ),
    ),
    ExamSpec(
        year="2024",
        level="1級",
        label="2024年度第3回 1級",
        question_pdf="2024_outline_degree_試験_1m.pdf",
        sections=(
            SectionSpec(
                id="reading",
                label="読み",
                kind="kana",
                total_count=30,
                question_bbox=(240, 40, 2325, 700),
                answers={
                    1: "うんしゃ",
                    2: "できとう",
                    3: "そうあい",
                    4: "てんさん",
                    5: "たつじょう",
                    6: "げき",
                    7: "しんき",
                    8: "ちんてん",
                    9: "はいがい",
                    10: "かんく",
                    11: "ほうろう",
                    12: "たくれつ",
                    13: "はさい",
                    14: "ふったく",
                },
            ),
            SectionSpec(
                id="writing",
                label="書き取り",
                kind="kanji",
                total_count=20,
                question_bbox=(120, 680, 2420, 1120),
                answers={
                    4: "三隣亡",
                    5: "不行跡",
                    6: "絢爛",
                    7: "尚好",
                    8: "赫躍",
                    9: "忖度",
                    10: "奉奠",
                    11: "佯狂",
                    12: "蔦葛",
                    13: "虚器",
                    14: "隠約",
                    16: "曠職",
                    17: "憑",
                    18: "搗",
                    19: "裃",
                    20: "伸子",
                },
            ),
        ),
    ),
)

search_report = {
    "checkedAt": "2026-03-13",
    "searchedYears": ["2023", "2022", "2021"],
    "summary": "公式の問題例ページでは 2024年度第3回のみ公開されており、2023/2022/2021 の公開 PDF は確認できませんでした。",
    "sources": [
        "https://www.kanken.or.jp/kanken/grades/sample/",
    ],
}

kakasi_converter = kakasi()
kakasi_converter.setMode("J", "H")
kakasi_converter.setMode("K", "H")
kakasi_converter.setMode("H", "H")
CONVERTER = kakasi_converter.getConverter()


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, cwd=ROOT)


def ensure_clean_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def render_pdf_page(pdf_path: Path, page_number: int, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            "gs",
            "-dSAFER",
            "-dBATCH",
            "-dNOPAUSE",
            "-sDEVICE=png16m",
            "-r200",
            f"-dFirstPage={page_number}",
            f"-dLastPage={page_number}",
            f"-sOutputFile={dest}",
            str(pdf_path),
        ]
    )


def save_crop(source: Image.Image, box: tuple[int, int, int, int], dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    source.crop(box).save(dest)


def normalize_text(value: str) -> str:
    text = re.sub(r"\s+", "", value)
    chars: list[str] = []
    for char in text:
        code = ord(char)
        if 0x30A1 <= code <= 0x30F6:
            chars.append(chr(code - 0x60))
        else:
            chars.append(char)
    return "".join(chars)


def answer_length(value: str) -> int:
    return len(value)


def answer_reading(value: str) -> str:
    return normalize_text(CONVERTER.do(value))


def classify_script(answer: str) -> str:
    if RE_KANA.match(answer):
        return "kana"
    if RE_KANJI.search(answer):
        return "kanji"
    return "mixed"


def stable_random_order(items: Iterable[str], seed_key: str) -> list[str]:
    def sort_key(item: str) -> str:
        return hashlib.sha256(f"{seed_key}:{item}".encode("utf-8")).hexdigest()

    return sorted(set(items), key=sort_key)


def choose_distractors(question: dict, pool: list[dict]) -> list[str]:
    target = question["answer"]
    target_len = answer_length(target)
    target_reading = answer_reading(target)
    candidates: list[tuple[int, str]] = []

    for other in pool:
        answer = other["answer"]
        if answer == target:
            continue
        if classify_script(answer) != classify_script(target):
            continue
        length_score = 24 - abs(answer_length(answer) - target_len) * 6
        reading_score = fuzz.ratio(answer_reading(answer), target_reading)
        shape_score = fuzz.ratio(answer, target)
        score = int(length_score + reading_score * 0.6 + shape_score * 0.4)
        candidates.append((score, answer))

    ordered = [answer for _, answer in sorted(candidates, key=lambda item: (-item[0], item[1]))]
    ordered = stable_random_order(ordered[:24], question["id"])
    unique: list[str] = []
    for item in ordered:
        if item not in unique:
            unique.append(item)
        if len(unique) == 3:
            break
    return unique


def build_questions() -> list[dict]:
    ensure_clean_dir(TMP_DIR)
    DIST_ASSET_DIR.mkdir(parents=True, exist_ok=True)
    DIST_DATA_DIR.mkdir(parents=True, exist_ok=True)

    questions: list[dict] = []
    for exam in EXAMS:
        question_page_path = TMP_DIR / f"{exam.year}-question-page1.png"
        render_pdf_page(PDF_DIR / exam.question_pdf, 1, question_page_path)
        question_page = Image.open(question_page_path)

        for section in exam.sections:
            section_image_name = f"{exam.year}-{section.id}.png"
            section_image_dest = DIST_ASSET_DIR / section_image_name
            save_crop(question_page, section.question_bbox, section_image_dest)

            for number, answer in sorted(section.answers.items()):
                question_id = f"{exam.year}-{section.id}-{number:02d}"
                questions.append(
                    {
                        "id": question_id,
                        "year": exam.year,
                        "level": exam.level,
                        "examLabel": exam.label,
                        "sectionId": section.id,
                        "sectionLabel": section.label,
                        "kind": section.kind,
                        "number": number,
                        "answer": answer,
                        "promptImage": f"assets/questions/{section_image_name}",
                    }
                )

    return questions


def attach_choices(questions: list[dict]) -> list[dict]:
    for question in questions:
        pool = [item for item in questions if item["year"] == question["year"] and item["kind"] == question["kind"]]
        distractors = choose_distractors(question, pool)
        choices = distractors + [question["answer"]]
        question["choices"] = stable_random_order(choices, f"choices:{question['id']}")
        question["reading"] = answer_reading(question["answer"])
    return questions


def copy_static_files() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    for item in SRC_DIR.iterdir():
        destination = DIST_DIR / item.name
        if item.is_dir():
            shutil.copytree(item, destination, dirs_exist_ok=True)
        else:
            shutil.copy2(item, destination)


def write_data(questions: list[dict]) -> None:
    (DIST_DATA_DIR / "questions.json").write_text(
        json.dumps(questions, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (DIST_DATA_DIR / "search-report.json").write_text(
        json.dumps(search_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def main() -> None:
    ensure_clean_dir(DIST_DIR)
    copy_static_files()
    questions = attach_choices(build_questions())
    write_data(questions)
    print(f"generated {len(questions)} questions")


if __name__ == "__main__":
    main()
