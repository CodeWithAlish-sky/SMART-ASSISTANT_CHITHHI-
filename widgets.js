// Movable widgets: a robot with emotions, a live clock and a focus timer.
if (!window.chitthiWidgets) window.chitthiWidgets = (() => {
  const faces = {
    happy:     ["M62 70q10-12 20 0M118 70q10-12 20 0", "M80 96q20 20 40 0", "Main yahin hoon!"],
    thinking:  ["M66 66h14M120 60h14", "M88 102h24", "Soch rahi hoon..."],
    excited:   ["M62 60l18 10-18 10M138 60l-18 10 18 10", "M76 92q24 36 48 0z", "Yay! Mazaa aa gaya!"],
    love:      ["M72 80l-12-12q0-12 12-4q12-8 12 4zM128 80l-12-12q0-12 12-4q12-8 12 4z", "M82 98q18 16 36 0", "Aww, love you!"],
    sad:       ["M62 68q10 10 20 0M118 68q10 10 20 0", "M82 106q18-18 36 0", "Koi baat nahi, main hoon na"],
    surprised: ["M72 62a9 9 0 1 0 .1 0M128 62a9 9 0 1 0 .1 0", "M100 92a10 10 0 1 0 .1 0", "Arre waah!"],
    sleepy:    ["M62 72h20M118 72h20", "M92 100q8 8 16 0", "Zzz..."]
  };
  const face = (name) => `<svg viewBox="0 0 200 170" width="112">
    <path d="M100 30V14" stroke="#A78BFA" stroke-width="5"/><circle cx="100" cy="11" r="8" fill="#F9A8D4"/>
    <rect x="28" y="30" width="144" height="120" rx="46" fill="#8B5CF6"/>
    <rect x="46" y="46" width="108" height="84" rx="32" fill="#0B0714"/>
    <path d="${faces[name][0]}" stroke="#E9D5FF" stroke-width="6" fill="${name === "love" ? "#F472B6" : "none"}" stroke-linecap="round"/>
    <path d="${faces[name][1]}" stroke="#E9D5FF" stroke-width="5" fill="none" stroke-linecap="round"/>
    <circle cx="60" cy="98" r="8" fill="#F472B6" opacity=".6"/><circle cx="140" cy="98" r="8" fill="#F472B6" opacity=".6"/></svg>`;

  const style = document.createElement("style");
  style.textContent = `
    .cw{position:fixed;z-index:999990;cursor:grab;touch-action:none;user-select:none;color:#fff;
      font-family:'Baloo 2',sans-serif;text-align:center}
    .cw.card{background:#170F2Bee;border:1px solid #8B5CF6;border-radius:18px;padding:8px 14px;
      box-shadow:0 0 18px #8b5cf666;min-width:130px}
    .cw button{background:#6D28D9;color:#fff;border:0;border-radius:10px;padding:2px 10px;margin:2px;cursor:pointer}
    .cw .say{background:#fff;color:#2E1065;border-radius:14px;padding:2px 10px;font-size:14px;max-width:150px}
    .cw svg{animation:bob 2.6s ease-in-out infinite;filter:drop-shadow(0 0 12px #8b5cf6)}
    @keyframes bob{50%{transform:translateY(-8px) rotate(3deg)}}
    @media (prefers-reduced-motion:reduce){.cw svg{animation:none}}`;
  document.head.appendChild(style);

  const widget = (id, x, y, card) => {
    const el = document.createElement("div");
    el.className = card ? "cw card" : "cw";
    try { [x, y] = JSON.parse(localStorage.getItem(id)) || [x, y]; } catch (e) {}
    const place = (a, b) => {
      x = Math.max(0, Math.min(a, innerWidth - 90)); y = Math.max(0, Math.min(b, innerHeight - 90));
      el.style.left = x + "px"; el.style.top = y + "px";
    };
    place(x, y);
    el.onpointerdown = (e) => {
      if (e.target.tagName === "BUTTON") return;
      const dx = e.clientX - x, dy = e.clientY - y;
      el.setPointerCapture(e.pointerId);
      el.onpointermove = (m) => place(m.clientX - dx, m.clientY - dy);
      el.onpointerup = () => {
        el.onpointermove = null;
        try { localStorage.setItem(id, JSON.stringify([x, y])); } catch (err) {}
      };
    };
    document.body.appendChild(el);
    return el;
  };

  const buddy = widget("buddy", innerWidth - 170, 90);
  const clock = widget("clock", innerWidth - 180, 270, true);
  const timer = widget("timer", innerWidth - 180, 370, true);
  buddy.id = "chitthi-buddy";
  let mood = "happy", quiet;
  const show = (name, text) => {
    buddy.innerHTML = face(name) + `<div class="say">${text || faces[name][2]}</div>`;
  };
  const rest = () => { clearTimeout(quiet); quiet = setTimeout(() => show("sleepy"), 90000); };
  buddy.ondblclick = () => {
    const names = Object.keys(faces);
    show(names[Math.floor(Math.random() * names.length)]); rest();
  };

  let left = 1500, running = false;
  timer.innerHTML = `⏳ Focus<div style="font-size:24px"></div><button>Start</button><button>Reset</button>`;
  const [start, reset] = timer.querySelectorAll("button");
  const paint = () => {
    timer.querySelector("div").textContent =
      `${String(Math.floor(left / 60)).padStart(2, "0")}:${String(left % 60).padStart(2, "0")}`;
    start.textContent = running ? "Pause" : "Start";
  };
  start.onclick = () => { running = !running; paint(); };
  reset.onclick = () => { running = false; left = 1500; paint(); };
  setInterval(() => {
    const now = new Date();
    clock.innerHTML = `<div style="font-size:24px">${now.toLocaleTimeString()}</div>
      ${now.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })}`;
    if (running && left > 0 && --left === 0) { running = false; show("excited", "Break time! 🎉"); }
    paint();
  }, 1000);

  return { set(name, visible) {
    [buddy, clock, timer].forEach((el) => el.style.display = visible ? "" : "none");
    mood = name; show(mood); rest();
  } };
})();
