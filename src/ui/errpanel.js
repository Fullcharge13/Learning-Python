// 실행 오류 설명 칸(v0.22.1 write.js에서 나눔). 직접 작성·텃밭·경비실·콘솔이 같이 쓴다
import { explain, hasErrorData, ensureErrorData } from "../grade.js";
import { esc, icon } from "./dom.js";
import { t, lang } from "../i18n.js";

/** 오류 카드를 그리기 전에 부른다(v0.17.0). 오류 안내 묶음이 아직 안 왔으면 el에 「단서 찾는 중…」을 보이고 기다린다.
 *  받기가 실패해도 끝난다(그때 errorPanel은 종류·줄 번호만 있는 간단 카드를 그림). */
export async function waitForClues(el) {
  if (hasErrorData()) return;
  if (el) el.innerHTML = `<p class="ed-msg" role="status"><span class="dot" aria-hidden="true"></span>${t`단서 찾는 중…`}</p>`;
  await ensureErrorData();
}

/** 실행 오류 설명 칸(원래 오류 + 줄 + 한국어 설명). 텃밭 화면(v0.10)도 같이 쓴다 */
// over({ title, text }, 선택): 화면 전용 설명(예: 텃밭 gardenExplain)이 있으면 일반 설명 대신 쓴다
// opts: explain()에 그대로 넘김(경비실이 그 사건 시작 코드의 이름 목록 starterNames를 넘긴다)
export function errorPanel(err, outfit, over = null, opts = {}) {
  const ex = over ? { title: over.title, body: over.text } : explain(err, outfit, opts);
  const orig = err.type === "Timeout" ? `Timeout: ${t`3초 안에 끝나지 않음`}`
    : `${err.type}${err.msg ? ": " + err.msg : ""}`;
  // 앱이 만든 한국어 오류 문구(차트 등)는 일반 설명보다 먼저 그대로 보여 준다
  const own = !over && /[가-힣]/.test(err.msg || "") ? `<p class="err-own">${esc(err.msg)}</p>` : "";
  return `<div class="err-panel">
      <p class="err-orig mono" lang="en">${esc(orig)}${err.line ? ` <span lang="${lang()}">(${t`${err.line}번째 줄`})</span>` : ""}</p>
      <h3>${icon("cross")}${esc(ex.title)}</h3>
      ${own}<p>${esc(ex.body)}</p>
    </div>`;
}
