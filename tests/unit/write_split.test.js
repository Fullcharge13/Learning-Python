// v0.22.1 write.js 나누기: 직접 작성 화면을 네 파일로 나눈다(동작은 그대로).
// - errpanel.js: 오류 설명 칸(텃밭·경비실·콘솔도 같이 씀)
// - writedock.js: 기호 줄 + 화면 키보드 위치 맞추기
// - writehints.js: 힌트 4단계 + 정답 보기
// 파일 하나는 300줄을 넘지 않는다(프로젝트 원칙).
import "./_guard_index.js";
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as errpanel from "../../src/ui/errpanel.js";
import * as dock from "../../src/ui/writedock.js";
import * as hintsMod from "../../src/ui/writehints.js";
import * as write from "../../src/ui/write.js";

test("나눈 파일이 약속한 이름을 내보낸다", () => {
  assert.equal(typeof errpanel.errorPanel, "function");
  assert.equal(typeof errpanel.waitForClues, "function");
  assert.equal(typeof dock.mountDock, "function");
  assert.equal(typeof dock.dockHTML, "function");
  assert.equal(typeof hintsMod.mountHints, "function");
  assert.equal(typeof write.mountWrite, "function");
  assert.equal(typeof write.runEnv, "function");
});

test("오류 설명 칸은 write.js가 아니라 errpanel.js에만 있다", () => {
  assert.equal(write.errorPanel, undefined);
  assert.equal(write.waitForClues, undefined);
});

test("오류 설명 칸은 종류·줄 번호를 보여 주고 글자를 이스케이프한다", () => {
  const html = errpanel.errorPanel({ type: "NameError", msg: "name '<b>' is not defined", line: 2 }, "basic");
  assert.match(html, /NameError/);
  assert.match(html, /&lt;b&gt;/);
  assert.doesNotMatch(html, /<b>'/);
});

test("기호 줄 HTML에 실행·제출 단추와 기호 단추가 있다", () => {
  const html = dock.dockHTML();
  assert.match(html, /id="run"/);
  assert.match(html, /id="submit"/);
  assert.match(html, /class="sym /);
});

test("write 관련 파일은 모두 300줄 이하", () => {
  for (const f of ["write.js", "errpanel.js", "writedock.js", "writehints.js"]) {
    const n = readFileSync(new URL("../../src/ui/" + f, import.meta.url), "utf8").split("\n").length;
    assert.ok(n <= 300, `${f}: ${n}줄`);
  }
});
