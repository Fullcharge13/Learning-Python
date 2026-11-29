#!/usr/bin/env python3
"""README.md를 게임 데이터에서 자동으로 만든다 (계획 작업 13).

    python3 tools/readme_gen.py           # README.md·README.en.md와 docs/curriculum.md·play.md·develop.md를 새로 씀
    python3 tools/readme_gen.py --check   # 넷 중 하나라도 데이터와 어긋나면 실패(종료 코드 1)

읽는 것 (node로 ES 모듈을 불러 JSON으로 꺼냄)
- data/lessons/chN.js    레슨 표(LESSONS) + 심화 레슨(ADVANCED, v0.7, 없을 수 있음)
- data/concepts.js       개념 이름
- data/quests.js         일일 퀘스트
- data/projects.js       프로젝트 공방(v0.21) 프로젝트 표, src/projects/state.js 보상 XP
- data/badges.js         배지
- data/outfits.js        의상(가격·얻는 법)
- data/shop.js, src/levels.js  상점 상품 표, 레벨 곡선·선물(v0.22)
- src/ria.js             의상·표정 한국어 이름(그림 시트 설명)
- src/app.js             게임 안 버전 표시(VERSION)
- build.py               Pyodide 판 번호, 크기 상한

README.md와 위 docs/ 세 문서는 손으로 고치지 않는다. 문장을 바꾸려면 이 파일을 고치고 다시 실행한다.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "README.md")

NODE_SCRIPT = r"""
const root = process.argv[1];
const imp = (p) => import(new URL(p, root));
const chapters = [];
const fs = await import("node:fs");
const nums = fs.readdirSync(new URL("data/lessons/", root))
  .map((f) => /^ch(\d+)\.js$/.exec(f)).filter(Boolean).map((m) => +m[1]).sort((a, b) => a - b);
for (const n of nums) {
  const m = await imp("data/lessons/ch" + n + ".js");
  let titleEn = null;   // 영어 README용 장 제목(없으면 null)
  try { titleEn = (await imp("data/lessons/en/ch" + n + ".js")).CHAPTER.title; } catch { /* 영어 장 없음 */ }
  chapters.push({ titleEn, chapter: m.CHAPTER, lessons: m.LESSONS, advanced: Array.isArray(m.ADVANCED) ? m.ADVANCED : [], templates: Array.isArray(m.TEMPLATES) ? m.TEMPLATES : [] });
}
const { CONCEPTS } = await imp("data/concepts.js");
const { QUESTS } = await imp("data/quests.js");
const { BADGES } = await imp("data/badges.js");
const { OUTFITS } = await imp("data/outfits.js");
const ria = await imp("src/ria.js");
const garden = await imp("data/garden.js");
const gnodes = await imp("src/garden/nodes.js");
const guard = await imp("data/guard.js");
const GUARD = { xp: guard.GUARD_XP, incidents: guard.INCIDENTS.map((i) => ({ id: i.id, need: i.need, mode: i.mode, tag: i.tag, tier: i.tier || 'basic', concept: i.concept, title: i.title })) };
const wk = await imp("data/projects.js");
const wkEn = await imp("data/projects.en.js");
const wkr = await imp("src/projects/state.js");
const WORKSHOP = { stepXp: wkr.PROJECT_STEP_XP, doneXp: wkr.PROJECT_DONE_XP,
  projects: wk.PROJECTS.map((p) => ({ id: p.id, need: p.need, title: p.title, blurb: p.blurb, steps: p.steps.length,
    titleEn: (wkEn.PROJECTS.find((q) => q.id === p.id) || {}).title || null,
    stepsEn: (wkEn.PROJECTS.find((q) => q.id === p.id) || { steps: [] }).steps.length })) };
const GARDEN = { orders: garden.ORDERS.map((o) => ({ id: o.id, need: o.need, title: o.title, xp: o.xp })),
  upgrades: garden.UPGRADES.map((u) => ({ id: u.id, label: u.label || u.id, cost: u.cost })),
  nodes: Object.entries(gnodes.NODES).map(([k, v]) => ({ kind: k, chapter: v.chapter, label: v.label })) };
const shop = await imp("data/shop.js");
const lv = await imp("src/levels.js");
const LEVELS = { max: lv.LEVEL_MAX, base: lv.LEVEL_BASE, step: lv.LEVEL_STEP, giftBase: lv.GIFT_BASE, giftStep: lv.GIFT_STEP,
  welcomeStep: lv.WELCOME_STEP, welcomeCap: lv.WELCOME_CAP, xpMax: lv.xpForLevel(lv.LEVEL_MAX),
  titles: [1, 6, 11, 16, 21, 26].map((L) => lv.levelTitle(L)), items: shop.SHOP_ITEMS };
console.log(JSON.stringify({ chapters, CONCEPTS, QUESTS, BADGES, OUTFITS, GARDEN, GUARD, WORKSHOP, LEVELS,
  outfitKo: ria.OUTFIT_KO, faceKo: ria.FACE_KO, faces: ria.FACE_IDS }));
