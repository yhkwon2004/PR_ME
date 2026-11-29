// 겹쳐 여는 창(크게 보기 · 목차): 여는 동안 같은 주소의 기록을 하나 더 두어, 휴대폰의 뒤로 가기 몸짓 · 브라우저의 뒤로 가기가
// 페이지를 떠나지 않고 그 창만 닫게 한다. 단추 · Esc로 닫으면 그 기록을 되돌린다(그때 오는 popstate는 이 창의 것이라 버린다).

// 되돌리는 중인 기록(history.back()을 불렀고 popstate를 기다린다) — 그동안의 이동은 되돌림이 끝난 뒤에(site.js navigate)
let pending = null;
export const overlaySettled = () => pending;

// key: history.state에 남기는 표시 이름('lb' · 'ix')
export function overlayHistory(key) {
  let wait = null; // { done } — 우리가 부른 history.back()의 popstate를 기다리는 중
  const finish = () => {
    const w = wait;
    wait = null;
    w?.done();
  };
  return {
    opened() {
      if (history.state?.[key]) return;
      try {
        history.pushState({ ...history.state, [key]: 1 }, '');
      } catch {
        // 기록을 더 쌓을 수 없으면(드물다) 뒤로 가기 처리 없이 연다
      }
    },
    // how: 'ui'(단추 · Esc · 바깥 누르기 — 기록을 되돌린다) · 'leave'(다른 주소로 가며 닫는다 — 기록은 표시만 지운다) ·
    // 'history'(뒤로 가기로 닫혔다 — 이미 되돌아갔다). 돌려주는 약속은 기록이 제자리로 돌아온 뒤에 끝난다
    closed(how = 'ui') {
      if (!history.state?.[key] || how === 'history') return Promise.resolve();
      if (how === 'leave') {
        history.replaceState({ ...history.state, [key]: 0 }, '');
        return Promise.resolve();
      }
      if (wait) return pending;
      pending = new Promise((done) => {
        wait = { done };
        history.back();
        // popstate가 오지 않으면(드물다) 기다리지 않는다
        setTimeout(() => wait?.done === done && finish(), 600);
      }).then(() => {
        pending = null;
      });
      return pending;
    },
    // popstate마다 먼저 묻는다: 이 창이 처리했으면 true(주소 처리는 하지 않는다)
    pop(isOpen, close) {
      if (wait) {
        finish();
        return true;
      }
      if (isOpen) {
        close();
        return true;
      }
      return false;
    },
  };
}
