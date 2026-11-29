<!-- 이 파일은 tools/readme_gen.py가 data/ 표에서 자동으로 만든다. 손으로 고치지 말 것. -->
# 리아와 파이썬! v0.22.1

**한국어** | [English](README.en.md)

리아 교수와 하루 5~10분, 휴대폰 브라우저에서 Python을 첫 코드부터 데이터 시각화까지 배우는 무료 학습 웹앱이에요. 설치 없이 브라우저 안에서 코드가 실행되고 바로 채점돼요.

**▶ [앱 바로 열기](https://fullcharge13.github.io/Learning-Python/)** · 무료 · 회원가입 없음 · 한국어 / English

> **English** — *Ria & Python!* is a free Python course for your phone: 17 chapters from your first `print` to data charts, in 5–10 minute lessons with real code you run right in the browser. [Open the app](https://fullcharge13.github.io/Learning-Python/) — it follows your phone's language, and you can switch under *Settings → Language*.

<p align="center"><img src="docs/img/card-01.png" alt="카드 1: 하루 10분, 폰으로 배우는 파이썬 — 홈 화면과 리아 교수" width="100%"></p>
<p align="center"><img src="docs/img/card-02.png" alt="카드 2: 진짜 코드를 쓰고 바로 채점 — 17장 · 레슨 136 · 문제 1,025" width="49%"> <img src="docs/img/card-03.png" alt="카드 3: 파이의 텃밭(주문 29개)과 경비실(보안 사건 60개)" width="49%"><br><img src="docs/img/card-04.png" alt="카드 4: 프로젝트 공방 작품 5개와 레벨·상점(의상 13벌)" width="49%"> <img src="docs/img/card-05.png" alt="카드 5: 지금 바로 시작 — 주소와 홈 화면에 추가 방법" width="49%"></p>

## 한눈에 보기

- **배우기**: 17장 · 레슨 85개 · 심화 레슨 51개 · 문제 1025개
- **놀며 익히기**: 텃밭 주문 29개 · 경비실 보안 사건 60개 · 공방 작품 5개
- **꾸준히**: 레벨 1~30 · 일일 퀘스트 7종 · 배지 20개 · 리아 교수 의상 13벌
- **서버 없음**: 파이썬 실행은 브라우저 안의 Pyodide(`314.0.7`)가 맡고, 진도는 휴대폰 안에만 저장돼요.
- **판**: v0.22.1 (앱 시작 화면의 판 번호, `LOG.md`와 같음)

## 배우는 것

1장 첫 코드 · 2장 변수와 표현식 · 3장 조건문 · 4장 함수 · 5장 반복문 · 6장 문자열 다루기 · 7장 리스트 · 8장 딕셔너리 · 9장 튜플과 집합 · 10장 예외 처리 · 11장 파일 · 12장 정규표현식 · 13장 네트워크 기초 · 14장 웹 API와 JSON · 15장 객체지향 · 16장 데이터베이스와 SQL · 17장 데이터 시각화

한 레슨은 개념 카드 → 터치 문제 → 직접 코드 쓰기 → 틀린 문제 다시 풀기 순서예요. 장 평가를 통과하면 그 장의 심화 레슨이 열려요. → [장별 레슨 표 전체 보기](docs/curriculum.md)

## 배운 걸로 놀기

| 공간 | 하는 일 |
|---|---|
| 🌱 [파이의 텃밭](docs/play.md#파이의-텃밭-v010) | 노드를 이어 만든 진짜 파이썬 코드로 뱀 파이를 움직여 리아 교수의 주문 29개를 해내요 |
| 🛡️ [경비실](docs/play.md#경비실-v015) | 가상 해커 크로우의 공격을 경비 코드로 막으며 보안 개념을 익혀요 (기본 45 + 응용 15) |
| 🛠️ [프로젝트 공방](docs/play.md#프로젝트-공방-v021) | 가위바위보부터 날씨 카드까지 작은 프로그램 5개를 단계별로 직접 만들어요 |
| ⭐ [레벨과 상점](docs/play.md#레벨과-상점-v022) | 레벨 1~30, 레벨업 선물 바이트로 의상 · 꾸미기 · 편집기 색을 사요 |

## 시작하기

1. 휴대폰에서 **[앱 열기](https://fullcharge13.github.io/Learning-Python/)**
2. 앱처럼 두기: 아이폰은 사파리 → 공유 → 「홈 화면에 추가」, 안드로이드는 크롬 메뉴(⋮) → 「홈 화면에 추가」
3. 한 번 열면 오프라인에서도 돼요. 진도는 그 휴대폰에만 저장되니, 바꾸기 전에는 설정의 「저장 내보내기」로 옮겨요.

## 개발자용

이 저장소는 앱의 **소스 코드**예요. 자주 쓰는 명령:

```sh
npm install            # 처음 한 번: 개발 도구 받기
python3 tools/dev.py   # 개발하면서 열어 보기 (http://127.0.0.1:8765/dev/)
python3 build.py       # 배포 파일(dist/) 만들기
npm test               # 단위 시험
```

실행 방법 전체 · 시험 도구 · 폴더 구조 · 알려진 한계는 [개발 안내](docs/develop.md)에, 판마다 바뀐 것은 `LOG.md`에 있어요.

## 출처와 독창성

- **리아 교수**는 이 게임을 위해 새로 만든 캐릭터예요. 실존 인물의 이름·외모·경력을 따오지 않았어요.
- **레슨 문장과 예제**는 모두 새로 썼어요. 아래 두 자료는 **장 순서와 예제 주제를 정하는 참고로만** 썼고, 문장을 옮기지 않았어요.
  - Python Tutorial 3.7 — Python Software Foundation (PSF)
  - Thomas Weise, 『Programming with Python』
- 짧은 레슨 · 연속 기록 · 퀘스트라는 학습 방식만 듀오링고를 참고했고, 듀오링고의 이름 · 로고 · 캐릭터는 쓰지 않아요.
- 쓰는 도구: Pyodide (MPL-2.0), CodeMirror 6 (MIT), Bootstrap Icons의 경비실 방패 아이콘 하나 (MIT), esbuild (MIT, 빌드 때만). 소리는 Web Audio로 합성해 음원 파일이 없어요.
