// 스프린트 정리 보고서 (F20): 인쇄·PDF 저장 단추. 브라우저 인쇄 창에서 "PDF 로 저장"을 고르면 파일로 남는다.

import { byId, initTopbar } from "./api.js";

initTopbar();
byId("print-report").addEventListener("click", () => window.print());
