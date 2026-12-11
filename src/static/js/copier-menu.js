// 복합기 메뉴 (4차 F49): 복합기를 누르면 위에 말풍선 메뉴가 뜬다 — 회의록 스캔 · 스프린트 정리 뽑기.
// 메뉴 단추 규칙(WAI-ARIA menu button): 열면 첫 항목에 초점, ↑↓·Home·End 로 옮기고 Esc 는 닫고 복합기로 돌아간다.
// Tab 이나 바깥 누르기도 닫는다. 꺼진 항목(aria-disabled)도 초점은 받되 누르면 이유를 알린다.

const SCAN_MS = 800;  // 종이가 스캐너 칸으로 빨려 드는 시간 (office.css 의 scan-in 과 같다)

export function initCopierMenu({ button, menu, actions, reduced, toast }) {
  const items = () => [...menu.querySelectorAll("[role=menuitem]")];
  const isOpen = () => !menu.hidden;

  function close(focusButton = false) {
    if (!isOpen()) return;
    menu.hidden = true;
    button.setAttribute("aria-expanded", "false");
    if (focusButton) button.focus();
  }

  function open() {
    menu.hidden = false;
    button.setAttribute("aria-expanded", "true");
    items()[0]?.focus();
  }

  function move(step) {
    const list = items();
    const index = list.indexOf(document.activeElement);
    list[(index + step + list.length) % list.length].focus();
  }

  // 회의록 스캔: 복합기 위 종이가 스캐너로 빨려 든 뒤 회의록 창을 연다
  function scan() {
    if (reduced()) {
      actions.scan();
      return;
    }
    button.classList.add("scanning");
    setTimeout(() => {
      button.classList.remove("scanning");
      actions.scan();
    }, SCAN_MS);
  }

  function choose(item) {
    if (item.getAttribute("aria-disabled") === "true") {
      toast(item.title);
      return;
    }
    close();
    if (item.id === "copier-scan") scan();
    else actions.print();
  }

  button.addEventListener("click", () => (isOpen() ? close() : open()));
  button.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      open();
      if (event.key === "ArrowUp") items().at(-1).focus();
    }
  });
  menu.addEventListener("click", (event) => {
    const item = event.target.closest("[role=menuitem]");
    if (item) choose(item);
  });
  const KEYS = { ArrowDown: () => move(1), ArrowUp: () => move(-1), Home: () => items()[0].focus(),
    End: () => items().at(-1).focus(), Escape: () => close(true) };
  menu.addEventListener("keydown", (event) => {
    if (event.key === "Tab") {
      close();
      return;
    }
    const key = KEYS[event.key];
    if (!key) return;
    event.preventDefault();
    key();
  });
  document.addEventListener("pointerdown", (event) => {
    if (isOpen() && !menu.contains(event.target) && !button.contains(event.target)) close();
  });

  // 지난 스프린트·참여하지 않은 교실에서는 스캔을 끈다 (뽑기는 스프린트가 있으면 언제나)
  function update({ canScan, scanReason }) {
    const scanItem = menu.querySelector("#copier-scan");
    scanItem.setAttribute("aria-disabled", canScan ? "false" : "true");
    scanItem.title = canScan ? "회의록 파일이나 글에서 할 일을 뽑아요" : scanReason;
    if (button.disabled) close();
  }

  return { update, close };
}