"""

TYPE_KO = {"choice": "객관식", "blank": "빈칸", "order": "순서", "write": "직접 작성", "check": "이해도 확인"}

DECO_KO = {  # 화면 이름(src/ui/shopdeco.js). 종류별 탭 이름
    "ed_paper": "종이", "ed_forest": "숲", "ed_sea": "바다", "ed_night": "밤하늘",
    "gd_fence": "울타리", "gd_flowers": "꽃길", "gd_greenhouse": "온실",
    "gu_night": "야간 근무", "gu_control": "관제실", "ws_wood": "나무 받침", "ws_metal": "금속 받침",
}
KIND_KO = {"outfit": "의상", "garden": "꾸미기: 텃밭", "guard": "꾸미기: 경비실", "workshop": "꾸미기: 공방", "editor": "편집기 색"}

UNLOCK_KO = {"start": "처음부터 입고 있음", "streak30": "30일 연속 기록 보상 (판매 안 함)"}


def load_data():
    root_url = "file://" + ROOT.rstrip("/") + "/"
    out = subprocess.run(["node", "--input-type=module", "-e", NODE_SCRIPT, root_url],
                         check=True, capture_output=True, text=True, cwd=ROOT)
    return json.loads(out.stdout)


def read_const(path, pattern):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        m = re.search(pattern, f.read())
    if not m:
        raise SystemExit(f"readme_gen: {path}에서 {pattern!r}를 찾지 못함")
    return m.group(1)


def cell(text):
    """표 칸 안에서 줄바꿈과 | 를 안전하게 바꾼다."""
    text = str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return text.replace("\n", " / ").replace("|", "\\|").strip()


def first_line(text):
    return text.split("\n", 1)[0].strip()


def build_en(w, d, *, version, pyodide, n_lessons, n_adv, n_items, n_quests, n_badges, n_outfits,
             n_orders, n_inc_all, n_inc_basic, n_proj, lv_max):
    """README.en.md: 영어로 읽는 사람을 위한 짧은 소개. 자세한 표(docs/)는 한국어만 있다."""
    chs = d["chapters"]
    w("<!-- Generated by tools/readme_gen.py from the data/ tables. Do not edit by hand. -->")
    w(f"# Ria & Python! {version}")
    w("")
    w("[한국어](README.md) | **English**")
    w("")
    w(f"A free Python course for your phone. In 5–10 minutes a day with Professor Ria, you go from your first `print` "
      f"to data charts across {len(chs)} chapters. Your code runs and gets graded right in the browser, with nothing to install.")
    w("")
    w(f"**▶ [Open the app]({APP_URL})** · Free · No sign-up · Korean / English")
    w("")
    cards = [("card-en-01.png", "Card 1: 10 minutes a day, Python on your phone"),
             ("card-en-02.png", "Card 2: Write real code and get graded right away"),
             ("card-en-03.png", "Card 3: Pi's Garden and the Guard Room"),
             ("card-en-04.png", "Card 4: Project Workshop, levels and shop"),
             ("card-en-05.png", "Card 5: Start now, and add it to your Home Screen")]
    img = lambda f, alt, wd: f'<img src="docs/img/{f}" alt="{alt}" width="{wd}">'
    w('<p align="center">' + img(*cards[0], "100%") + "</p>")
    w('<p align="center">' + " ".join(img(*c, "49%") for c in cards[1:3]) + "<br>"
      + " ".join(img(*c, "49%") for c in cards[3:5]) + "</p>")
    w("")
    w("## At a glance")
    w("")
    adv = f"{n_adv} bonus lessons · " if n_adv else ""
    w(f"- **Learn**: {len(chs)} chapters · {n_lessons} lessons · {adv}{n_items:,} questions")
    w(f"- **Play**: {n_orders} garden orders · {n_inc_all} security cases · {n_proj} workshop projects")
    w(f"- **Keep going**: levels 1–{lv_max} · {n_quests} daily quest types · {n_badges} badges · {n_outfits} outfits for Professor Ria")
    w(f"- **No server**: Python runs in your browser with Pyodide (`{pyodide}`), and your progress stays on your phone.")
    w(f"- **Version**: {version} (shown on the app's start screen, same as `LOG.md`)")
    w("")
    w("## What you'll learn")
    w("")
    w(" · ".join(f"Ch {c['chapter']['id']} {c['titleEn'] or c['chapter']['title']}" for c in chs))
    w("")
    w("Each lesson goes concept card → tap questions → write your own code → retry what you missed. "
      "Pass a chapter test to unlock that chapter's bonus lessons. → [Full lesson tables](docs/curriculum.md) (in Korean)")
    w("")
    w("## Play with what you learned")
    w("")
    projects = [p["titleEn"] or p["title"] for p in (d.get("WORKSHOP") or {}).get("projects", [])]
    span = f"from {projects[0]} to {projects[-1]}" if projects else ""
    w("| Space | What you do |")
    w("|---|---|")
    w(f"| 🌱 **Pi's Garden** | Connect nodes into real Python code that moves Pi the snake, and finish Professor Ria's {n_orders} orders |")
    w(f"| 🛡️ **Guard Room** | Stop a fictional hacker with guard code and pick up security basics ({n_inc_basic} basic + {n_inc_all - n_inc_basic} field cases) |")
    w(f"| 🛠️ **Project Workshop** | Build {n_proj} small programs step by step, {span} |")
    w(f"| ⭐ **Levels & Shop** | Level up from 1 to {lv_max} and spend gift bytes on outfits, decor and editor colors |")
    w("")
    w("Details for each space: [docs/play.md](docs/play.md) (in Korean)")
    w("")
    w("## Getting started")
    w("")
    w(f"1. On your phone, **[open the app]({APP_URL})**. It follows your phone's language; switch any time under *Settings → Language*.")
    w("2. Keep it like an app: on iPhone, Safari → Share → “Add to Home Screen”; on Android, Chrome menu (⋮) → “Add to Home screen”.")
    w("3. Once opened, it works offline. Progress lives only on that phone, so use *Export save* in Settings before you switch phones.")
    w("")
    w("## For developers")
    w("")
    w("This repository is the app's **source code**. Common commands:")
    w("")
    w("```sh")
    w("npm install            # first time: install dev tools")
    w("python3 tools/dev.py   # run locally (http://127.0.0.1:8765/dev/)")
    w("python3 build.py       # build the release files in dist/")
    w("npm test               # unit tests")
    w("```")
    w("")
    w("Full run instructions, test tools, folder layout and known limits: [developer guide](docs/develop.md) (in Korean). Changes per version: `LOG.md`.")
    w("")
    w("## Credits")
    w("")
    w("- **Professor Ria** is an original character made for this app. She is not based on any real person.")
    w("- **Lessons and examples** are all newly written. The Python Tutorial (Python Software Foundation) and Thomas Weise's "
      "*Programming with Python* were used only to shape chapter order and example topics.")
    w("- Only the learning style (short lessons, streaks, quests) was inspired by Duolingo; no Duolingo name, logo or character is used.")
    w("- Built with Pyodide (MPL-2.0), CodeMirror 6 (MIT), one Bootstrap Icons shield (MIT) and esbuild (MIT, build only). "
      "Sounds are synthesized with Web Audio, so there are no audio files.")
    w("- The English version has not been reviewed by a native speaker yet.")
    w("")


def build(d):
    version = read_const("src/app.js", r'export const VERSION = "([^"]+)"')
    pyodide = read_const("build.py", r'PYODIDE_VERSION = "([^"]+)"')
    max_kb = int(read_const("build.py", r"MAX_RAW = ([\d_]+)").replace("_", "")) // 1024
    concept_name = {c["id"]: c["name"] for c in d["CONCEPTS"]}

    lessons = [l for ch in d["chapters"] for l in ch["lessons"]]
    adv = [l for ch in d["chapters"] for l in ch.get("advanced", [])]
    n_lessons = len(lessons)
    n_adv = len(adv)
    n_badges = len(d["BADGES"])
    n_outfits = len(d["OUTFITS"])
    n_quests = len(d["QUESTS"])
    n_items = sum(len(l["items"]) for l in lessons + adv)

    # v0.22.1 README 정리: README는 소개용으로 짧게, 큰 표는 docs/ 세 문서로(같은 데이터에서 같이 만듦)
    out = {k: [] for k in FILES}
    cur = ["README.md"]

    def w(line):
        out[cur[0]].append(line)

    def to(path):
        cur[0] = path

    g, gd, wk, lv = d.get("GARDEN"), d.get("GUARD"), d.get("WORKSHOP"), d.get("LEVELS")
    n_orders = len(g["orders"]) if g else 0
    n_inc_all = len(gd["incidents"]) if gd else 0
    n_inc_basic = sum(1 for i in gd["incidents"] if i["tier"] != "field") if gd else 0
    n_proj = len(wk["projects"]) if wk else 0
    lv_max = lv["max"] if lv else 0

    w("<!-- 이 파일은 tools/readme_gen.py가 data/ 표에서 자동으로 만든다. 손으로 고치지 말 것. -->")
    w(f"# 리아와 파이썬! {version}")
    w("")
    w("**한국어** | [English](README.en.md)")
    w("")
    first, last = d["chapters"][0]["chapter"], d["chapters"][-1]["chapter"]
    w(f"리아 교수와 하루 5~10분, 휴대폰 브라우저에서 Python을 {first['title']}부터 {last['title']}까지 배우는 무료 학습 웹앱이에요. "
      "설치 없이 브라우저 안에서 코드가 실행되고 바로 채점돼요.")
    w("")
    w(f"**▶ [앱 바로 열기]({APP_URL})** · 무료 · 회원가입 없음 · 한국어 / English")
    w("")
    w(f"> **English** — *Ria & Python!* is a free Python course for your phone: {len(d['chapters'])} chapters "
      "from your first `print` to data charts, in 5–10 minute lessons with real code you run right in the browser. "
      f"[Open the app]({APP_URL}) — it follows your phone's language, and you can switch under *Settings → Language*.")
    w("")
    # v0.22.1: 첫머리 그림을 가로 카드뉴스 5장(1620×1000)으로. 1장은 크게, 2~5장은 두 장씩
    cards = [("card-01.png", "카드 1: 하루 10분, 폰으로 배우는 파이썬 — 홈 화면과 리아 교수"),
             ("card-02.png", "카드 2: 진짜 코드를 쓰고 바로 채점 — 17장 · 레슨 136 · 문제 1,025"),
             ("card-03.png", "카드 3: 파이의 텃밭(주문 29개)과 경비실(보안 사건 60개)"),
             ("card-04.png", "카드 4: 프로젝트 공방 작품 5개와 레벨·상점(의상 13벌)"),
             ("card-05.png", "카드 5: 지금 바로 시작 — 주소와 홈 화면에 추가 방법")]
    img = lambda f, alt, wd: f'<img src="docs/img/{f}" alt="{alt}" width="{wd}">'
    w('<p align="center">' + img(*cards[0], "100%") + "</p>")
    w('<p align="center">' + " ".join(img(*c, "49%") for c in cards[1:3]) + "<br>"
      + " ".join(img(*c, "49%") for c in cards[3:5]) + "</p>")
    w("")

    w("## 한눈에 보기")
    w("")
    adv_part = f"심화 레슨 {n_adv}개 · " if n_adv else ""
    w(f"- **배우기**: {len(d['chapters'])}장 · 레슨 {n_lessons}개 · {adv_part}문제 {n_items}개")
    w(f"- **놀며 익히기**: 텃밭 주문 {n_orders}개 · 경비실 보안 사건 {n_inc_all}개 · 공방 작품 {n_proj}개")
    w(f"- **꾸준히**: 레벨 1~{lv_max} · 일일 퀘스트 {n_quests}종 · 배지 {n_badges}개 · 리아 교수 의상 {n_outfits}벌")
    w(f"- **서버 없음**: 파이썬 실행은 브라우저 안의 Pyodide(`{pyodide}`)가 맡고, 진도는 휴대폰 안에만 저장돼요.")
    w(f"- **판**: {version} (앱 시작 화면의 판 번호, `LOG.md`와 같음)")
    w("")
    w("## 배우는 것")
    w("")
    w(" · ".join(f"{c['chapter']['id']}장 {c['chapter']['title']}" for c in d["chapters"]))
    w("")
    w("한 레슨은 개념 카드 → 터치 문제 → 직접 코드 쓰기 → 틀린 문제 다시 풀기 순서예요. "
      "장 평가를 통과하면 그 장의 심화 레슨이 열려요. → [장별 레슨 표 전체 보기](docs/curriculum.md)")
    w("")
    w("## 배운 걸로 놀기")
    w("")
    w("| 공간 | 하는 일 |")
    w("|---|---|")
    w(f"| 🌱 [파이의 텃밭](docs/play.md#파이의-텃밭-v010) | 노드를 이어 만든 진짜 파이썬 코드로 뱀 파이를 움직여 리아 교수의 주문 {n_orders}개를 해내요 |")
    w(f"| 🛡️ [경비실](docs/play.md#경비실-v015) | 가상 해커 크로우의 공격을 경비 코드로 막으며 보안 개념을 익혀요 (기본 {n_inc_basic} + 응용 {n_inc_all - n_inc_basic}) |")
    w(f"| 🛠️ [프로젝트 공방](docs/play.md#프로젝트-공방-v021) | 가위바위보부터 날씨 카드까지 작은 프로그램 {n_proj}개를 단계별로 직접 만들어요 |")
    w(f"| ⭐ [레벨과 상점](docs/play.md#레벨과-상점-v022) | 레벨 1~{lv_max}, 레벨업 선물 바이트로 의상 · 꾸미기 · 편집기 색을 사요 |")
    w("")
    w("## 시작하기")
    w("")
    w(f"1. 휴대폰에서 **[앱 열기]({APP_URL})**")
    w("2. 앱처럼 두기: 아이폰은 사파리 → 공유 → 「홈 화면에 추가」, 안드로이드는 크롬 메뉴(⋮) → 「홈 화면에 추가」")
    w("3. 한 번 열면 오프라인에서도 돼요. 진도는 그 휴대폰에만 저장되니, 바꾸기 전에는 설정의 「저장 내보내기」로 옮겨요.")
    w("")
    w("## 개발자용")
    w("")
    w("이 저장소는 앱의 **소스 코드**예요. 자주 쓰는 명령:")
    w("")
    w("```sh")
    w("npm install            # 처음 한 번: 개발 도구 받기")
    w("python3 tools/dev.py   # 개발하면서 열어 보기 (http://127.0.0.1:8765/dev/)")
    w("python3 build.py       # 배포 파일(dist/) 만들기")
    w("npm test               # 단위 시험")
    w("```")
    w("")
    w("실행 방법 전체 · 시험 도구 · 폴더 구조 · 알려진 한계는 [개발 안내](docs/develop.md)에, 판마다 바뀐 것은 `LOG.md`에 있어요.")
    w("")
    to("docs/develop.md")
    # ---- 실행 방법
    w("## 실행 방법")
    w("")
    w("처음 한 번은 `npm install`로 개발 도구(CodeMirror 입력창, esbuild 묶음 도구, 시험용 Pyodide)를 받아요.")
    w("")
    w("| 하고 싶은 일 | 명령 | 설명 |")
    w("|---|---|---|")
    w("| 개발하면서 열어 보기 | `python3 tools/dev.py` | 코드를 묶어 `http://127.0.0.1:8765/dev/`로 열어 줘요 |")
    w(f"| 배포 파일 만들기 | `python3 build.py` | `dist/`에 `index.html`(앱과 레슨 목록) + `lessons/`(장마다 문제 파일) + `manifest.webmanifest` + `sw.js` + 아이콘. **`lessons/` 폴더까지 함께** "
      f"이 폴더를 그대로 웹에 올리면 돼요(영어판 `lessons/en/`·`lang/` 포함) (Pyodide 제외 {max_kb}KB 이하) |")
    w("| README 다시 만들기 | `python3 tools/readme_gen.py` | 데이터 표를 바꾼 뒤 실행. README·영어 README(`README.en.md`)와 이 문서·`docs/curriculum.md`·`docs/play.md`를 함께 만들어요. `--check`는 어긋남만 검사 |")
    w("| 리아 그림 데이터 다시 만들기 | `python3 tools/ria_set2_import.py` | 원본 `art/ria_set2_sheet.svg`(#리아_이미지_세트2)를 고친 뒤 실행 → `data/ria_set2.js` |")
    w("| 리아 그림 시트 다시 뽑기 | `python3 tools/ria_sheet.py` | `docs/img/ria-sheet.png`, `ria-hero.png` |")
    w("| README 첫머리 카드뉴스 바꾸기 | 광고 카드뉴스 가로판(1620×1000)을 같은 이름으로 덮어쓰기 | `docs/img/card-01.png` ~ `card-05.png` |")
    w("")
    w("**시험 (확인 도구)**")
    w("")
    w("| 명령 | 확인하는 것 |")
    w("|---|---|")
    w("| `npm test` | 규칙 단위 시험: 저장·옛 저장 옮기기, 연속 기록 날짜 계산, XP·바이트, 퀘스트·배지·상점, 채점 비교, 대사, 그림 |")
    w("| `python3 -m pytest tests/py -q` | 채점기(`runner.py`)를 일반 Python으로 시험: `input()` 값, 오류 줄 번호, 코드 구조 조건 |")
    w(f"| `python3 tests/content.py --full {len(d['chapters'])}` | 레슨 {n_lessons}개 전체 점검: 정답 코드가 시험을 통과하는지, 시작 코드는 통과하지 않는지, 힌트 4개 등 |")
    w(f"| `python3 tests/content.py --lang en --full {len(d['chapters'])}` | 영어 레슨(`data/lessons/en/`)을 같은 방법으로 점검: 영어 코드 실행 결과 = 정답 |")
    w("| `python3 tests/lesson_parity.py` | 영어 레슨이 한국어와 모양이 같은지(id·정답·문제 수), 한글이 남지 않았는지, 모든 장이 영어인지 |")
    w("| `python3 tests/i18n_coverage.py` | 영어 화면 문구: 감싸지 않은 한글·빠진 영어·남는 영어·값 자리 수 |")
    w("| `python3 tests/grader_browser.py` | 실제 브라우저(Chromium) 안 Pyodide 작업자: 실행, 입력, 3초 시간 초과 뒤 재시작 |")
    w("| `python3 tests/build_test.py` | 배포 파일: 한 장인지, 크기 상한, 버전 표시, 오프라인 열기 |")
    w("| `python3 tests/flow.py` | 아이폰 17 크기 화면 순회: 넘침·콘솔 오류·터치 크기·첫 레슨 끝까지·옛 저장 |")
    w("| `node tests/sim/economy.js` | 가상 학습자 30일 × 12판 바이트 경제 시뮬레이션(중앙값 표) |")
    w("")
    w("시험 중 브라우저를 쓰는 것은 Playwright(브라우저를 자동으로 조작하는 도구)의 Chromium이에요. "
      "사파리(WebKit)로는 시험하지 못해서, 실제 아이폰에서 확인할 목록을 `docs/device-checklist.md`에 따로 두었어요.")
    w("")

    # ---- 구조
    w("## 폴더 구조")
    w("")
    w("```")
    structure = [
        ("src/", "화면·규칙 코드, 리아 교수 그림(SVG), 소리, Pyodide 작업자"),
        ("src/py/runner.py", "학습자 코드를 실행·채점하는 Python 코드(Pyodide 안에서 돎)"),
        ("data/lessons/", f"1~{len(d['chapters'])}장 레슨 표 (ch1.js … ch{len(d['chapters'])}.js)"),
        ("data/", "개념·대사·퀘스트·배지·의상·오류 설명 표"),
        ("build.py", "모든 것을 HTML 한 장(dist/index.html)으로 합치기"),
        ("tools/", "개발 서버, README 생성, 그림 시트·아이콘 만들기"),
        ("art/", "리아 그림 원본: #리아_이미지_세트2 시트(ria_set2_sheet.svg, 앱이 씀), #리아_이미지_세트1 보관본(ria_set1/, 빌드에 안 들어감)"),
        ("tests/", "시험 도구 (unit, py, sim, 브라우저 시험)"),
        ("docs/specs/", "설계서"),
        ("docs/plans/", "계획서와 실행 기록(ledger)"),
        ("docs/*.md", "README에서 옮긴 자세한 표(curriculum·play·develop, 자동 생성)"),
        ("docs/img/", "README용 그림 (카드뉴스·그림 시트)"),
        ("docs/device-checklist.md", "실제 아이폰에서 확인할 목록"),
        ("README.md LOG.md", "설명서(자동 생성)와 개발 일지"),
    ]
    width = max(len(a) for a, _ in structure) + 2
    for a, b in structure:
        w(f"  {a.ljust(width)}{b}")
    w("```")
    w("")
    w("게임 내용(레슨·퀘스트·배지·의상)은 모두 `data/` 표에 있어요. 표를 고치면 화면 코드는 그대로 두고 내용만 바뀌어요.")
    w("")

    # ---- 레슨
    to("docs/curriculum.md")
    w(f"## 레슨 {n_lessons}개" + (f" + 심화 {n_adv}개" if n_adv else ""))
    w("")
    w("한 레슨: 학습 목표 → 개념 카드 1~2장 → 터치 문제(객관식·빈칸·순서) → 직접 작성 1문제 → 이해도 확인 → "
      "틀린 문제 다시 풀기 → 완료 요약. 레슨은 차례로 열려요.")
    if n_adv:
        w("")
        w("**심화**(선택): 장 평가를 통과하면 그 장의 심화 레슨 3개가 한꺼번에 열려요. 건너뛰어도 다음 장은 열리고, "
          "과정 완주와 「레슨 N개 중 M개 완료」에는 들어가지 않아요. 학습 길에서는 장 평가 아래 별 노드로 보여요.")
    n_tmpl = sum(len(ch.get("templates") or []) for ch in d["chapters"])
    if n_tmpl:
        w("")
        w(f"**매일 도전**(v0.9): 홈 맨 위 「오늘의 도전」 카드. 하루 3문제 — 문제 틀 {n_tmpl}개에서 이름·숫자를 바꿔 만든 터치 2문제와 "
          "끝낸 레슨의 직접 작성 1문제(틀린 개념이 든 레슨을 더 자주). 끝낸 장에서만 나오고, 같은 날 다시 열면 같은 문제예요. "
          "다 풀면 XP 15 · 바이트 10, 「도전 n일째」 연속 7일마다 바이트 +20. 비행기 모드에서도 돼요.")
    to("docs/play.md")
    if g:
        w("")
        w("## 파이의 텃밭 (v0.10)")
        w("")
        w("1장 평가를 통과하면 「파이의 텃밭」이 열려요. 하단 메뉴 「텃밭」 칸으로 들어가요(v0.12.5, 새 소식이 있으면 빨간 점). 노드를 위에서 아래로 이으면 진짜 파이썬 코드가 함께 만들어지고, "
          "「실행」하면 브라우저 안 파이썬이 그 코드를 돌려 작은 뱀 파이가 텃밭에서 움직여요(익숙해지면 코드로 직접 쓰기). "
          "리아 교수의 주문을 해내면 XP 5, 거둔 작물로 밭을 넓혀요. 한 실행에 행동 500번·살펴보기 2000번까지.")
        w("")
        w("| 장 | 열리는 노드 |")
        w("|---|---|")
        by = {}
        for n in g["nodes"]:
            by.setdefault(n["chapter"], []).append(n["label"])
        for c in sorted(by):
            w(f"| {c}장 | {' · '.join(by[c])} |")
        w("")
        w(f"주문 {len(g['orders'])}개: " + " · ".join(f"{o['title']}({o['need']}장)" for o in g["orders"]))
        w("")
        w("성장: " + " · ".join(u["label"] + "(" + ", ".join(f"{k} {v}" for k, v in u["cost"].items()) + ")" for u in g["upgrades"]))
    if gd:
        w("")
        w("## 경비실 (v0.15~)")
        w("")
        w("텃밭 화면 안의 「경비실」(사이버 보안 배우기). 가상의 해커 크로우가 공격해 오면, 배운 파이썬으로 경비 코드를 짜서 막아요. "
          "빈칸 채우기로 풀거나 코드로 직접 쓸 수 있고, 「실행」하면 크로우의 시도가 하나씩 다시 재생돼요(🛡 막음 / ✅ 들임 / ❌ 뚫림). "
          f"처음 해결하면 XP {gd['xp']}. 방어하는 쪽의 글만 있고, 사람·기관은 모두 가상이에요.")
        w("")
        incs = gd["incidents"]
        basic = [i for i in incs if i["tier"] != "field"]
        field = [i for i in incs if i["tier"] == "field"]
        n_inc = len(basic)
        n_field = len(field)
        chs = sorted({i["need"] for i in basic})
        per = {c: sum(1 for i in basic if i["need"] == c) for c in chs}
        per_txt = f"장마다 {per[chs[0]]}개" if len(set(per.values())) == 1 else " · ".join(f"{c}장 {k}개" for c, k in per.items())
        w(f"기본 사건 {n_inc}개({chs[0]}~{chs[-1]}장, {per_txt}). 그 장을 끝내면 그 장의 기본 사건이 열려요. "
          "사건 본문은 장마다 따로 파일(`guard/chN-지문.json`)로 두고 처음 열 때 받아요(첫 파일에는 목록용 색인만).")
        w("")
        if n_field:
            fper = {c: sum(1 for i in field if i["need"] == c) for c in sorted({i["need"] for i in field})}
            f_txt = f"(장마다 {next(iter(fper.values()))}개)" if len(set(fper.values())) == 1 and set(fper) == set(chs) else ""
            b_txt = f"그 장의 기본 사건 {per[chs[0]]}개를 모두" if len(set(per.values())) == 1 else "그 장의 기본 사건을 모두"
            w(f"여기에 「응용 사건」 {n_field}개가 더 있어요{f_txt}. {b_txt} 해결하면 열리고, "
              f"풀면 실제 공격 이름·현실 모습·내가 할 일·검색어가 담긴 「사건 파일」 카드가 열려요. 응용 사건은 보안 등급과 「n/{n_inc} 해결」에 세지 않아요.")
            w("")
        w("| 장 | 사건 | 제목 | 개념 | 꼬리표 |")
        w("|---|---|---|---|---|")
        for i in sorted(incs, key=lambda i: i["need"]):   # 같은 장 안에서는 원본 순서(정렬은 안정)
            tag = {"respond": "대응", "prevent": "예방"}.get(i["tag"], i["tag"])
            if i["tier"] == "field":
                tag = "응용 · " + tag
            w(f"| {i['need']}장 | {i['id']} | {cell(i['title'])} | {cell(i['concept'])} | {tag} |")
        w("")
        # 등급 기준: src/guard/state.js rankThresholds(n)와 같은 계산(설계 §5-3). 기본 사건만 센다.
        th = [0, -(-n_inc // 3), -(-2 * n_inc // 3), n_inc]
        w(f"보안 등급(해결한 기본 사건 수): 기본 사건 총수 N에서 0 견습 문지기 · ⌈N/3⌉ 문지기 · ⌈2N/3⌉ 경비 반장 · N 텃밭 보안관. "
          f"지금은 N={n_inc} → {th[0]} · {th[1]} · {th[2]} · {th[3]}.")
        w("")
        xp_f = f" + 응용 {n_field * gd['xp']}(응용 {n_field}개 × {gd['xp']})" if n_field else ""
        w(f"경비실 XP는 기본 {n_inc * gd['xp']}(기본 사건 {n_inc}개 × {gd['xp']}){xp_f}. "
          f"「완벽한 문지기」 배지는 기본 사건 {n_inc}개 모두 첫 실행에 해결하면 받아요(응용 사건은 안 셈).")
        w("")
        n_gb = sum(1 for b in d["BADGES"] if b["id"].startswith("guard_"))
        w(f"배지는 모두 {n_badges}개예요(경비실 배지 {n_gb}개 포함).")
    if wk:
        w("")
        w("## 프로젝트 공방 (v0.21)")
        w("")
        n_p = len(wk["projects"])
        n_wb = sum(1 for b in d["BADGES"] if b["id"].startswith("project_"))
        w(f"배운 파이썬으로 작은 프로그램 {n_p}개를 처음부터 끝까지 직접 만드는 곳이에요. 홈의 「프로젝트 공방」 카드로 들어가요. "
          "한 프로젝트는 몇 단계로 나뉘고, 단계마다 할 일을 읽고 코드를 이어 쓰면 채점돼요(앞 단계에서 쓴 코드가 다음 단계의 시작 코드). "
          "레슨에서 안 배운 도구(`import random` 등)는 「새 도구」 카드로 짧게 알려 줘요. 다 만들면 직접 입력하며 완성작을 해 볼 수 있고, 「진열장」에 올라가요.")
        w("")
        w("| 프로젝트 | 열리는 장 | 단계 | 한 줄 |")
        w("|---|---|---|---|")
        for p in wk["projects"]:
            w(f"| {p['id']} {cell(p['title'])} | {p['need']}장을 끝내면 | {p['steps']}단계 | {cell(p['blurb'])} |")
        w("")
        w(f"보상: 직접 써서 단계를 통과하면 XP {wk['stepXp']}, 프로젝트를 처음 완성하면 XP {wk['doneXp']} 더. "
          "「정답 보기」를 직접 열거나 「모범 코드에서 이어 하기」를 쓴 단계는 XP가 0이에요(완성 XP는 그대로). "
          "세 번 틀려 정답이 저절로 열려도 XP는 그대로예요. 같은 단계 XP는 한 번만 줘요(완성한 프로젝트를 다시 만들어도 XP는 없고 진열장 코드만 새것이 돼요). "
          f"배지 {n_wb}개: 「첫 작품」(하나 완성) · 「공방 장인」(전부 완성). 배지는 모두 {n_badges}개예요. "
          "프로젝트 문구는 한국어·영어 모두 있고, 진행은 시작한 언어에 묶여요.")
    w("")
    to("docs/curriculum.md")
    for ch in d["chapters"]:
        c = ch["chapter"]
        w(f"### {c['id']}장. {c['title']}")
        w("")
        w("| 레슨 | 제목 | 학습 목표 | 직접 작성 과제 | 핵심 개념 | 문제 |")
        w("|---|---|---|---|---|---|")
        for l in ch["lessons"] + ch.get("advanced", []):
            writes = [i for i in l["items"] if i["type"] == "write"]
            task = "<br>".join(cell(first_line(i["task"])) for i in writes) or "-"
            concepts = []
            for i in l["items"]:
                name = concept_name.get(i["concept"], i["concept"])
                if name not in concepts:
                    concepts.append(name)
            counts = {}
            for i in l["items"]:
                counts[i["type"]] = counts.get(i["type"], 0) + 1
            kinds = " · ".join(f"{TYPE_KO.get(k, k)} {v}" for k, v in counts.items())
            title = cell(l["title"]) + (" **(장 평가)**" if l.get("isExam") else "") + (" **(심화)**" if l.get("isAdvanced") else "")
            w(f"| {l['id']} | {title} | {cell(l['goal'])} | {task} | {cell(', '.join(concepts))} | {kinds} |")
        w("")

    # ---- 레벨과 상점
    to("docs/play.md")
    if lv:
        n_it = len(lv["items"])
        names = {o["id"]: o["name"] for o in d["OUTFITS"]}
        w("## 레벨과 상점 (v0.22)")
        w("")
        w(f"XP가 쌓이면 레벨이 올라요(1~{lv['max']}). 레벨 n에서 n+1로 가려면 XP {lv['base']} + {lv['step']} × (n − 1)이 필요하고, "
          f"레벨 {lv['max']}은 누적 XP {lv['xpMax']:,}이에요(그 위로는 오르지 않아요). 이름표는 5레벨마다 바뀌어요: "
          + " · ".join(t["ko"] for t in lv["titles"]) + ". "
          "홈의 하루 목표 줄(XP 아래)에 레벨이 보이고, 레슨 결과·통과 화면에 레벨업 한 줄만 나와요(새 창으로 공부를 끊지 않아요).")
        w("")
        w(f"레벨업 선물은 레벨 L에 오를 때 {lv['giftBase']} + {lv['giftStep']} × L 바이트예요. 여러 레벨이 한 번에 오르면 합해서 한 번에 줘요. "
          "업데이트 전부터 쓰던 학습자는 지나간 선물 대신 환영 선물 "
          f"min({lv['welcomeStep']} × (레벨 − 1), {lv['welcomeCap']}) 바이트를 한 번 받고, 원래 의상 8벌(캐주얼룩부터 판타지 마법사까지)은 레벨과 상관없이 살 수 있어요. "
          "졸업 가운(30일 연속)과 기본복장은 팔지 않고, 기록 보호권(200바이트, 최대 2개)은 레벨 제한이 없어요. "
          "배움(힌트·레슨·심화)은 바이트로 팔지 않아요.")
        w("")
        w(f"상점에는 탭 3개(의상 · 꾸미기 · 편집기 색)에 상품 {n_it}개가 있어요. 꾸미기는 공간(텃밭·경비실·공방)마다 하나씩, 편집기 색은 하나를 켜요. 산 것은 레벨과 상관없이 계속 가져요.")
        w("")
        w("| 레벨 | 상품 | 종류 | 가격(바이트) |")
        w("|---|---|---|---|")
        for it in sorted(lv["items"], key=lambda x: (x["level"], x["id"])):
            nm = names.get(it["id"]) or DECO_KO.get(it["id"], it["id"])
            leg = " (기존 학습자는 레벨 무관)" if it.get("legacyFree") else ""
            w(f"| {it['level']} | {cell(nm)}{leg} | {KIND_KO.get(it['kind'], it['kind'])} | {it['price']} |")
        w("")

    # ---- 게임 장치 요약
    w("## 게임 장치")
    w("")
    w("- **XP**(경험치): 레슨 첫 완료 10 (장 평가 30, 심화 15) + 실수 없음 5 + 힌트 없이 직접 작성 통과 5. "
      "다시 하기는 10 (장 평가 15), 복습 한 판 10.")
    w("- **하루 목표와 연속 기록**: 하루 목표 10·20·30 XP(기본 20)를 채운 날마다 +1. "
      "기록 보호권(200바이트, 최대 2개)이 빠진 날을 메워 줘요. 7·30·100일에 축하와 보상.")
    w("- **바이트**: 게임 속 돈. 레슨 첫 완료 10 (심화 15) + 실수 없음 5, 퀘스트, 보물상자 10, 연속 7일 50. 의상·꾸미기·편집기 색과 보호권을 사요(레벨이 오르면 선물도 받아요).")
    w("")
    w(f"### 일일 퀘스트 ({n_quests}종 중 매일 3개)")
    w("")
    w("날짜로 정해지는 뽑기라 같은 날에는 언제 열어도 같은 퀘스트가 나와요. 3개를 다 끝내면 보물상자(+10바이트).")
    w("")
    w("| 퀘스트 | 목표 | 보상(바이트) |")
    w("|---|---|---|")
    for q in d["QUESTS"]:
        note = " (복습할 문제가 없는 날은 나오지 않음)" if q["key"] == "review_item" else ""
        w(f"| {cell(q['name'])}{note} | {q['goal']} | {q['reward']} |")
    w("")
    w(f"### 배지 {n_badges}개")
    w("")
    w("얻기 전에는 회색 실루엣과 조건 문구가 보여요.")
    w("")
    w("| 배지 | 얻는 조건 |")
    w("|---|---|")
    for b in d["BADGES"]:
        w(f"| {cell(b['name'])} | {cell(b['desc'])} |")
    w("")
    w(f"### 리아 교수 의상 {n_outfits}벌")
    w("")
    w("| 의상 | 얻는 법 | 의상실 설명 |")
    w("|---|---|---|")
    for o in d["OUTFITS"]:
        if o.get("price") is not None:
            how = f"{o['price']}바이트"
        else:
            how = UNLOCK_KO.get(o.get("unlock"), cell(o.get("unlock", "-")))
        extra = " · 입으면 오류 설명이 탐정 말투로 바뀜" if o.get("voice") == "detective" else ""
        w(f"| {cell(o['name'])} | {how}{extra} | {cell(o.get('desc', ''))} |")
    w("")

    # ---- 리아 교수
    w("## 리아 교수 (문리아)")
    w("")
    w("컴퓨터공학 박사이자 현업 엔지니어 출신이라는 설정의 **가상 인물**이에요. 짙은 남색 올림머리에 청록 브릿지 한 줄, "
      "뱀 브로치가 특징이고, 「~해요」체로 차분하고 가볍게 장난치는 선배 교수 말투를 써요. 오류는 「단서」라고 불러요.")
    w("")
    faces = " · ".join(d["faceKo"][f] for f in d["faces"])
    w(f"그림은 이미지 파일 없이 SVG로 그려서, 의상 {n_outfits}벌 × 표정 {len(d['faces'])}가지({faces})를 자유롭게 조합해요. "
      "지금 그림은 **#리아_이미지_세트2**(v0.12.4~, 원본 `art/ria_set2_sheet.svg`)이고, 그 전 코드 그림 **#리아_이미지_세트1**은 `art/ria_set1/`에 보관해요.")
    w("")
    w(f'<p align="center"><img src="docs/img/ria-sheet.png" alt="리아 교수 의상 {n_outfits}벌 × 표정 {len(d["faces"])}가지 시트" width="100%"></p>')
    w("")
    w("홈 화면 아이콘:")
    w("")
    w('<img src="docs/img/icon-180.png" alt="앱 아이콘" width="72"> '
      '<img src="docs/img/icon-maskable-512.png" alt="안드로이드용 둥근 아이콘" width="72">')
    w("")

    # ---- 언어(README 머리에 있던 긴 설명)
    w("## 언어 (한국어 · English)")
    w("")
    w("v0.14.0부터 영어판이 있어요. 「한국어 / English」를 직접 고르기 전에는 열 때마다 휴대폰 언어를 따르고(한국어가 아니면 영어), "
      "시작 화면·설정에서 한 번 고르면 그 언어를 지켜요(v0.14.3, 그 전부터 쓰던 저장은 「고른 것」으로 쳐요). "
      "화면 문구, 레슨 17장(본 과정·심화·매일 도전), 텃밭(노드가 만드는 코드·쪽지·주문), 파이썬 실행 안내까지 모두 영어예요. "
      "영어 텃밭은 carrot·up·orders.txt 같은 영어 이름을 쓰고, 저장은 언어와 상관없이 같아요. 영어로 배우면 영어 장 파일을 미리 받아 두어 오프라인에서도 돼요.")
    w("")

    # ---- 출처
    to("README.md")
    w("## 출처와 독창성")
    w("")
    w("- **리아 교수**는 이 게임을 위해 새로 만든 캐릭터예요. 실존 인물의 이름·외모·경력을 따오지 않았어요.")
    w("- **레슨 문장과 예제**는 모두 새로 썼어요. 아래 두 자료는 **장 순서와 예제 주제를 정하는 참고로만** 썼고, 문장을 옮기지 않았어요.")
    w("  - Python Tutorial 3.7 — Python Software Foundation (PSF)")
    w("  - Thomas Weise, 『Programming with Python』")
    w("- 짧은 레슨 · 연속 기록 · 퀘스트라는 학습 방식만 듀오링고를 참고했고, 듀오링고의 이름 · 로고 · 캐릭터는 쓰지 않아요.")
    w("- 쓰는 도구: Pyodide (MPL-2.0), CodeMirror 6 (MIT), Bootstrap Icons의 경비실 방패 아이콘 하나 (MIT), esbuild (MIT, 빌드 때만). 소리는 Web Audio로 합성해 음원 파일이 없어요.")
    w("")

    # ---- 영어 README(v0.22.1): 한국어 README와 같은 순서, 자세한 문서는 한국어라고 알림
    to("README.en.md")
    build_en(w, d, version=version, pyodide=pyodide, n_lessons=n_lessons, n_adv=n_adv, n_items=n_items,
             n_quests=n_quests, n_badges=n_badges, n_outfits=n_outfits, n_orders=n_orders,
             n_inc_all=n_inc_all, n_inc_basic=n_inc_basic, n_proj=n_proj, lv_max=lv_max)

    # ---- 한계
    to("docs/develop.md")
    w("## 알려진 한계")
    w("")
    limits = [
        "실제 아이폰(홈 화면 앱)과 안드로이드(갤럭시, v0.14.1~)에서 판마다 확인하고 있어요. 자동 시험은 Chromium에 아이폰 17·아이폰 SE·갤럭시 S24 화면 설정을 입혀서 해요 → `docs/device-checklist.md`.",
        f"Pyodide(`pyodide@{pyodide}`)는 이 앱과 같은 사이트의 `pyodide/` 폴더에서 처음 한 번 받아요(다른 사이트에 요청하지 않아요). 그 뒤로는 휴대폰에 저장돼 비행기 모드에서도 돼요.",
        "사파리는 홈 화면에 추가하지 않은 웹사이트의 저장을 7일 동안 방문이 없으면 지울 수 있어요. 홈 화면에 추가를 안내하고, 브라우저에 저장 보존을 요청하며(`navigator.storage.persist`), 설정에 저장 내보내기·가져오기를 두었어요.",
        "서버가 없어 「숨은 시험」의 답도 앱 파일 안에 들어 있어요. 마음먹고 파일을 열어 보면 볼 수 있어요.",
        "채점은 출력과 「꼭 쓸 문법」(함수·반복·주석·elif·else 등)을 보지만, 「객체에 이름을 담았는지」처럼 값의 흐름까지는 보지 않아요(15-1, 16-1에 작은 빈틈).",
        "설정 맨 아래 「개발자 모드」(v0.11.1, 검수용): 켜면 모든 레슨·심화·매일 도전 범위·텃밭 노드가 열리고, 진행은 학습 기록과 따로 저장돼요(끄면 원래 기록으로). 누구나 켤 수 있어요.",
        "심화 채점의 남은 빈틈: SQL 문제는 JOIN·HAVING 낱말이 SQL 글자 안에 있는지만 보고(16-A1~A3), 15-A1은 starter 아래쪽을 지우고 직접 찍으면 통과하며, 14-A2는 다시 읽은 값을 꼭 쓰지 않아도, 13-A1은 정해진 답 표로도 통과해요. 일부러 꾀를 내야 하는 빈틈이라 그대로 두었어요.",
        "레슨 중간 진행은 24시간 동안만 이어서 할 수 있어요. 다른 휴대폰이나 브라우저로는 이어지지 않아요.",
        "PC에서도 열리지만 휴대폰 폭 그대로 가운데에 놓여요.",
        "영어판은 원어민 검수를 받지 않았어요. 번역과 파이썬 정확성은 자동 검사와 두 차례 검수로 맞췄지만, 어색한 표현이 남아 있을 수 있어요.",
        "영어 휴대폰에서 처음 열기, 영어 홈 화면 앱 이름(Ria & Python), 영어로 비행기 모드 쓰기는 자동 시험으로만 확인했고 실제 기기로는 아직 확인하지 않았어요.",
        "아이폰 SE처럼 작은 화면에서는 시작 화면 단추가 아래로 밀려 화면을 내려야 보여요.",
        "좁은 화면에서는 텃밭 화면의 제목이 잘려요.",
        "설정에서 언어를 바꾸면 화면을 다시 그리면서 스크롤 위치가 위로 튀어요.",
        "「홈 화면에 추가」 안내는 아이폰 사파리와 안드로이드 크롬만 있어요(삼성 인터넷 등 다른 브라우저 안내는 없음).",
        "안드로이드(갤럭시) 삼성 키보드에서 코드 입력창의 엔터가 안 먹는다는 제보가 있어요. 키보드와 상관없이 쓸 수 있게 기호 줄 맨 앞에 「↵ 줄 바꿈」 단추를 두었고, 처음 주어지는 코드는 정답 줄 수만큼 빈 줄이 미리 있어요(v0.12.2). 입력 방식 자체를 바꾸는 시도는 글자 입력을 망가뜨려 되돌렸어요(v0.12.3). 자동 시험은 Chromium에 갤럭시 화면을 입혀서 하므로 진짜 삼성 키보드의 동작은 실기기로만 확인할 수 있어요.",
    ]
    for x in limits:
        w(f"- {x}")
    w("")
    w("개발 과정과 결정 기록은 `LOG.md`, 설계는 `docs/specs/`, 작업 계획과 판정 기록은 `docs/plans/`에 있어요.")
    w("")
    files = {}
    for path, title in FILES.items():
        body = "\n".join(out[path])
        if not path.startswith("README"):
            body = body.replace('src="docs/img/', 'src="img/')
            body = (f"<!-- 이 파일은 tools/readme_gen.py가 data/ 표에서 자동으로 만든다. 손으로 고치지 말 것. -->\n"
                    f"# {title}\n\n[← README로 돌아가기](../README.md)\n\n" + body.lstrip("\n"))
        files[path] = body.rstrip("\n") + "\n"
    return files, {"lessons": n_lessons, "advanced": n_adv, "badges": n_badges, "outfits": n_outfits,
                          "quests": n_quests, "items": n_items, "version": version}


APP_URL = "https://fullcharge13.github.io/Learning-Python/"  # gh-pages 배포 주소
# 만드는 파일과 docs/ 문서 제목(README는 제목을 build에서 씀)
FILES = {"README.md": "", "README.en.md": "", "docs/curriculum.md": "장별 레슨 표",
         "docs/play.md": "배운 걸로 놀기: 텃밭 · 경비실 · 공방 · 레벨과 상점", "docs/develop.md": "개발 안내"}


def main():
    args = sys.argv[1:]
    unknown = [x for x in args if x != "--check"]
    if unknown:
        print("사용법: python3 tools/readme_gen.py [--check]  (알 수 없는 인자: %s)" % " ".join(unknown))
        sys.exit(2)
    check = "--check" in args
    files, n = build(load_data())
    summary = (f"레슨 {n['lessons']} · 심화 {n['advanced']} · 문제 {n['items']} · 퀘스트 {n['quests']} · "
               f"배지 {n['badges']} · 의상 {n['outfits']} · 판 {n['version']}")
    names = " · ".join(files)
    if check:
        bad = False
        for path, text in files.items():
            try:
                with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                    current = f.read()
            except OSError:
                current = None
            if current != text:
                bad = True
                print(f"{path}가 데이터와 어긋나요. `python3 tools/readme_gen.py`로 다시 만드세요.")
                if current is not None:
                    import difflib
                    diff = list(difflib.unified_diff(current.splitlines(), text.splitlines(),
                                                     path, "생성 결과", lineterm="", n=0))
                    print("\n".join(diff[:40]))
        if bad:
            sys.exit(1)
        print(f"README.md 최신 상태 ({summary}) — {names}")
        return
    for path, text in files.items():
        with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
            f.write(text)
    print(f"README.md 생성 ({summary}) — {names}")


if __name__ == "__main__":
    main()
