// 직접 작성 화면의 아래 줄(v0.22.1 write.js에서 나눔): 기호 줄 + 「실행」「제출」 자리, 화면 키보드 위로 올리기,
// 키보드가 열린 동안의 「간단 모드」(문제 글 접기). 편집기는 늦게 오므로 getEd()로 지금 것을 묻는다.
import { esc, icon } from "./dom.js";
import { keyboardOpen, nextBaseHeight, SYMBOL_ORDER } from "../kbd.js";
import { t } from "../i18n.js";

/** 아래 줄 HTML(foot.innerHTML에 넣음) */
export function dockHTML() {
  return `<div class="dock">
    <div class="symwrap">
      <div class="symbols" role="toolbar" aria-label="${t`기호 넣기`}">
        ${SYMBOL_ORDER.map((sy, i) => sy.act
          ? `<button class="sym word" data-s="${i}" data-act="${esc(sy.act)}"${sy.aria ? ` aria-label="${esc(sy.aria)}"` : ""}>${esc(sy.label)}</button>`
          : `<button class="sym mono" data-s="${i}" aria-label="${esc(t`${sy.aria || sy.label} 넣기`)}">${esc(sy.label)}</button>`).join("")}
      </div>
      <span class="sym-more" aria-hidden="true">›</span>
    </div>
    <div class="dock-actions">
      <button class="btn ghost" id="run">${icon("play")}<span>${t`실행`}</span></button>
      <button class="btn primary" id="submit">${icon("check")}<span>${t`제출`}</span></button>
    </div>
  </div>`;
}

