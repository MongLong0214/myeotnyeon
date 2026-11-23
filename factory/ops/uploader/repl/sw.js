/* switchTo(handle): switch the active YouTube identity and prove it on the Studio dashboard.
   Steps: channel_switcher -> click the account row with @handle -> load youtube.com -> open
   studio.youtube.com/channel/<id> -> require URL channel id AND #entity-name to match. One retry, then false.
   Returns true/false (callers that only test truthiness keep working); details in switchTo.last.
   Loaded by restart_all.sh with newlines stripped, so no line comments in this file. */
var SW_CHANNELS = {
  "몇년나옴": ["UCw5vw6Yf-tV9klm05p-0O0A", "철컹철컹"],
  "guessthesentence": ["UCSCDifMQsFnajHCOrr5YITg", "Guess The Sentence"],
  "nannenderu": ["UC31gC7rrhZbZJgCZHhk7EEA", "何年出る 判決クイズ"],
  "beastclashtoon": ["UC7oNve8s4AOcQokpnvZUjtA", "Beast Clash"],
  "bodyinside_kr": ["UCla8gYyh62a2g8UYTxkSV1w", "Body Inside"]
};
var switchTo = async (handle) => {
  const want = SW_CHANNELS[handle];
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const tries = [];
  if (!want) { switchTo.last = { handle, stop: "unknown handle" }; return false; }
  for (let attempt = 1; attempt <= 2; attempt++) {
    await st.goto("https://www.youtube.com/channel_switcher"); await wait(8000);
    const clicked = await st.evaluate((h) => { const e = [...document.querySelectorAll("ytd-account-item-renderer")].find(x => (x.innerText || "").includes("@" + h)); if (!e) return false; e.click(); return true; }, handle);
    await wait(6000);
    await st.goto("https://www.youtube.com/"); await wait(6000);
    try { await st.goto("https://studio.youtube.com/channel/" + want[0], { waitUntil: "domcontentloaded", timeout: 60000 }); } catch (e) {}
    await wait(12000);
    const got = await st.evaluate(() => ({ id: (location.pathname.match(/^\/channel\/(UC[\w-]{22})/) || [])[1] || "", name: (document.querySelector("#entity-name")?.innerText || "").trim(), title: document.title }));
    tries.push({ attempt, clicked, ...got });
    if (got.id === want[0] && got.name === want[1]) { switchTo.last = { handle, ok: true, tries }; return true; }
  }
  switchTo.last = { handle, ok: false, want, tries };
  return false;
};
console.log("switchTo defined");
