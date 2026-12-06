// 스프린트 정리 보고서 (F20): 오른쪽 위 인쇄·저장 아이콘.
// 저장은 브라우저 인쇄 창으로 PDF 를 만든다: 파일 이름이 될 문서 제목을 '교실-스프린트N-정리-날짜'로 바꿔 두고,
// 인쇄 창의 대상에서 "PDF로 저장"을 고르라고 알려 준다. 창을 닫으면 제목을 되돌린다.

import { byId, initTopbar, toast } from "./api.js";

initTopbar();
byId("print-report").addEventListener("click", () => window.print());
byId("save-report").addEventListener("click", () => {
  const title = document.title;
  document.title = document.querySelector(".report-actions").dataset.fileName;
  toast("인쇄 창의 대상에서 'PDF로 저장'을 골라 주세요.");
  window.addEventListener("afterprint", () => {
    document.title = title;
  }, { once: true });
  setTimeout(() => window.print(), 400);  // 알림이 먼저 보이게
});
