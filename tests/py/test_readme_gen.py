"""README 생성기(tools/readme_gen.py): 심화 레슨(v0.7)을 장 표에 「심화」로 넣고 머리말에 개수를 적는다."""
import copy
import functools
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import readme_gen  # noqa: E402


@functools.lru_cache(maxsize=1)
def _data():
    return readme_gen.load_data()


def _adv(n, k):
    return {"id": "%d-A%d" % (n, k), "chapter": n, "isAdvanced": True, "title": "심화 제목 %d" % k,
            "goal": "심화 목표 %d" % k,
            "items": [{"type": "choice", "concept": "print"},
                      {"type": "write", "concept": "print", "task": "심화 과제 %d-%d\n둘째 줄" % (n, k)}]}


def _with_adv(chapters=(1,)):
    d = copy.deepcopy(_data())
    for ch in d["chapters"]:
        ch["advanced"] = [_adv(ch["chapter"]["id"], k) for k in (1, 2, 3)] if ch["chapter"]["id"] in chapters else []
    return d


def test_loader_reads_advanced_key():
    d = _data()
    assert all("advanced" in ch and isinstance(ch["advanced"], list) for ch in d["chapters"])


def _all(d):
    """build는 {경로: 글} 묶음과 개수를 돌려준다(v0.22.1 README 정리: 큰 표는 docs/로)"""
    files, n = readme_gen.build(d)
    return files, n


def test_advanced_rows_and_counts():
    d = _with_adv((1, 2))
    files, n = _all(d)
    cur, readme = files["docs/curriculum.md"], files["README.md"]
    assert n["advanced"] == 6
    assert "| 1-A1 | 심화 제목 1 **(심화)** | 심화 목표 1 | 심화 과제 1-1 |" in cur
    assert "| 2-A3 | 심화 제목 3 **(심화)** |" in cur
    lessons = sum(len(ch["lessons"]) for ch in d["chapters"])
    assert "레슨 %d개 · 심화 레슨 6개 ·" % lessons in readme
    assert "## 레슨 %d개 + 심화 6개" % lessons in cur
    # 심화 줄은 그 장의 본 과정 레슨 다음
    i5, ia = cur.index("| 1-5 |"), cur.index("| 1-A1 |")
    assert i5 < ia < cur.index("### 2장")


def test_no_advanced_keeps_old_wording():
    d = _with_adv(())
    files, n = _all(d)
    assert n["advanced"] == 0
    for text in files.values():
        assert "심화 레슨 0개" not in text and "**(심화)**" not in text
    lessons = sum(len(ch["lessons"]) for ch in d["chapters"])
    assert "## 레슨 %d개\n" % lessons in files["docs/curriculum.md"]


# ---- v0.22.1 README 정리: README는 소개용으로 짧게, 큰 표는 docs/ 세 문서로

DOCS = ("docs/curriculum.md", "docs/play.md", "docs/develop.md")


def test_files_are_readme_and_three_docs():
    files, _ = _all(_data())
    assert set(files) == {"README.md", "README.en.md", *DOCS}


def test_readme_is_short():
    files, _ = _all(_data())
    n = files["README.md"].count("\n")
    assert n <= 120, "README %d줄" % n


def test_readme_links_point_to_docs_that_exist():
    import re
    files, _ = _all(_data())
    links = set(re.findall(r"\]\((docs/[a-z]+\.md)(?:#[^)]*)?\)", files["README.md"]))
    assert links == set(DOCS), links


def test_every_lesson_and_incident_is_in_docs():
    d = _data()
    files, _ = _all(d)
    cur, play = files["docs/curriculum.md"], files["docs/play.md"]
    for ch in d["chapters"]:
        for l in ch["lessons"] + ch.get("advanced", []):
            assert "| %s |" % l["id"] in cur, l["id"]
    for i in d["GUARD"]["incidents"]:
        assert "| %s |" % i["id"] in play, i["id"]
    # README에는 큰 표가 없다
    assert "| 1-1 |" not in files["README.md"] and "| G1 |" not in files["README.md"]


def test_docs_images_are_relative_to_docs():
    files, _ = _all(_data())
    for path in DOCS:
        assert 'src="docs/img/' not in files[path], path


def test_readme_intro_has_no_other_brand_name():
    files, _ = _all(_data())
    first = files["README.md"].split("## ", 1)[0]
    assert "듀오링고" not in first and "Duolingo" not in first


# ---- v0.22.1 영어 README(README.en.md): 같은 순서의 짧은 영어 소개 + 영어 카드뉴스 5장

def test_english_readme_is_short_and_has_no_hangul():
    import re
    files, _ = _all(_data())
    en = files["README.en.md"]
    assert en.count("\n") <= 120
    body = "\n".join(l for l in en.split("\n") if "[한국어](README.md)" not in l)   # 언어 전환 줄만 예외
    assert not re.search(r"[가-힣]", body), re.findall(r".{0,20}[가-힣]+.{0,20}", body)[:5]


def test_readmes_link_each_other():
    files, _ = _all(_data())
    assert "[English](README.en.md)" in files["README.md"].split("\n## ", 1)[0]
    assert "[한국어](README.md)" in files["README.en.md"].split("\n## ", 1)[0]


def test_english_readme_uses_english_cards_that_exist():
    import re
    files, _ = _all(_data())
    imgs = re.findall(r'src="(docs/img/[^"]+)"', files["README.en.md"])
    assert imgs == ["docs/img/card-en-0%d.png" % i for i in range(1, 6)]
    for f in imgs:
        assert os.path.exists(os.path.join(ROOT, f)), f


def test_english_readme_uses_english_titles_and_same_counts():
    d = _data()
    files, n = _all(d)
    en = files["README.en.md"]
    assert "Ch 1 " + d["chapters"][0]["titleEn"] in en
    assert d["chapters"][-1]["titleEn"] in en
    assert "%d lessons" % n["lessons"] in en and "{:,} questions".format(n["items"]) in en
    # 자세한 문서는 한국어라고 알려 준다
    assert en.count("(in Korean)") >= 3


def test_korean_readme_has_no_english_blurb():
    # 영어 소개는 README.en.md에만(한국어 README에는 「English」 링크만)
    files, _ = _all(_data())
    assert "> **English**" not in files["README.md"]
    assert "Open the app" not in files["README.md"]
