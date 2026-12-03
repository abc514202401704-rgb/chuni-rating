// CHUNITHM-NET（國際版）成績匯出書籤
// 使用方式：登入 https://chunithm-net-eng.com 後點這個書籤，
// 會依序讀取 BASIC～ULTIMA 的成績頁，最後下載一個 JSON 檔，
// 再把這個檔案上傳到我們的查分器。
// 這段程式只讀取你自己的成績頁面，不會送資料到任何其他網站。
// 開頭的 void：讓書籤不回傳任何值，否則有些瀏覽器（如 Firefox）會把整個頁面換成 [object Promise]
void (async function () {
  var BASE = "https://chunithm-net-eng.com/mobile";
  var DIFFS = [["Basic", "BAS"], ["Advanced", "ADV"], ["Expert", "EXP"], ["Master", "MAS"], ["Ultima", "ULT"]];

  if (location.hostname !== "chunithm-net-eng.com") {
    alert("請先登入 CHUNITHM-NET（chunithm-net-eng.com），在那個頁面上再點一次書籤。");
    location.href = BASE + "/";
    return;
  }

  var box = document.createElement("div");
  box.style.cssText = "position:fixed;top:12px;left:12px;right:12px;z-index:99999;padding:14px;" +
    "background:#1b2233;color:#fff;font:15px sans-serif;border-radius:10px;box-shadow:0 4px 16px #0008";
  document.body.appendChild(box);
  function status(msg) { box.textContent = "中二查分器：" + msg; }

  var tokenInput = document.querySelector("input[name=token]");
  var tokenCookie = document.cookie.split(";").map(function (s) { return s.trim(); })
    .find(function (s) { return s.indexOf("_t=") === 0; });
  var token = (tokenInput && tokenInput.value) || (tokenCookie && tokenCookie.slice(3));
  if (!token) { status("找不到登入資訊，請重新登入 CHUNITHM-NET 後再試一次。"); return; }

  var parser = new DOMParser();
  function text(el) { return el ? el.textContent.trim() : ""; }

  async function getPage(path, body) {
    var resp = await fetch(BASE + path, body ? {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams(body)
    } : undefined);
    if (resp.status === 503) throw new Error("CHUNITHM-NET 維修中");
    if (new URL(resp.url).pathname.indexOf("/error") >= 0) throw new Error("CHUNITHM-NET 回傳錯誤頁（可能需要重新登入或訂閱 Standard Course）");
    return parser.parseFromString(await resp.text(), "text/html");
  }

  try {
    var home = await getPage("/home/");
    var player = text(home.querySelector(".player_name_in")) || "玩家";
    var scores = [];
    var songs = {}; // 國際版有的所有歌（包括沒玩過的），用來排除日版才有的歌

    for (var i = 0; i < DIFFS.length; i++) {
      status("讀取 " + DIFFS[i][0] + " 成績中…（" + (i + 1) + "/" + DIFFS.length + "）");
      var doc = await getPage("/record/musicGenre/send" + DIFFS[i][0], { genre: "99", token: token });
      var forms = doc.querySelectorAll("form");
      for (var j = 0; j < forms.length; j++) {
        var f = forms[j];
        if (!f.querySelector(".musiclist_box")) continue;
        var title = text(f.querySelector(".music_title"));
        if (title) songs[title] = true;
        var scoreText = text(f.querySelector(".play_musicdata_highscore .text_b"));
        if (!scoreText) continue; // 沒玩過
        var icons = Array.prototype.map.call(f.querySelectorAll(".play_musicdata_icon img"),
          function (img) { return img.getAttribute("src") || ""; }).join(" ");
        var lamp = icons.indexOf("icon_alljustice") >= 0 ? "AJ" : icons.indexOf("icon_fullcombo") >= 0 ? "FC" : "";
        var idx = f.querySelector("input[name=idx]");
        scores.push({
          title: title,
          diff: DIFFS[i][1],
          score: Number(scoreText.replace(/,/g, "")),
          lamp: lamp,
          idx: idx ? idx.value : ""
        });
      }
      await new Promise(function (r) { setTimeout(r, 800); }); // 慢慢來，不要對官網造成負擔
    }

    if (scores.length === 0) {
      status("沒有讀到任何成績。可能需要訂閱 Standard Course，或官網的頁面格式改了，請把這段訊息告訴開發者。");
      return;
    }

    var now = new Date(Date.now() - new Date().getTimezoneOffset() * 60000); // 換成本地時間
    var data = { player: player, exported_at: now.toISOString().slice(0, 19), source: "chunithm-net-eng", scores: scores, songs: Object.keys(songs) };
    var blob = new Blob([JSON.stringify(data)], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "chuni_scores_" + now.toISOString().slice(0, 10) + ".json";
    document.body.appendChild(a);
    a.click();
    status("完成！共 " + scores.length + " 筆成績，已下載 " + a.download + "，請上傳到查分器。");
  } catch (e) {
    status("發生錯誤：" + e.message);
  }
})();
