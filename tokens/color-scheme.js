/* ux-baseline 색 모드 전환 — npx ux-baseline update 가 다시 쓴다.
   <head> 안, tokens.css 앞에 동기 스크립트로 불러온다: <script src="color-scheme.js"></script>
   - 저장한 선택(localStorage "ux-baseline:color-scheme" = "light" | "dark")을 화면을 그리기 전에 <html data-color-scheme> 로 적용한다
     → 새로 고칠 때 밝은 화면이 잠깐 보였다가 다크로 바뀌는 깜빡임이 없다.
   - 선택이 없으면("system") 속성을 두지 않는다 → tokens.css 의 @media (prefers-color-scheme: dark) 가 시스템 설정을 따른다.
   - 선명한 화면(<html data-theme="high-contrast">)은 이 스크립트와 따로 켜고 끄며, 켜져 있으면 다크보다 우선한다.
   API: uxbColorScheme.get() → "light" | "dark" | "system"
        uxbColorScheme.set("light" | "dark" | "system")
        uxbColorScheme.resolved() → 지금 실제로 보이는 모드 "light" | "dark" */
(function () {
  var KEY = "ux-baseline:color-scheme";
  var root = document.documentElement;
  function read() {
    try {
      var v = localStorage.getItem(KEY);
      return v === "light" || v === "dark" ? v : "system";
    } catch (e) {
      return "system";
    }
  }
  function apply(v) {
    if (v === "system") root.removeAttribute("data-color-scheme");
    else root.setAttribute("data-color-scheme", v);
  }
  apply(read());
  window.uxbColorScheme = {
    get: read,
    set: function (v) {
      if (v !== "light" && v !== "dark") v = "system";
      try {
        if (v === "system") localStorage.removeItem(KEY);
        else localStorage.setItem(KEY, v);
      } catch (e) { /* 저장소를 못 쓰면 이번 페이지에만 적용 */ }
      apply(v);
    },
    resolved: function () {
      var v = read();
      if (v !== "system") return v;
      return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
  };
})();
