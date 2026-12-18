// RU SPORTS 리뉴얼 시안 — 화면 렌더링 (해시 라우팅 단일 페이지)
{
const C = window.COMPANY, B = window.BRANCHES, P = window.PROGRAMS;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// 빌드본(preview.html)은 window.IMGDATA에 이미지를 내장합니다.
const IMG = n => (window.IMGDATA && window.IMGDATA[n]) || (n === "logo" ? "img/logo.png" : n.startsWith("partner-") ? `img/${n}.png` : `img/${n}.webp`);
const telHref = t => "tel:" + t.replace(/[^0-9]/g, "");
const byId = id => B.find(b => b.id === id);
const progById = id => P.find(p => p.id === id);
const ended = t => /^\s*(\[(종료|제휴종료)\]|※종료※)/.test(t);
const opBranches = B.filter(b => !b.soon);

// ---------- 공통 조각 ----------
const subhead = (crumbs, title, lead, img) => `
  <section class="subhead">${img ? `<img src="${IMG(img)}" alt="">` : ""}
    <div class="wrap">
      <div class="crumb"><a href="#">홈</a>${crumbs.map(c => ` / ${c[1] ? `<a href="${c[1]}">${esc(c[0])}</a>` : esc(c[0])}`).join("")}</div>
      <h1>${esc(title)}</h1>${lead ? `<p class="lead">${esc(lead)}</p>` : ""}
    </div>
  </section>`;
const tabs = (list, on) => `<nav class="tabs" aria-label="하위 메뉴"><div class="wrap">${list.map(([t, h]) => `<a href="${h}" class="${h === on ? "on" : ""}">${esc(t)}</a>`).join("")}</div></nav>`;
const aboutTabs = on => tabs(window.MENU[0].items, on);
const commTabs = on => tabs(window.MENU[3].items, on);

const bcard = b => `
  <a class="bcard" href="#branch-${b.id}">
    <div class="ph">${b.cover ? `<img src="${IMG(b.cover)}" alt="${esc(b.name)}">` : `<div class="ph0">${esc(b.en)}</div>`}</div>
    <div class="bd">
      <span class="rg">${esc(b.region)} ${b.soon ? '<span class="badge">오픈 준비중</span>' : ""}</span>
      <h3>${esc(b.name)}</h3>
      <span class="ad">${esc(b.address)}</span>
      <span class="tg">${b.tags.map(t => `<span class="tag">${esc(t)}</span>`).join("")}</span>
    </div>
  </a>`;

const nrow = (p, base) => `<li class="${ended(p.title) ? "ended" : ""}"><a href="#${base}-${p.id}"><span class="t">${esc(p.title)}</span><span class="d">${esc(p.date)}</span></a></li>`;

// ---------- 지점 찾기 (메인 · 지점안내 공용) ----------
const facilityChips = ["헬스", "PT", "수영", "골프", "스크린골프", "볼링", "그룹운동", "스쿼시", "재활"];
const finderState = { region: "", fac: "", q: "" };
function matchBranch(b, s) {
  if (s.region && b.region !== s.region) return false;
  if (s.fac && !b.tags.includes(s.fac)) return false;
  if (s.q) {
    const hay = [b.name, b.en, b.region, b.address, b.intro, ...b.tags, ...b.facts].join(" ").toLowerCase();
    if (!hay.includes(s.q.toLowerCase())) return false;
  }
  return true;
}
function finderControls(prefix) {
  return `
    <div class="search">
      <input id="${prefix}q" type="search" aria-label="지점 검색" placeholder="지점명, 지역, 종목으로 검색" value="${esc(finderState.q)}" autocomplete="off"></div>
    <div class="chips" role="group" aria-label="지역">
      <button class="chip" data-k="region" data-v="" aria-pressed="${!finderState.region}">전체 지역</button>
      ${window.REGIONS.map(r => `<button class="chip" data-k="region" data-v="${r}" aria-pressed="${finderState.region === r}">${r}</button>`).join("")}
    </div>
    <div class="chips" role="group" aria-label="종목" style="margin-top:8px">
      <button class="chip" data-k="fac" data-v="" aria-pressed="${!finderState.fac}">전체 종목</button>
      ${facilityChips.map(f => `<button class="chip" data-k="fac" data-v="${f}" aria-pressed="${finderState.fac === f}">${f}</button>`).join("")}
    </div>`;
}
function bindFinder(prefix, draw) {
  const q = $("#" + prefix + "q");
  q.addEventListener("input", () => { finderState.q = q.value.trim(); draw(); });
  document.querySelectorAll(`#${prefix}box .chip`).forEach(c => c.addEventListener("click", () => {
    finderState[c.dataset.k] = c.dataset.v;
    document.querySelectorAll(`#${prefix}box .chip[data-k=${c.dataset.k}]`).forEach(x => x.setAttribute("aria-pressed", x === c));
    draw();
  }));
}

// ---------- 페이지 ----------
function home() {
  const s = window.SLIDES;
  const notices = window.NOTICES.slice(0, 6);
  return `
  <section class="hero" aria-label="메인 슬라이드">
    <div class="slides" id="slides">${s.map((x, i) => `
      <div class="slide" aria-roledescription="slide" aria-label="${i + 1} / ${s.length}">
        <img src="${IMG(x.img)}" alt="">
        <div class="cap"><h1>${esc(x.title)}</h1><p>${esc(x.sub)}</p><a class="go" href="${x.link}">자세히 보기</a></div>
      </div>`).join("")}
    </div>
    <div class="hctl"><button id="hprev" aria-label="이전 슬라이드">‹</button><button id="hnext" aria-label="다음 슬라이드">›</button>
      <div class="dots" id="dots">${s.map((_, i) => `<i class="${i ? "" : "on"}"></i>`).join("")}</div></div>
  </section>

  <section class="finder band" id="hfbox">
    <div class="wrap">
      <div>
        <h2>가까운 알유스포츠를<br>찾아보세요</h2>
        <p style="margin-top:14px;opacity:.9">수영, 헬스, 골프, 볼링까지. 2003년부터 전국 스포츠센터를 직영 및 위탁 운영하고 있습니다.</p>
        <div class="stat">
          <div><b>${opBranches.length}</b><span>운영 중인 센터</span></div>
          <div><b>${window.REGIONS.length}</b><span>지역</span></div>
          <div><b>${P.length}</b><span>운동 프로그램</span></div>
        </div>
      </div>
      <div>${finderControls("hf")}<div class="flist" id="hflist"></div></div>
    </div>
  </section>

  <section class="band"><div class="wrap">
    <div class="shead"><div><h2>RU 프로그램</h2><p>전문 교육을 마친 트레이너와 강사진이 목적에 맞는 운동을 설계합니다.</p></div><a class="more" href="#programs">전체 프로그램 →</a></div>
    <div class="ptiles">${P.map(p => `<a class="ptile" href="#program-${p.id}"><img src="${IMG(p.cover)}" alt=""><div><small>${esc(p.en)}</small><b>${esc(p.name)}</b></div></a>`).join("")}</div>
  </div></section>

  <section class="band" style="background:var(--soft)"><div class="wrap">
    <div class="shead"><div><h2>센터 둘러보기</h2></div><a class="more" href="#branches">전체 지점 →</a></div>
    <div class="bgrid">${B.map(bcard).join("")}</div>
  </div></section>

  <section class="band"><div class="wrap two">
    <div>
      <div class="shead"><h2>RU 공지 & 이벤트</h2><a class="more" href="#notice">더보기 →</a></div>
      <ul class="nlist">${notices.map(p => nrow(p, "notice")).join("")}</ul>
    </div>
    <div>
      <div class="shead"><h2>RU와 함께</h2><a class="more" href="#withru">더보기 →</a></div>
      <ul class="nlist">${window.WITHRU.slice(0, 6).map(p => nrow(p, "withru")).join("")}</ul>
    </div>
  </div></section>

  <section class="band" style="background:var(--soft)"><div class="wrap">
    <div class="shead"><h2>함께하는 제휴사</h2><a class="more" href="#partners">제휴사 보기 →</a></div>
    ${partnerGrid()}
  </div></section>`;
}
function afterHome() {
  const sl = $("#slides"), dots = [...document.querySelectorAll("#dots i")];
  const idx = () => Math.round(sl.scrollLeft / sl.clientWidth);
  const go = i => { const n = dots.length; sl.scrollTo({ left: ((i + n) % n) * sl.clientWidth, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); };
  $("#hprev").addEventListener("click", () => go(idx() - 1));
  $("#hnext").addEventListener("click", () => go(idx() + 1));
  sl.addEventListener("scroll", () => { const i = idx(); dots.forEach((d, k) => d.classList.toggle("on", k === i)); }, { passive: true });
  sl.tabIndex = 0;
  sl.addEventListener("keydown", e => { if (e.key === "ArrowLeft") go(idx() - 1); if (e.key === "ArrowRight") go(idx() + 1); });
  let paused = false;
  sl.addEventListener("pointerenter", () => paused = true); sl.addEventListener("pointerleave", () => paused = false);
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const t = setInterval(() => { if (!document.body.contains(sl)) return clearInterval(t); if (!paused && !document.hidden) go(idx() + 1); }, 6000);
  }
  const draw = () => {
    const list = B.filter(b => matchBranch(b, finderState));
    $("#hflist").innerHTML = list.length ? list.slice(0, 6).map(b => `
      <a href="#branch-${b.id}">${b.cover ? `<img src="${IMG(b.cover)}" alt="">` : "<img alt=''>"}
        <span><b>${esc(b.name)}</b><small>${esc(b.region)} · ${esc(b.tags.join(" · "))}</small></span>
        <span class="tel">${b.soon ? "준비중" : esc(b.tel)}</span></a>`).join("") +
      (list.length > 6 ? `<a href="#branches"><span></span><span><b>${list.length - 6}곳 더 보기</b><small>지점안내에서 전체 결과 보기</small></span><span class="tel">→</span></a>` : "")
      : `<div class="none">조건에 맞는 지점이 없습니다.</div>`;
  };
  bindFinder("hf", draw); draw();
}

function partnerGrid() {
  return `<div class="partners">${window.PARTNERS.map((n, i) => `<figure><img src="${IMG("partner-" + String(i + 1).padStart(2, "0"))}" alt="${esc(n)}"><figcaption>${esc(n)}</figcaption></figure>`).join("")}</div>`;
}

function about() {
  const A = window.ABOUT;
  return subhead([["About RU"], ["RU 소개"]], "RU 소개", "당신의 건강 파트너, 알유스포츠", "hero1") + aboutTabs("#about") + `
  <section class="band"><div class="wrap">
    <p class="alead">${esc(A.lead).replace("2003년", "<em>2003년</em>").replace("16개점", "<em>16개점</em>")}</p>
    <div class="prose" style="margin-top:24px">${A.body.map(p => `<p class="mute">${esc(p)}</p>`).join("")}</div>
    <div class="vals">${A.values.map(v => `<article><h3>${esc(v.t)}</h3><p>${esc(v.d)}</p></article>`).join("")}</div>
  </div></section>`;
}

function history() {
  const H = window.HISTORY, years = [...new Set(H.map(h => h[0]))];
  return subhead([["About RU"], ["RU 연혁"]], "RU 연혁", "알유스포츠 : 시작과 발전. 2003년 회사를 설립하고 지속적인 노력과 발전으로 전국 스포츠센터 16개점을 직영 및 위탁 운영하고 있습니다.", "hero4") + aboutTabs("#history") + `
  <section class="band"><div class="wrap">
    <div class="era"><a class="chip" href="#y2024" style="text-decoration:none">2024 ~ 2011</a><a class="chip" href="#y2010" style="text-decoration:none">2010 ~ 2003</a></div>
    <div class="hist">${years.map(y => `<div class="y" id="y${y}">${y}</div><ul>${H.filter(h => h[0] === y).map(h => `<li><b>${h[1]}</b><span>${esc(h[2])}</span></li>`).join("")}</ul>`).join("")}</div>
  </div></section>`;
}

function organization() {
  const O = window.ORG;
  const link = name => { const m = { "투나 볼링": "toona", "더케이 볼링": "thek", "알유 프렌즈스크린 광명KIA점": "fsgm", "알유스포츠 중동점": "jd", "알유스포츠 계동점": "gd", "KIA 스포츠 광명점": "kgm", "KIA 스포츠 화성점": "khs", "KIA 스포츠 광주점": "kgj", "광주 과학기술원점": "gist", "인천대학교점": "inu", "인천 드림파크점": "dream", "현대제철 당진점": "dj", "현대자동차 아산문화관": "asan", "광주 금호타이어점": "kh" }[name]; return m ? `<a href="#branch-${m}">${esc(name)}</a>` : `<span>${esc(name)}</span>`; };
  return subhead([["About RU"], ["조직도"]], "조직도", "RU ORGANIZATION", "hero7") + aboutTabs("#organization") + `
  <section class="band"><div class="wrap">
    <div class="org">
      ${O.chain.map((n, i) => `${i ? '<div class="vl"></div>' : ""}<div class="node ${i ? "" : "ceo"}"><b>${esc(n.t)}</b>${n.d ? `<small>${esc(n.d)}</small>` : ""}</div>`).join("")}
      <div class="vl"></div>
      <div class="split">${O.depts.map(d => `<div class="node"><b>${esc(d.t)}</b><small>${esc(d.d)}</small></div>`).join("")}</div>
    </div>
    <h2 style="margin-top:56px;font-size:24px">운영 센터</h2>
    <div class="centers">${O.centers.map(link).join("")}</div>
  </div></section>`;
}

function partners() {
  return subhead([["About RU"], ["제휴사"]], "제휴사", "RU PARTNERS", "hero2") + aboutTabs("#partners") + `
  <section class="band"><div class="wrap">${partnerGrid()}</div></section>`;
}

function branches() {
  return subhead([["지점안내"]], "알유지점안내", "RU BRANCH · 전국 센터의 위치와 운영시간, 시설을 한눈에 확인하세요.", "b_kgj") + `
  <section class="band"><div class="wrap" id="bfbox">
    ${finderControls("bf")}
    <p class="mute small" id="bfcount" style="margin:18px 0 14px"></p>
    <div class="bgrid" id="bflist"></div>
  </div></section>`;
}
function afterBranches() {
  const draw = () => {
    const list = B.filter(b => matchBranch(b, finderState));
    $("#bfcount").textContent = `${list.length}개 지점`;
    $("#bflist").innerHTML = list.length ? list.map(bcard).join("") : `<p class="note">조건에 맞는 지점이 없습니다.</p>`;
  };
  bindFinder("bf", draw); draw();
}

const DAY = ["일", "월", "화", "수", "목", "금", "토"];
function isToday(label) {
  const d = new Date().getDay();
  if (/평일/.test(label)) return d >= 1 && d <= 5;
  if (/월 ~ 목/.test(label)) return d >= 1 && d <= 4;
  if (/주말/.test(label)) return d === 0 || d === 6;
  if (/^금/.test(label)) return d === 5;
  if (/^토/.test(label)) return d === 6;
  if (/^일/.test(label)) return d === 0;
  return false;
}
const linkIcon = { home: "WEB", insta: "IG", place: "N", cafe: "CAFE", kakao: "TALK" };

function branch(id) {
  const b = byId(id);
  if (!b) return notFound();
  const gal = (window.GALLERY[id] || []);
  const progs = P.filter(p => (p.centers || []).includes(id));
  const mapq = encodeURIComponent(b.address.replace(/\(.*?\)/g, ""));
  return subhead([["지점안내", "#branches"], [b.name]], b.name, `${b.en} · ${b.intro}`) + `
  <section class="band"><div class="wrap">
    ${b.soon ? `<p class="note" style="margin-bottom:20px"><span class="badge">오픈 준비중</span> 기존 사이트에서도 “준비중입니다!”로 안내된 지점입니다. 상세 정보는 오픈 시 업데이트됩니다.</p>` : ""}
    ${b.partial ? `<p class="note" style="margin-bottom:20px">기존 사이트에는 이 지점의 상세 페이지가 없어, 조직도 · 수영 프로그램 · 2023.03.16 공지에 있던 정보로 구성했습니다. 운영시간과 사진은 확인 후 채워야 합니다.</p>` : ""}
    <div class="bhead">
      <div class="bphoto">${b.cover ? `<img src="${IMG(b.cover)}" alt="${esc(b.name)} 시설">` : ""}</div>
      <div class="info">
        <h2 style="font-size:24px;margin-bottom:18px">시설안내</h2>
        <dl>
          <dt>주소</dt><dd>${esc(b.address)}${b.addressNote ? `<br><span class="mute small">${esc(b.addressNote)}</span>` : ""}</dd>
          ${b.tel ? `<dt>전화</dt><dd><a href="${telHref(b.tel)}"><b>${esc(b.tel)}</b></a></dd>` : ""}
          ${b.hours.length ? `<dt>운영시간</dt><dd><table class="hours"><tbody>${b.hours.map(h => `<tr class="${isToday(h[0]) ? "today" : ""}"><td>${esc(h[0])}</td><td>${esc(h[1])}</td></tr>`).join("")}</tbody></table>
            <span class="mute small">오늘(${DAY[new Date().getDay()]}요일)에 해당하는 시간을 파란색으로 표시합니다.</span></dd>` : ""}
          ${b.closed ? `<dt>휴관일</dt><dd>${esc(b.closed)}</dd>` : ""}
        </dl>
        <div class="acts">
          ${b.tel ? `<a class="btn" href="${telHref(b.tel)}">전화 문의</a>` : ""}
          <a class="btn line" href="https://map.naver.com/p/search/${mapq}">네이버 지도</a>
          <a class="btn line" href="https://map.kakao.com/?q=${mapq}">카카오맵</a>
        </div>
      </div>
    </div>
    ${b.facts.length ? `<div class="facts">${b.facts.map(f => `<span>${esc(f)}</span>`).join("")}</div>` : ""}
  </div></section>

  ${gal.length ? `<section class="band" id="galsec" style="background:var(--soft);padding-top:clamp(32px,4vw,56px)"><div class="wrap">
    <div class="shead"><h2>시설 사진</h2><div class="galctl"><button id="gprev" aria-label="이전 사진">‹</button><button id="gnext" aria-label="다음 사진">›</button></div></div>
    <div class="gal" id="gal">${gal.map((u, i) => `<button data-i="${i}" aria-label="사진 ${i + 1} 크게 보기"><img src="${esc(u)}" alt="${esc(b.name)} 시설 사진 ${i + 1}" loading="lazy" onerror="this.parentNode.remove()"></button>`).join("")}</div>
    <p class="mute small" style="margin-top:10px">사진 ${gal.length}장 · 기존 사이트 이미지를 그대로 불러옵니다</p>
  </div></section>` : ""}

  <section class="band"><div class="wrap">
    ${b.links.length ? `<h2 style="font-size:24px;margin-bottom:16px">홈페이지 · SNS</h2>
    <div class="links">${b.links.map(([k, t, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener"><i class="i-${k}">${linkIcon[k]}</i>${esc(t)}</a>`).join("")}</div>` : ""}
    ${progs.length ? `<h2 style="font-size:24px;margin:40px 0 16px">이 지점의 프로그램</h2><div class="pnav">${progs.map(p => `<a class="chip" style="text-decoration:none" href="#program-${p.id}">${esc(p.name)}</a>`).join("")}</div>` : ""}
    ${window.MAPS[id] ? `<h2 style="font-size:24px;margin:40px 0 16px">오시는 길</h2>
    <iframe class="map" src="${esc(window.MAPS[id])}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" title="${esc(b.name)} 지도"></iframe>` : ""}
    <p style="margin-top:32px"><a class="more" href="#branches">← 지점 목록으로</a></p>
  </div></section>`;
}
function afterBranch(id) {
  const g = $("#gal"); if (!g) return;
  // 원본 서버 사진을 하나도 못 불러오면 사진 영역을 숨깁니다.
  const check = () => { if (!g.children.length) $("#galsec").hidden = true; };
  g.addEventListener("error", () => setTimeout(check), true);
  const step = () => g.clientWidth * 0.8;
  $("#gprev").addEventListener("click", () => g.scrollBy({ left: -step(), behavior: "smooth" }));
  $("#gnext").addEventListener("click", () => g.scrollBy({ left: step(), behavior: "smooth" }));
  g.addEventListener("click", e => { const btn = e.target.closest("button"); if (btn) openLightbox([...g.querySelectorAll("img")].map(i => i.src), [...g.children].indexOf(btn)); });
}

function programs() {
  return subhead([["프로그램"]], "RU 프로그램", "체계적인 프로그램과 전문 인력으로 목적에 맞는 운동을 제공합니다.", "hero7") + `
  <section class="band"><div class="wrap"><div class="ptiles">${P.map(p => `<a class="ptile" href="#program-${p.id}"><img src="${IMG(p.cover)}" alt=""><div><small>${esc(p.en)}</small><b>${esc(p.name)}</b></div></a>`).join("")}</div></div></section>`;
}

function program(id) {
  const p = progById(id);
  if (!p) return notFound();
  const imgs = (window.PROGRAM_IMAGES[id] || []).filter(u => !/pt_ot_|pt_step_|main-Img/.test(u));
  const centers = (p.centers || []).map(byId).filter(Boolean);
  return subhead([["프로그램", "#programs"], [p.name]], p.name, p.en, p.cover) +
  tabs(P.map(x => [x.name, "#program-" + x.id]), "#program-" + id) + `
  <section class="band"><div class="wrap">
    <p class="alead" style="font-weight:600">${esc(p.lead)}</p>
    ${p.steps ? `<h2 style="font-size:24px;margin:40px 0 16px">${id === "pt" ? "퍼스널 트레이닝 진행 과정" : "오리엔테이션 단계"}</h2>
      <ol class="steps">${p.steps.map(s => `<li><div><h3>${esc(s.t)}</h3><p class="mute">${esc(s.d)}</p></div></li>`).join("")}</ol>` : ""}
    ${p.flow ? `<h2 style="font-size:24px;margin:40px 0 16px">${esc(p.flowTitle)}</h2><ol class="steps">${p.flow.map(t => `<li><div><h3>${esc(t)}</h3></div></li>`).join("")}</ol>` : ""}
    ${p.classFlow ? `<h2 style="font-size:24px;margin:40px 0 16px">${esc(p.classTitle)}</h2><ol class="steps">${p.classFlow.map(t => `<li><div><h3>${esc(t)}</h3></div></li>`).join("")}</ol>` : ""}
    ${p.items ? `<div class="items" style="margin-top:36px">${p.items.map(s => `<article><h3>${esc(s.t)}</h3><p>${esc(s.d)}</p></article>`).join("")}</div>` : ""}
    ${imgs.length ? `<div class="gal" id="gal" style="margin-top:36px">${imgs.map((u, i) => `<button data-i="${i}" aria-label="사진 ${i + 1} 크게 보기"><img src="${esc(u)}" alt="${esc(p.name)} 사진 ${i + 1}" loading="lazy" onerror="this.parentNode.remove()"></button>`).join("")}</div>` : ""}
    ${p.note ? `<p class="mute small" style="margin-top:10px">${esc(p.note)}</p>` : ""}
    ${centers.length ? `<h2 style="font-size:24px;margin:44px 0 16px">이용 가능 센터</h2><div class="bgrid">${centers.map(bcard).join("")}</div>` : ""}
  </div></section>`;
}
function afterProgram() {
  const g = $("#gal"); if (!g) return;
  g.addEventListener("click", e => { const btn = e.target.closest("button"); if (btn) openLightbox([...g.querySelectorAll("img")].map(i => i.src), [...g.children].indexOf(btn)); });
}

// 게시판: 검색 대상(제목/내용/제목+내용), 키워드, 페이지 — 기존 게시판과 같은 8개씩
const boardState = { notice: { f: "tc", q: "", page: 1 }, withru: { f: "tc", q: "", page: 1 } };
const PER = 8;
function boardList(kind) {
  const isN = kind === "notice";
  const title = isN ? "RU 공지 & 이벤트" : "RU와 함께";
  const st = boardState[kind];
  return subhead([["커뮤니티"], [title]], title, isN ? "지점 소식과 이벤트, 운영 안내를 확인하세요." : "알유스포츠가 함께한 봉사활동과 행사 소식입니다.", isN ? "hero3" : "hero6") + commTabs("#" + kind) + `
  <section class="band"><div class="wrap">
    <form class="search" id="bsearch" role="search">
      <select id="bf_${kind}" aria-label="검색 대상"><option value="t">제목</option><option value="c">내용</option><option value="tc">제목+내용</option></select>
      <input id="bq_${kind}" type="search" placeholder="검색어를 입력하세요" value="${esc(st.q)}">
      <button class="btn" type="submit">검색</button>
    </form>
    <p class="mute small" id="bcount" style="margin:10px 0 14px"></p>
    <div id="blist"></div>
    <nav class="pager" id="pager" aria-label="페이지"></nav>
  </div></section>`;
}
function afterBoard(kind) {
  const all = kind === "notice" ? window.NOTICES : window.WITHRU, st = boardState[kind];
  const sel = $("#bf_" + kind), inp = $("#bq_" + kind);
  sel.value = st.f;
  const draw = () => {
    const q = st.q.toLowerCase();
    const list = all.filter(p => !q || (st.f !== "c" && p.title.toLowerCase().includes(q)) || (st.f !== "t" && p.body.toLowerCase().includes(q)));
    const pages = Math.max(1, Math.ceil(list.length / PER));
    st.page = Math.min(st.page, pages);
    const rows = list.slice((st.page - 1) * PER, st.page * PER);
    $("#bcount").textContent = `전체 ${list.length}건${st.q ? ` · “${st.q}” 검색 결과` : ""}`;
    if (kind === "notice") {
      $("#blist").innerHTML = rows.length ? `<ul class="board">${rows.map(p => `<li class="${ended(p.title) ? "ended" : ""}"><a href="#notice-${p.id}"><span class="n">${all.length - all.indexOf(p)}</span><span class="t">${ended(p.title) ? '<span class="badge gray">종료</span> ' : ""}${esc(p.title)}</span><span class="d">${esc(p.date)}</span></a></li>`).join("")}</ul>` : `<p class="note">검색 결과가 없습니다.</p>`;
    } else {
      $("#blist").innerHTML = rows.length ? `<div class="wgrid">${rows.map(p => `<a class="wcard" href="#withru-${p.id}"><div class="ph">${p.imgs[0] ? `<img src="${esc(p.imgs[0])}" alt="" loading="lazy" onerror="this.remove()">` : ""}RU</div><b>${esc(p.title)}</b><small>${esc(p.date)}</small></a>`).join("")}</div>` : `<p class="note">검색 결과가 없습니다.</p>`;
    }
    $("#pager").innerHTML = `<button data-p="${st.page - 1}" ${st.page === 1 ? "disabled" : ""} aria-label="이전 페이지">‹</button>` +
      Array.from({ length: pages }, (_, i) => `<button data-p="${i + 1}" ${i + 1 === st.page ? 'aria-current="page"' : ""}>${i + 1}</button>`).join("") +
      `<button data-p="${st.page + 1}" ${st.page === pages ? "disabled" : ""} aria-label="다음 페이지">›</button>`;
  };
  $("#bsearch").addEventListener("submit", e => { e.preventDefault(); st.f = sel.value; st.q = inp.value.trim(); st.page = 1; draw(); });
  $("#pager").addEventListener("click", e => { const b = e.target.closest("button[data-p]"); if (b && !b.disabled) { st.page = +b.dataset.p; draw(); $("#bsearch").scrollIntoView({ block: "start" }); } });
  draw();
}

function post(kind, id) {
  const all = kind === "notice" ? window.NOTICES : window.WITHRU;
  const i = all.findIndex(p => p.id === id), p = all[i];
  if (!p) return notFound();
  const title = kind === "notice" ? "RU 공지 & 이벤트" : "RU와 함께";
  const prev = all[i + 1], next = all[i - 1];
  return subhead([["커뮤니티"], [title, "#" + kind]], title, "") + commTabs("#" + kind) + `
  <section class="band"><div class="wrap"><article class="post">
    <div class="ph"><h2>${esc(p.title)}</h2><p class="d">${esc(p.date)} · 관리자</p></div>
    ${p.imgs.map(u => `<figure><img src="${esc(u)}" alt="" loading="lazy" onerror="this.parentNode.remove()"></figure>`).join("")}
    ${p.body ? `<div class="body">${esc(p.body)}</div>` : ""}
    <ul class="nlist" style="margin-top:48px">
      ${next ? `<li><a href="#${kind}-${next.id}"><span class="t">다음글 · ${esc(next.title)}</span><span class="d">${esc(next.date)}</span></a></li>` : ""}
      ${prev ? `<li><a href="#${kind}-${prev.id}"><span class="t">이전글 · ${esc(prev.title)}</span><span class="d">${esc(prev.date)}</span></a></li>` : ""}
    </ul>
    <p style="margin-top:24px"><a class="btn line" href="#${kind}">목록</a></p>
  </article></div></section>`;
}

function sitemap() {
  return subhead([["사이트맵"]], "사이트맵", "SITEMAP") + `<section class="band"><div class="wrap">${siteCols("smap", "h3")}</div></section>`;
}
function siteCols(cls, h) {
  const M = window.MENU;
  const col = (t, links) => `<div><${h}>${esc(t)}</${h}>${links.map(([a, u]) => `<a href="${u}">${esc(a)}</a>`).join("")}</div>`;
  return `<div class="${cls}">
    ${col(M[0].t, M[0].items)}
    ${col(M[1].t, [["알유지점안내", "#branches"], ...B.map(b => [b.name, "#branch-" + b.id])])}
    ${col(M[2].t, [["전체 프로그램", "#programs"], ...P.map(p => [p.name, "#program-" + p.id])])}
    ${col(M[3].t, [...M[3].items, ["사이트맵", "#sitemap"]])}
  </div>`;
}

function notFound() {
  return subhead([["안내"]], "페이지를 찾을 수 없습니다", "") + `<section class="band"><div class="wrap"><a class="btn" href="#">홈으로</a></div></section>`;
}

// ---------- 라우터 ----------
function route() {
  const h = location.hash.slice(1);
  let html, after = null, m;
  if (!h) { html = home(); after = afterHome; }
  else if (h === "about") html = about();
  else if (h === "history") html = history();
  else if (h === "organization") html = organization();
  else if (h === "partners") html = partners();
  else if (h === "branches") { html = branches(); after = afterBranches; }
  else if ((m = h.match(/^branch-([a-z0-9]+)$/))) { html = branch(m[1]); after = () => afterBranch(m[1]); }
  else if (h === "programs") html = programs();
  else if ((m = h.match(/^program-([a-z-]+)$/))) { html = program(m[1]); after = afterProgram; }
  else if (h === "notice" || h === "withru") { html = boardList(h); after = () => afterBoard(h); }
  else if ((m = h.match(/^(notice|withru)-(\d+)$/))) html = post(m[1], m[2]);
  else if (h === "sitemap") html = sitemap();
  else if (/^y\d{4}$/.test(h) && $("#" + h)) return; // 연혁 안의 연도 이동
  else html = notFound();
  $("#view").innerHTML = html;
  if (after) after();
  closeMega();
  scrollTo(0, 0);
  const t = $("#view h1");
  document.title = (h && t ? t.textContent.replace(/\n/g, " ") + " | " : "") + "RU SPORTS 알유스포츠";
}

// ---------- 헤더 메뉴 ----------
function megaHtml(only) {
  const M = window.MENU;
  const grp = (i, inner) => (only === undefined || only === i) ? `<div class="grp"><h4>${esc(M[i].t)}</h4>${inner}</div>` : "";
  return `<div class="wrap" style="${only === undefined ? "" : "grid-template-columns:minmax(0,1fr)"}">
    ${grp(0, M[0].items.map(([t, u]) => `<a href="${u}">${esc(t)}</a>`).join(""))}
    ${grp(1, `<a href="#branches"><b>알유지점안내 전체</b></a><div class="cols2">${B.map(b => `<a href="#branch-${b.id}">${esc(b.name)}${b.soon ? " (준비중)" : ""}</a>`).join("")}</div>`)}
    ${grp(2, `<a href="#programs"><b>전체 프로그램</b></a>${P.map(p => `<a href="#program-${p.id}">${esc(p.name)}</a>`).join("")}`)}
    ${grp(3, M[3].items.map(([t, u]) => `<a href="${u}">${esc(t)}</a>`).join("") + `<a href="#sitemap">사이트맵</a>`)}
  </div>`;
}
const mega = $("#mega"), gnb = $("#gnb"), burger = $("#burger");
gnb.innerHTML = window.MENU.map((m, i) => `<button aria-expanded="false" data-i="${i}">${esc(m.t)}</button>`).join("") + `<a href="#sitemap">사이트맵</a>`;
let openIdx = null;
function closeMega() { mega.hidden = true; openIdx = null; gnb.querySelectorAll("button").forEach(b => b.setAttribute("aria-expanded", false)); burger.setAttribute("aria-expanded", false); }
gnb.addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  const i = +b.dataset.i;
  if (openIdx === i) return closeMega();
  closeMega(); openIdx = i; mega.innerHTML = megaHtml(); mega.hidden = false; b.setAttribute("aria-expanded", true);
});
burger.addEventListener("click", () => {
  if (!mega.hidden) return closeMega();
  mega.innerHTML = megaHtml(); mega.hidden = false; burger.setAttribute("aria-expanded", true);
});
document.addEventListener("keydown", e => { if (e.key === "Escape") closeMega(); });
document.addEventListener("click", e => { if (!mega.hidden && !e.target.closest(".top")) closeMega(); });

// ---------- 라이트박스 ----------
const lb = $("#lightbox"); let lbList = [], lbI = 0;
function showLb() { $("#lbimg").src = lbList[lbI]; $("#lbcount").textContent = `${lbI + 1} / ${lbList.length}`; }
function openLightbox(list, i) { lbList = list; lbI = Math.max(0, i); showLb(); lb.showModal ? lb.showModal() : lb.setAttribute("open", ""); }
$("#lbclose").addEventListener("click", () => lb.close());
$("#lbprev").addEventListener("click", () => { lbI = (lbI - 1 + lbList.length) % lbList.length; showLb(); });
$("#lbnext").addEventListener("click", () => { lbI = (lbI + 1) % lbList.length; showLb(); });
lb.addEventListener("keydown", e => { if (e.key === "ArrowLeft") $("#lbprev").click(); if (e.key === "ArrowRight") $("#lbnext").click(); });
lb.addEventListener("click", e => { if (e.target === lb) lb.close(); });

// ---------- 푸터 ----------
$("#fmap").innerHTML = siteCols("fmap-in", "h4").replace('class="fmap-in"', 'style="display:contents"');
$("#finfo").innerHTML = `<b>${esc(C.name)}</b><br>
  <span>${esc(C.address)}</span><span>대표자 : ${esc(C.ceo)}</span><span>사업자등록번호 : ${esc(C.bizNo)}</span><br>
  <span>TEL : <a href="${telHref(C.tel)}">${esc(C.tel)}</a></span><span>FAX : ${esc(C.fax)}</span><br>
  <span style="opacity:.7">${esc(C.copyright)}</span>`;
document.querySelectorAll("[data-img]").forEach(i => i.src = IMG(i.dataset.img));

const totop = $("#totop");
addEventListener("scroll", () => totop.classList.toggle("show", scrollY > 600), { passive: true });
totop.addEventListener("click", e => { e.preventDefault(); scrollTo({ top: 0, behavior: "smooth" }); });

addEventListener("hashchange", route);
route();
}
