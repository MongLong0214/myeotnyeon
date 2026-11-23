// Studio Settings dialog helpers (channel-level). openSettings(tab) opens Settings and the named tab;
// sField(label) returns a locator for the visible input/textarea with that aria-label; sSave() clicks the
// dialog's Save and reports whether the dialog closed. sText() returns the visible dialog text.
var sDlgEval = (fnBody) => st.evaluate(new Function("const d=[...document.querySelectorAll('tp-yt-paper-dialog')].find(e=>e.getBoundingClientRect().width>0&&/업로드 기본 설정/.test(e.innerText)); if(!d) return null; " + fnBody));
var openSettings = async (tab) => {
  const open = await sDlgEval("return true;");
  if (!open) { await st.locator("[id*=settings]").first().click(); await new Promise(r => setTimeout(r, 4000)); }
  const ok = await st.evaluate((t) => { const d = [...document.querySelectorAll("tp-yt-paper-dialog")].find(e => e.getBoundingClientRect().width > 0 && /업로드 기본 설정/.test(e.innerText)); if (!d) return false; const x = [...d.querySelectorAll("*")].find(n => n.children.length === 0 && n.textContent.trim() === t); if (!x) return false; x.click(); return true; }, tab);
  await new Promise(r => setTimeout(r, 3000));
  return ok;
};
var sText = () => sDlgEval("return d.innerText.replace(/\\s+/g,' ');");
var sFields = () => sDlgEval("return [...d.querySelectorAll('input,textarea')].filter(e=>e.getBoundingClientRect().width>0).map(e=>(e.getAttribute('aria-label')||e.id||'')+'='+e.value);");
var sField = (label) => st.locator(`tp-yt-paper-dialog [aria-label="${label}"]`).last();
var sSave = async () => {
  const r = await sDlgEval("const b=[...d.querySelectorAll('ytcp-button,button')].find(x=>x.innerText.trim()==='저장'&&x.getBoundingClientRect().width>0); if(!b) return 'nobtn'; b.click(); return 'clicked';");
  await new Promise(r2 => setTimeout(r2, 6000));
  return { r, closed: !(await sDlgEval("return true;")) };
};
console.log("settings helpers defined");
