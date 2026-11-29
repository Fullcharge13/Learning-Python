// 직접 작성 문제: 입력창 + 기호 줄 + 「실행」·「제출」, 힌트 4단계, 정답 보기, 오류 설명
import { normalize, judge } from "../grade.js";
import { errorPanel, waitForClues } from "./errpanel.js";
import { dockHTML, mountDock } from "./writedock.js";
import { mountHints } from "./writehints.js";
import { riaSVG } from "../ria.js";
import { esc, icon, filesNote, chartNote } from "./dom.js";
import { mountEditor } from "./editorslot.js";
import { missingMessage } from "../shuffle.js";
import { padStarter } from "../kbd.js";
import { t } from "../i18n.js";

const SYSTEM_ERRORS = new Set(["LoadError", "WorkerError", "NotReady"]);

function stdinOf(t) { return t && t.stdin != null ? String(t.stdin) : ""; }
// 가상 파일·연습 서버(v0.4 E1·E2): 시험의 files가 문제의 files보다 앞선다. server는 문제에만.
// v0.21.0 프로젝트 공방: 시험의 rand(정해 둔 무작위, [v, a, b] 정확한 부름 칸 포함)는 손대지 않고 그대로 넘긴다
export function runEnv(item, t) {
  const files = t && t.files ? t.files : item.files;
  const env = { files: files || null, server: item.server || null };
  if (t && Array.isArray(t.rand)) env.rand = t.rand;
  return env;
}

export const DRAFT_DEBOUNCE_MS = 500;

