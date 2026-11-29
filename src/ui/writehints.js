// 직접 작성 화면의 힌트 4단계 + 정답 보기(v0.22.1 write.js에서 나눔). 상태는 write.js의 st를 함께 쓴다.
import { esc, icon, codeBlock } from "./dom.js";
import { t } from "../i18n.js";

/** init(이어 하기)가 있으면 보던 힌트·정답을 다시 펼친다. 돌려줌: { revealSolution(auto) } */
export function mountHints({ body, item, hints, st, init, showCards, useSolution, onHint, consoleEl, riaLine, notify, getEd }) {
  const hintBtn = body.querySelector("#hint");
  const hintList = body.querySelector("#hints");
  function showHint() {
    if (st.hintsShown >= hints.length) return;
    const i = st.hintsShown;
    if (i === 0) onHint();
    // 리아 반응(힌트 대사, 상황별 직전 줄은 ctx.say가 피함)
    consoleEl.innerHTML = riaLine("hint", "");
    paintHint(i);
    // 새 힌트 바로 아래의 리아 반응까지 보이게(아래 줄에 가리지 않도록 scroll-margin 적용)
    consoleEl.scrollIntoView({ block: "nearest" });
    notify();
  }
  function paintHint(i) {
    st.hintsShown = i + 1;
    const h = hints[i];
    const isCode = i === hints.length - 1 && /[()"=]/.test(h);
    const li = document.createElement("li");
    li.className = "hint";
    li.innerHTML = `<span class="hint-no">${t`힌트 ${i + 1}`}</span>${isCode ? codeBlock(h) : `<p>${esc(h)}</p>`}${i === 1 && showCards ? `<button class="link" data-cards>${t`개념 카드 다시 보기`}</button>` : ""}`;
    hintList.appendChild(li);
    const cb = li.querySelector("[data-cards]");
    if (cb) cb.addEventListener("click", showCards);
    body.querySelector("#hn").textContent = String(st.hintsShown);
    if (st.hintsShown >= hints.length) hintBtn.disabled = true;
  }
  hintBtn.addEventListener("click", showHint);

  const solEl = body.querySelector("#solution");
  function revealSolution(auto) {
    if (!st.solutionSeen) onHint();
    if (!auto) st.solutionChosen = true;
    paintSolution(auto);
    if (!auto) { solEl.scrollIntoView({ block: "nearest" }); notify(); }
  }
  function paintSolution(auto) {
    st.solutionSeen = true;
    solEl.hidden = false;
    solEl.innerHTML = `<h2>${auto ? t`세 번 제출했으니 정답을 같이 볼까요?` : t`정답과 해설`}</h2>
      ${codeBlock(item.solution || "")}
      ${item.explain ? `<p>${esc(item.explain)}</p>` : ""}
      ${useSolution && useSolution.note ? `<p class="sol-note">${icon("xp")}<span>${esc(useSolution.note(auto))}</span></p>` : ""}
      ${useSolution ? `<button class="btn ghost small" id="pj-usesol">${esc(useSolution.label)}</button>`
        : `<button class="btn ghost small" id="usesol">${t`정답을 입력창에 넣기`}</button>`}`;
    if (useSolution) {
      solEl.querySelector("#pj-usesol").addEventListener("click", () => { if (!st.busy && !st.destroyed) useSolution.onUse(item.solution || ""); });
    } else {
      solEl.querySelector("#usesol").addEventListener("click", () => { const ed = getEd(); if (ed) { ed.setCode(item.solution || ""); ed.focus(); } });
    }
    body.querySelector("#sol").disabled = true;
  }
  body.querySelector("#sol").addEventListener("click", () => revealSolution(false));

  // 이어 하기: 보던 힌트·정답을 다시 펼친다(개념 점수 표시는 이미 레슨 쪽에 남아 있어 다시 부르지 않음)
  if (init) {
    const n = Math.min(hints.length, Math.max(0, init.hintsShown | 0));
    for (let i = 0; i < n; i++) paintHint(i);
    if (init.solutionSeen) paintSolution(st.submits >= 3);
  }

  return { revealSolution };
}