/** body·foot가 그려진 뒤 부른다. st.destroyed를 본다. 돌려줌: { place, margins, setSyms, attach(ed), destroy } */
export function mountDock({ body, foot, st }) {
  let ed = null;   // attach(ed) 전까지 null
  // 화면에 고정된 머리 줄과 아래 줄(기호·실행)이 가리는 높이: 커서를 이만큼 비켜서 보이게 함
  const header = document.querySelector(".lesson-top");
  const margins = () => {
    const vh = window.visualViewport ? window.visualViewport.height : window.innerHeight;
    const top = header ? Math.max(0, header.getBoundingClientRect().bottom) : 0;
    const dockTop = foot.getBoundingClientRect().top;
    return { top: top + 8, bottom: Math.max(0, vh - dockTop) + 8 };
  };
  // ---- 기호 줄: 누를 때 입력창 초점(=화면 키보드)을 뺏지 않음 ----
  const keep = (e) => e.preventDefault();
  foot.querySelectorAll(".sym").forEach((b) => {
    b.addEventListener("mousedown", keep);
    b.addEventListener("pointerdown", keep);
    b.addEventListener("click", () => {
      if (!ed) return;
      const sy = SYMBOL_ORDER[+b.dataset.s];
      if (sy.act === "newline") ed.newline();
      else if (sy.act === "indent") ed.indent();
      else if (sy.act === "dedent") ed.dedent();
      else ed.insert(sy.ins, sy.back || 0);
    });
  });
  // 기호 줄이 화면 폭을 넘으면 오른쪽 끝에 흐림 + 화살표(끝까지 밀면 사라짐)
  const symRow = foot.querySelector(".symbols");
  const symWrap = foot.querySelector(".symwrap");
  const paintMore = () => symWrap.classList.toggle("more", symRow.scrollLeft + symRow.clientWidth < symRow.scrollWidth - 4);
  symRow.addEventListener("scroll", paintMore, { passive: true });

  // ---- 화면 키보드 위로 아래 줄 올리기 (visualViewport) ----
  // + 키보드가 열린 동안은 「간단 모드」(C30): 문제 글을 한 줄 단추로 접고 입력창이 남은 높이를 채움
  const vv = window.visualViewport;
  const qtoggle = body.querySelector("#qtoggle");
  const edBox = body.querySelector("#ed");
  let base = nextBaseHeight(null, vv ? vv.height : window.innerHeight, window.innerWidth);
  let compact = false;
  function setCompact(on, vh) {
    if (on !== compact) {
      compact = on;
      document.body.classList.toggle("kbd-compact", on);
      if (!on) {
        document.body.classList.remove("show-task");
        qtoggle.setAttribute("aria-expanded", "false");
        qtoggle.querySelector("span").textContent = t`문제 보기`;
      }
    }
    if (on) {
      const headH = header ? header.getBoundingClientRect().height : 0;
      const h = Math.max(88, Math.floor(vh - headH - foot.offsetHeight - qtoggle.offsetHeight - 32));
      edBox.style.setProperty("--edh", h + "px");
      window.scrollTo(0, 0);
      // 「문제 보기」를 열면 문제 글이 입력창 자리를 덮는 판으로 뜬다(키보드가 있으면 둘을 함께 둘 높이가 없음)
      const top = qtoggle.getBoundingClientRect().bottom + 4 + (vv ? vv.offsetTop : 0);
      const bottom = Math.max(0, window.innerHeight - foot.getBoundingClientRect().top);
      document.body.style.setProperty("--peek-top", Math.round(top) + "px");
      document.body.style.setProperty("--peek-bottom", Math.round(bottom) + "px");
    } else {
      edBox.style.removeProperty("--edh");
    }
  }
  const edFocused = () => !!ed && ed.hasFocus();
  function place() {
    const vh = vv ? vv.height : window.innerHeight;
    if (!edFocused()) base = nextBaseHeight(base, Math.max(vh, window.innerHeight), window.innerWidth);
    else if (base.width !== window.innerWidth) base = nextBaseHeight(base, window.innerHeight, window.innerWidth);
    const gap = vv ? Math.max(0, window.innerHeight - (vv.height + vv.offsetTop)) : 0;
    foot.style.transform = gap > 0 ? `translateY(${-gap}px)` : "";
    if (header) header.style.transform = vv && vv.offsetTop > 0 && compact ? `translateY(${vv.offsetTop}px)` : "";
    const open = keyboardOpen({ focused: edFocused(), vvHeight: vh, innerHeight: window.innerHeight, baseHeight: base.base });
    document.body.classList.toggle("kbd-open", open);
    setCompact(open, vh);
    paintMore();
    if (edFocused()) requestAnimationFrame(() => { if (!st.destroyed) ed.revealCursor(); });
  }
  if (vv) { vv.addEventListener("resize", place); vv.addEventListener("scroll", place); }
  window.addEventListener("resize", place);
  // 초점이 들어오고 나갈 때(키보드가 열리기 전후)도 다시 판정. 기호 줄·문제 보기 단추는 초점을 뺏지 않음
  const onFocus = () => place();
  const onBlur = () => setTimeout(() => { if (!st.destroyed) place(); }, 50);
  qtoggle.addEventListener("mousedown", keep);
  qtoggle.addEventListener("pointerdown", keep);
  qtoggle.addEventListener("click", () => {
    const show = !document.body.classList.contains("show-task");
    document.body.classList.toggle("show-task", show);
    qtoggle.setAttribute("aria-expanded", String(show));
    qtoggle.querySelector("span").textContent = show ? t`문제 접기` : t`문제 보기`;
    place();
  });
  place();

  const syms = [...foot.querySelectorAll(".sym")];
  const setSyms = (on) => syms.forEach((b) => { b.disabled = !on; });
  function attach(e) {
    ed = e;
    // 초점이 들어오고 나갈 때(키보드가 열리기 전후)도 다시 판정
    ed.view.contentDOM.addEventListener("focus", onFocus);
    ed.view.contentDOM.addEventListener("blur", onBlur);
    // 줄이 바뀔 때마다 커서 줄이 보이게
    ed.view.dom.addEventListener("keyup", () => { if (compact) ed.revealCursor(); });
    place();
  }
  function destroy() {
    if (vv) { vv.removeEventListener("resize", place); vv.removeEventListener("scroll", place); }
    window.removeEventListener("resize", place);
    foot.style.transform = "";
    if (header) header.style.transform = "";
    document.body.classList.remove("kbd-compact", "show-task");
    document.body.style.removeProperty("--peek-top");
    document.body.style.removeProperty("--peek-bottom");
    foot.classList.remove("has-dock");
    document.body.classList.remove("kbd-open");
  }
  return { place, margins, setSyms, attach, destroy };
}