// initial(이어 하기, v0.6.2 다): { code, hintsShown, solutionSeen, submits, hadError } — 초안·힌트·정답 보기·제출 수를 되살림.
// onState(state): 같은 모양으로 지금 상태를 알림. 초안은 DRAFT_DEBOUNCE_MS 뒤에, 힌트·정답·틀린 제출은 바로.
// (통과한 제출은 알리지 않음 — 그 뒤 상태는 레슨 쪽이 다음 문제로 넘기며 저장)
// v0.21.0 프로젝트 공방(src/ui/project.js)이 더 넘기는 것:
//   useSolution: { label, note?(auto), onUse(code) } — 정답 칸의 「정답을 입력창에 넣기」 대신 이 단추(「모범 코드에서 이어 하기」),
//                note(auto)는 정답 칸에 붙는 한 줄. auto: 세 번 틀려 저절로 열림(직접 누름이 아님)
//   onPass에는 solutionChosen(학습자가 「정답 보기」를 직접 눌렀나 — 저절로 열린 것은 false)도 넘긴다
//   (「실행」은 레슨과 같이 공개 시험 환경 그대로 — 작업 6 검토 I2: 다른 파일을 끼우면 기대 출력과 달라짐)
//   flushOnDestroy: 떠날 때 남은 초안을 onState로 바로 알림(레슨은 끄고 둠 — 그만두기가 이어 하기 기록을 지운 뒤라)
//   onPass에는 통과한 코드 code도 같이 넘긴다
export function mountWrite({ ctx, item, body, foot, onPass, onWrong, onHint, log, showCards, initial = null, onState = null,
  useSolution = null, flushOnDestroy = false }) {
  const tests = Array.isArray(item.tests) ? item.tests : [];
  const pub = tests.find((t) => t.public) || tests[0] || { stdin: "", expect: "" };
  const hints = Array.isArray(item.hints) ? item.hints : [];
  const st = { hintsShown: 0, solutionSeen: false, solutionChosen: false, submits: 0, hadError: false, busy: false, destroyed: false };
  const init = initial && typeof initial === "object" ? initial : null;
  if (init) {
    st.submits = Math.max(0, init.submits | 0);
    st.hadError = !!init.hadError;
  }
  let draftTimer = null;
  // 편집기(v0.17.0 따로 받는 묶음)는 오기 전까지 null. 그동안 코드는 시작 코드 그대로(입력할 곳이 없음)
  let ed = null;
  const startDoc = init && typeof init.code === "string" ? init.code : padStarter(item.starter || "", item.solution);
  const stateNow = () => ({ code: ed ? ed.getCode() : startDoc, hintsShown: st.hintsShown, solutionSeen: st.solutionSeen, submits: st.submits, hadError: st.hadError });
  function notify() {
    if (draftTimer) { clearTimeout(draftTimer); draftTimer = null; }
    if (!onState || st.destroyed) return;
    try { onState(stateNow()); } catch (e) { console.error(e); }
  }
  function draftChanged() {
    if (!onState) return;
    if (draftTimer) clearTimeout(draftTimer);
    draftTimer = setTimeout(() => { draftTimer = null; notify(); }, DRAFT_DEBOUNCE_MS);
  }
  // 페이지를 닫거나 숨길 때 남은 초안을 바로 남긴다
  const flushDraft = () => { if (draftTimer) notify(); };
  const onVis = () => { if (document.visibilityState === "hidden") flushDraft(); };
  window.addEventListener("pagehide", flushDraft);
  document.addEventListener("visibilitychange", onVis);
  const reduced = () => typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 문제 글 끝에 기대 출력이 그대로 붙어 있으면 아래 「기대 출력」 칸과 겹치므로 뺀다
  const exp = normalize(pub.expect);
  let task = String(item.task || "");
  if (exp && task.trimEnd().endsWith("\n" + exp)) task = task.trimEnd().slice(0, -(exp.length + 1));

  body.innerHTML = `<article class="item write">
    <button class="qtoggle" id="qtoggle" aria-expanded="false" aria-controls="taskblock">${icon("book")}<span>${t`문제 보기`}</span></button>
    <div class="task-block" id="taskblock">
      <span class="tag code-tag">${t`직접 써 보기`}</span>
      <h1 class="q">${esc(task)}</h1>
      <div class="expect">
        <p class="ex-label">${t`기대 출력`}</p>
        <pre class="out">${esc(normalize(pub.expect))}</pre>
        ${chartNote(pub.chart, t`기대 그래프`)}
        ${filesNote(runEnv(item, pub).files)}
        ${stdinOf(pub) ? `<p class="stdin-note">${icon("send")}<span>${t`입력하는 값: ${stdinOf(pub).split("\n").map((v) => `<code>${esc(v)}</code>`).join(" ")}`}</span></p>` : ""}
      </div>
    </div>
    <p class="py-chip" id="pychip" hidden></p>
    <div class="editor-box" id="ed"></div>
    <div class="help-row">
      <button class="btn ghost small" id="hint">${icon("bulb")}<span>${t`힌트 ${`<span id="hn">0</span>`}/${hints.length}`}</span></button>
      <button class="btn ghost small" id="sol">${icon("eye")}<span>${t`정답 보기`}</span></button>
    </div>
    <ol class="hints" id="hints"></ol>
    <section class="console" id="console" aria-live="polite"></section>
    <section class="solution" id="solution" hidden></section>
  </article>`;

  foot.innerHTML = dockHTML();
  foot.classList.add("has-dock");

  const consoleEl = body.querySelector("#console");
  const runBtn = foot.querySelector("#run");
  const subBtn = foot.querySelector("#submit");
  const chip = body.querySelector("#pychip");

  // ---- Python 준비 상태 ----
  function paintPy() {
    const { status, phase } = ctx.pyState();
    if (status === "ready") { chip.hidden = true; return; }
    chip.hidden = false;
    if (status === "error") {
      chip.className = "py-chip err";
      chip.innerHTML = `${t`파이썬을 받지 못했어요. 인터넷 연결을 확인해 주세요.`} <button class="link" id="pyretry">${t`다시 시도`}</button>`;
      chip.querySelector("#pyretry").addEventListener("click", () => { ctx.py.preload().catch(() => {}); });
    } else {
      chip.className = "py-chip";
      chip.innerHTML = `<span class="dot" aria-hidden="true"></span>${phase === "restart" ? t`다시 준비 중` : t`파이썬 준비 중`}`;
    }
  }
  paintPy();
  const offPy = ctx.onPy(paintPy);

  const edBox = body.querySelector("#ed");
  const dock = mountDock({ body, foot, st });

  // ---- 출력 ----
  const errorHTML = (err) => errorPanel(err, ctx.save.outfit);
  function riaLine(situation, sfx) {
    const l = ctx.say(situation);
    return `<div class="ria-row small"><div class="ria-wrap">${riaSVG({ outfit: ctx.save.outfit, face: l.face, size: 56 })}${sfx ? `<span class="sfx" aria-hidden="true">${esc(sfx)}</span>` : ""}</div><p class="bubble">${esc(l.text)}</p></div>`;
  }
  function showRunning() {
    consoleEl.innerHTML = riaLine("running", t`타닥타닥`);
  }
  function systemError(r) {
    consoleEl.innerHTML = `<div class="err-panel soft"><h3>${t`파이썬이 아직 준비되지 않았어요`}</h3>
      <p>${t`인터넷 연결을 확인하고 잠시 뒤 다시 눌러 주세요. 이번 실행은 제출 횟수에 들어가지 않아요.`}</p>
      <p class="err-orig mono" lang="en">${esc(r.error.type)}: ${esc(r.error.msg || "")}</p></div>`;
  }
  // 편집기가 오기 전에는 「실행」「제출」·기호 줄을 꺼 둔다(누를 곳이 없음)
  function setBusy(b) {
    st.busy = b;
    runBtn.disabled = b || !ed;
    subBtn.disabled = b || !ed;
    subBtn.setAttribute("aria-busy", String(b));
  }

  async function doRun() {
    if (st.busy || !ed) return;
    setBusy(true);
    ed.markLine(null);
    showRunning();
    try {
      const r = await ctx.py.run(ed.getCode(), stdinOf(pub), item.require || [], runEnv(item, pub));
      if (st.destroyed) return; // 화면을 떠난 뒤 도착한 결과는 버림
      if (r.error && SYSTEM_ERRORS.has(r.error.type)) { systemError(r); return; }
      const out = normalize(r.stdout);
      let html = `<p class="ex-label">${t`실행 결과`}</p><pre class="out${out ? "" : " empty"}">${out ? esc(out) : t`(출력 없음)`}</pre>${chartNote(r.charts)}`;
      if (r.error) {
        st.hadError = true;
        ed.markLine(r.error.line);
        ctx.sound.play("error");
        await waitForClues(consoleEl);
        if (st.destroyed) return;
        html += errorHTML(r.error) + riaLine("error", t`어라?`);
      }
      consoleEl.innerHTML = html;
    } finally { if (!st.destroyed) setBusy(false); }
  }

  async function doSubmit() {
    if (st.busy || !ed) return;
    setBusy(true);
    ed.markLine(null);
    showRunning();
    try {
      const code = ed.getCode();
      const results = [];
      for (const t of tests) {
        const r = await ctx.py.run(code, stdinOf(t), item.require || [], runEnv(item, t));
        if (st.destroyed) return;
        if (r.error && SYSTEM_ERRORS.has(r.error.type)) { systemError(r); return; }
        results.push(r);
        if (r.error || r.timeout) break; // 오류는 첫 번째만 보여 줌
      }
      const v = judge(results, tests);
      st.submits++;
      log({ pass: v.pass });
      if (v.pass) {
        consoleEl.innerHTML = `<p class="pass-line">${icon("check")}${t`시험 ${tests.length}개 모두 통과`}</p>`;
        onPass({ solutionSeen: st.solutionSeen, hintUsed: st.hintsShown > 0, hadError: st.hadError, firstSubmit: st.submits === 1, code, solutionChosen: st.solutionChosen });
        return;
      }
      onWrong();
      const r = results[v.failedIndex] || {};
      let html = "";
      // 상태 처리(정답 자동 펼침·저장 알림)는 오류 안내를 기다리기 전에 끝낸다. 기다림은 카드 그리기만(v0.17.0)
      if (r.error) {
        st.hadError = true;
        ed.markLine(r.error.line, false);
        ctx.sound.play("error");
      }
      if (st.submits >= 3 && !st.solutionSeen) hk.revealSolution(true);
      notify();
      if (r.error) {
        await waitForClues(consoleEl);
        if (st.destroyed) return;
        html = (normalize(r.stdout) ? `<p class="ex-label">${t`실행 결과`}</p><pre class="out">${esc(normalize(r.stdout))}</pre>` : "") + chartNote(r.charts) + errorHTML(r.error) + riaLine("error", t`어라?`);
      } else if (v.reason === "chart") {
        // 출력은 맞고 그래프가 다름(v0.5 E3): 쉬운 말 + 기대 그래프와 내 그래프
        ctx.sound.play("wrong");
        const tc = tests[v.failedIndex];
        html = `<div class="err-panel soft"><h3>${icon("cross")}${esc(v.chartWhy)}</h3>${tc.public ? "" : `<p>${t`숨은 시험 ${v.failedIndex + 1}번에서 그래프가 달라요.`}</p>`}</div>`
          + (tc.public ? `<div class="chart-diff">${chartNote(tc.chart, t`기대 그래프`)}${chartNote(r.charts, t`내 그래프`)}</div>` : chartNote(r.charts, t`내 그래프`))
          + riaLine("wrong");
      } else if (v.reason === "missing") {
        ctx.sound.play("wrong");
        html = `<div class="err-panel soft"><h3>${icon("cross")}${t`조건이 하나 남았어요`}</h3><p>${t`${esc(missingMessage(r.missing))} 같은 결과를 그 방법으로 만들어 볼까요?`}</p></div>` + riaLine("wrong");
      } else {
        ctx.sound.play("wrong");
        if (v.publicDiff) {
          html = `<div class="diff"><div><p class="ex-label">${t`기대 출력`}</p><pre class="out">${esc(v.publicDiff.expected)}</pre></div>
            <div><p class="ex-label bad">${t`내 출력`}</p><pre class="out bad">${v.publicDiff.actual ? esc(v.publicDiff.actual) : t`(출력 없음)`}</pre></div></div>
            <p class="result-explain">${icon("cross")}${t`출력이 기대 출력과 달라요. 띄어쓰기와 기호까지 한 글자씩 비교해 봐요.`}</p>`;
        } else {
          const tc = tests[v.failedIndex];
          const inp = stdinOf(tc);
          // 「…에서/…일 때」와 뒷말은 한 문장이라 경우마다 문장째 옮긴다
          const no = v.failedIndex + 1;
          const why = inp ? t`입력값이 ${esc(inp.split("\n").join(", "))}일 때 기대한 출력과 달라요. 입력이 바뀌어도 맞는 코드인지 확인해 봐요.`
            : tc && tc.files ? t`파일 내용이 다른 숨은 시험 ${no}번에서 기대한 출력과 달라요. 입력이 바뀌어도 맞는 코드인지 확인해 봐요.`
            : t`숨은 시험 ${no}번에서 기대한 출력과 달라요. 입력이 바뀌어도 맞는 코드인지 확인해 봐요.`;
          html = `<div class="err-panel soft"><h3>${icon("cross")}${t`다른 경우에서 결과가 달라요`}</h3><p>${why}</p></div>`;
        }
        html += riaLine("wrong");
      }
      html = `<p class="submit-count">${t`제출 ${st.submits}번째 · 시험 ${tests.length}개 중 ${v.failedIndex}개 통과`}</p>` + html;
      consoleEl.innerHTML = html;
      // 틀린 까닭이 보이도록 설명 쪽으로 이동
      const room = window.innerHeight - 80 - 160; // style.css의 scroll-margin 위·아래와 같은 값
      consoleEl.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: consoleEl.offsetHeight < room ? "end" : "start" });
    } finally { if (!st.destroyed) setBusy(false); }
  }

  const hk = mountHints({ body, item, hints, st, init, showCards, useSolution, onHint, consoleEl, riaLine, notify, getEd: () => ed });

  runBtn.addEventListener("click", doRun);
  subBtn.addEventListener("click", doSubmit);

  // ---- 편집기 끼우기(v0.17.0): 오기 전에는 시작 코드 글자 + 「준비 중」, 단추·기호 줄은 꺼 둠 ----
  dock.setSyms(false);
  setBusy(false);
  mountEditor(edBox, {
    doc: startDoc, label: t`코드 입력창. 여기에 Python 코드를 써요`, margins: dock.margins, onChange: draftChanged,
  }).then((e) => {
    if (st.destroyed) { e.destroy(); return; }
    ed = e;
    dock.setSyms(true);
    setBusy(st.busy);
    dock.attach(ed);   // 초점·커서 줄 따라가기를 달고 다시 판정(place)
  });

  return () => {
    if (flushOnDestroy && draftTimer) notify();
    st.destroyed = true;
    if (draftTimer) { clearTimeout(draftTimer); draftTimer = null; }
    window.removeEventListener("pagehide", flushDraft);
    document.removeEventListener("visibilitychange", onVis);
    offPy();
    dock.destroy();
    if (ed) ed.destroy();
  };
}
