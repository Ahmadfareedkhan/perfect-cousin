const $ = (s) => document.querySelector(s);
const el = (tag, props = {}, ...kids) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...kids.filter((k) => k != null));
  return node;
};
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const seconds = (a, b) => Math.max(1, Math.round((new Date(b) - new Date(a)) / 1000));
const day = (t) => new Date(t).toLocaleDateString("en-GB", { day: "numeric", month: "long" });

async function api(path, options = {}) {
  const answer = await fetch(path, options);
  const body = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(typeof body.detail === "string" ? body.detail : "That did not work. Try again in a few seconds.");
  return body;
}
const post = (path, body) => api(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body ?? {}) });

// The two homes -------------------------------------------------------------------------------------------------------

let family = { promises: [], evenings: [], you: "Sami", him: "Bilal" };
// Promises this visitor made. They stay in this browser for a day, as long as he keeps them on his side.
const mine = (() => { try { return JSON.parse(localStorage.getItem("mine") ?? "[]").filter((p) => Date.now() - new Date(p.made_at) < 864e5); } catch { return []; } })();
const keep = () => { try { localStorage.setItem("mine", JSON.stringify(mine)); } catch { /* a private window: then they last until you leave */ } };

function row(p) {
  const his = p.his;
  const left = el("div", { className: "cell you" + (p.copied ? " copied" : "") },
    el("p", { className: "promise", dir: "auto", textContent: `\u201c${p.text}\u201d` }),
    el("p", { className: "small", textContent: p.copied ? "Copied from your cousin. It still counts. A little." : `Promised on ${day(p.made_at)}. Still not done.` }));
  left.append(...(p.excuses ?? []).slice(0, 3).map(bubble), excuseForm(p));
  const right = el("div", { className: "cell him" });
  if (!his) {
    right.append(el("p", { className: "small", textContent: "He is on it." }));
  } else {
    right.append(
      el("h3", { dir: "auto", textContent: his.homework.title }),
      el("p", { className: "small", textContent: `Done in ${seconds(his.started_at, his.ended_at)} seconds.` }),
      el("div", { className: "keys" },
        his.call && el("button", { className: "go", textContent: "Hear him brag", onclick: () => ring(p, true) }),
        el("button", { className: "go quiet", textContent: p.copied ? "Read it again" : "Copy his homework", onclick: () => copy(p) })),
      el("details", {}, el("summary", { textContent: "How he did it" }), el("ol", {}, ...his.steps.map((s) => el("li", { textContent: s.text })))));
  }
  return el("article", { className: "pair" }, left, right);
}

// An excuse, and the older one it really is
const bubble = (e) => el("blockquote", { className: "excuse" },
  el("p", { textContent: `\u201c${e.text}\u201d` }),
  e.same.length ? el("p", { className: "again", textContent: `Same excuse, other words: \u201c${e.same[0].text}\u201d (${day(e.same[0].made_at)})` }) : null,
  el("button", { type: "button", className: "link", textContent: "What he said to that", onclick: () => voicemail(e, "heard your excuse") }));

function excuseForm(p) {
  const input = el("input", { maxLength: 200, placeholder: "I could not, because\u2026", ariaLabel: `Your excuse for: ${p.text}` });
  const problem = el("p", { className: "oops", hidden: true });
  const form = el("form", { className: "why", hidden: true }, input, el("button", { className: "go", textContent: "Say it" }), problem);
  const open = el("button", { type: "button", className: "go quiet", textContent: "Give him an excuse", onclick: () => { form.hidden = false; open.hidden = true; input.focus(); } });
  form.onsubmit = async (event) => {
    event.preventDefault();
    const text = input.value.trim();
    if (!text || form.classList.contains("busy")) return;
    wakeSound();
    form.classList.add("busy");
    problem.hidden = true;
    form.querySelector(".go").textContent = "He is thinking\u2026";
    try {
      const said = await post("/api/excuse", { promise_id: p.id, text });
      p.excuses = [said, ...(p.excuses ?? [])];
      draw();
      voicemail(said, said.same.length ? "has heard this one before" : "heard your excuse");
    } catch (error) {
      problem.textContent = error.message; problem.hidden = false;
      form.querySelector(".go").textContent = "Say it";
      form.classList.remove("busy");
    }
  };
  return el("div", { className: "keys" }, open, form);
}

// Every evening he calls and nobody picks up. Your side keeps the missed call, his side keeps the diary.
function evening(e) {
  const at = new Date(e.made_at).toLocaleString("en-GB", { weekday: "long", day: "numeric", month: "long", hour: "numeric", minute: "2-digit", hour12: true, timeZone: "Asia/Karachi" });
  return el("article", { className: "pair night" },
    el("div", { className: "cell you" },
      el("p", { className: "promise", textContent: `Missed call from ${family.him}` }),
      el("p", { className: "small", textContent: `${at}, his time.` }),
      el("div", { className: "keys" }, el("button", { className: "go", textContent: "Listen to the voicemail", onclick: () => voicemail(e) }))),
    el("div", { className: "cell him" },
      el("p", { className: "small", textContent: "What he wrote in his diary that night" }),
      el("p", { className: "diary", textContent: e.diary }),
      el("details", {}, el("summary", { textContent: "What he checked first" }), el("ol", {}, ...e.steps.map((s) => el("li", { textContent: s.text }))))));
}

function draw() {
  keep();
  const all = [...mine].reverse().concat(family.promises);
  const [last, ...older] = family.evenings;
  $("#rows").replaceChildren(...[...mine].reverse().map(row), ...(last ? [evening(last)] : []), ...family.promises.map(row),
    ...(older.length ? [el("details", { className: "older" }, el("summary", { textContent: `${older.length} older missed call${older.length > 1 ? "s" : ""}` }), ...older.map(evening))] : []));
  $("#gap").textContent = all.filter((p) => p.his && !p.copied).length;
  $("#you-name").textContent = `${family.you}'s place`;
  $("#him-name").textContent = `${family.him}'s place`;
  $("#caller").textContent = `${family.him}, your perfect cousin`;
  if (family.born) $("#birth").textContent =
    `Both homes were one computer until ${new Date(family.born.at).toLocaleString("en-GB", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}. ` +
    `Then Fly.io copied it in ${family.born.seconds} seconds. They have lived apart since.`;
}

// Making a promise ----------------------------------------------------------------------------------------------------

const IDEAS = ["I will cook one proper meal a week", "I will call my grandmother", "I will stop paying for things I never use"];
$("#ideas").append(...IDEAS.map((text) => el("button", { type: "button", textContent: text, onclick: () => { $("#promise").value = text; $("#ask").requestSubmit(); } })));

function oops(message) {
  $("#oops").textContent = message;
  $("#oops").hidden = !message;
}

$("#ask").addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = $("#promise").value.trim();
  if (!text || $("#ask").classList.contains("busy")) return;
  oops("");
  wakeSound();
  $("#ask").classList.add("busy");
  $("#steps").replaceChildren();
  $("#live").hidden = false;
  try {
    const { job, promise } = await post("/api/promise", { text });
    const p = { id: promise, text, made_at: new Date().toISOString(), copied: false };
    const done = await follow(job);
    p.his = { ...done, started_at: done.steps[0].at, ended_at: done.steps.at(-1).at };
    mine.push(p);
    draw();
    $("#promise").value = "";
    await ring(p);
  } catch (problem) {
    $("#live").hidden = !$("#steps").children.length;
    oops(problem.message);
  } finally {
    $("#ask").classList.remove("busy");
  }
});

async function follow(job) {
  const began = Date.now(), writing = $("#writing");
  const clock = setInterval(() => { writing.textContent = `${family.him} is writing\u2026 ${Math.round((Date.now() - began) / 1000)} s`; }, 500);
  writing.hidden = false;
  try { return await watch(job); } finally { clearInterval(clock); writing.hidden = true; }
}

async function watch(job) {
  let shown = 0;
  for (let i = 0; i < 180; i++) {
    const now = await api(`/api/jobs/${job}`);
    for (const step of now.steps.slice(shown)) {
      $("#steps").append(el("li", { textContent: step.text }));
      shown++;
      await wait(260);
    }
    if (now.state === "done") return now;
    if (now.state === "failed") throw new Error("Even a perfect cousin has a bad day. Try that one again.");
    await wait(800);
  }
  throw new Error("He is taking too long. That is new. Try again.");
}

// The phone -----------------------------------------------------------------------------------------------------------

let sound, awake = false;
// A phone only lets a page make sound after a tap. So the first tap plays a moment of silence, and his answer may come later.
// If the browser cannot make sound at all, everything else still works: his words are on the screen too.
function wakeSound() {
  try {
    const Engine = window.AudioContext || window.webkitAudioContext;
    if (!awake) { awake = true; audio.src = silence(); audio.play()?.catch(() => {}); if (Engine) sound = new Engine(); }
    sound?.resume();
  } catch { /* quiet, then */ }
}
function silence(n = 800) {
  const wav = new DataView(new ArrayBuffer(44 + n)), word = (at, s) => [...s].forEach((c, i) => wav.setUint8(at + i, c.charCodeAt(0)));
  word(0, "RIFF"); wav.setUint32(4, 36 + n, true); word(8, "WAVEfmt "); wav.setUint32(16, 16, true); wav.setUint16(20, 1, true); wav.setUint16(22, 1, true);
  wav.setUint32(24, 8000, true); wav.setUint32(28, 8000, true); wav.setUint16(32, 1, true); wav.setUint16(34, 8, true); word(36, "data"); wav.setUint32(40, n, true);
  for (let i = 44; i < 44 + n; i++) wav.setUint8(i, 128);
  return URL.createObjectURL(new Blob([wav], { type: "audio/wav" }));
}
function trill() {
  if (!sound) return;
  for (const at of [0, 0.45]) for (const hz of [440, 554]) {
    const tone = sound.createOscillator(), loud = sound.createGain(), t = sound.currentTime + at;
    tone.frequency.value = hz; tone.type = "triangle";
    loud.gain.setValueAtTime(0.0001, t); loud.gain.linearRampToValueAtTime(0.09, t + 0.03); loud.gain.linearRampToValueAtTime(0.0001, t + 0.36);
    tone.connect(loud).connect(sound.destination); tone.start(t); tone.stop(t + 0.4);
  }
}

const audio = new Audio();
async function ring(p, straightAway = false) {
  const phone = $("#phone"), keys = $("#keys");
  wakeSound();
  $("#words").textContent = "";
  $("#call-status").textContent = "is calling\u2026";
  phone.classList.add("ringing");
  keys.replaceChildren(
    el("button", { className: "go", textContent: "Pick up", onclick: () => answer(p.his.call, p) }),
    el("button", { className: "go quiet", textContent: "Pretend you did not hear", onclick: () => phone.close() }));
  if (!phone.open) phone.showModal();
  if (straightAway) return answer(p.his.call, p);
  while (phone.open && phone.classList.contains("ringing")) { trill(); await wait(2000); }
}

function voicemail(e, status = "left you a voicemail") {
  wakeSound();
  $("#phone").showModal();
  answer(e, null, status);
}

async function answer({ words, id }, p, status = "on the phone") {
  const parts = words.split(" ");
  $("#phone").classList.remove("ringing");
  $("#words").textContent = "";
  $("#call-status").textContent = status;
  $("#keys").replaceChildren();
  const end = () => {
    $("#words").textContent = words;
    if (p) $("#call-status").textContent = "is waiting for you to say something";
    $("#keys").replaceChildren(
      p ? el("button", { className: "go", textContent: "Copy his homework", onclick: () => { $("#phone").close(); copy(p); } }) : el("button", { className: "go", textContent: "Play it again", onclick: () => answer({ words, id }, p, status) }),
      el("button", { className: "go quiet", textContent: "Hang up", onclick: () => $("#phone").close() }));
  };
  audio.src = `/calls/${id}.mp3?voice=rohan`;
  audio.ontimeupdate = () => { if (audio.duration) $("#words").textContent = parts.slice(0, Math.ceil((audio.currentTime / audio.duration) * parts.length) + 1).join(" "); };
  audio.onended = audio.onerror = end;
  const playing = audio.play();
  if (playing) playing.catch(end); // some browsers want another tap, so then he shows his words at once
}
$("#phone").addEventListener("close", () => { audio.pause(); $("#phone").classList.remove("ringing"); });

// The homework --------------------------------------------------------------------------------------------------------

async function copy(p) {
  const { id } = p.his.homework;
  const paper = await post(`/api/copy/${id}`).catch(() => p.his.homework);
  p.copied = true;
  draw();
  $("#paper-title").textContent = paper.title;
  const late = Math.floor((Date.now() - new Date(paper.made_at)) / 864e5);
  $("#paper-late").textContent = late ? `He wrote this on ${day(paper.made_at)}. That was ${late} day${late > 1 ? "s" : ""} ago. Check the dates before you send it.` : "";
  $("#paper-body").textContent = paper.body;
  $("#proof").replaceChildren(...(paper.proof.length ? [el("h3", { textContent: "Where the facts come from" })] : []),
    ...paper.proof.map((q) => el("p", {}, el("b", { textContent: `${q.paper.replaceAll("-", " ")}, line ${q.line}` }), ` \u201c${q.exact_words}\u201d`)));
  $("#paper-save").href = URL.createObjectURL(new Blob([paper.body], { type: "text/plain" }));
  $("#paper-save").download = `${paper.title}.txt`;
  $("#paper-copy").textContent = "Copy the text";
  $("#paper-copy").onclick = async () => { await navigator.clipboard.writeText(paper.body); $("#paper-copy").textContent = "Copied. He will never let you forget it."; };
  $("#paper").showModal();
}
$("#paper-close").onclick = () => $("#paper").close();

// The microphone ------------------------------------------------------------------------------------------------------

const mic = $("#mic");
let recorder;
if (!navigator.mediaDevices || !window.MediaRecorder) mic.hidden = true;
mic.onclick = async () => {
  if (recorder?.state === "recording") return recorder.stop();
  oops("");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true }), parts = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (e) => parts.push(e.data);
    recorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      mic.setAttribute("aria-pressed", "false");
      mic.firstElementChild.textContent = "Speak";
      const heard = new Blob(parts, { type: recorder.mimeType });
      try {
        const { text } = await api("/api/listen", { method: "POST", headers: { "content-type": recorder.mimeType || "audio/webm" }, body: heard });
        if (!text) return oops("I could not hear that. Try once more, a little louder.");
        $("#promise").value = text;
        $(".say .go").focus();
      } catch (problem) { oops(problem.message); }
    };
    recorder.start();
    mic.setAttribute("aria-pressed", "true");
    mic.firstElementChild.textContent = "Stop";
    setTimeout(() => recorder.state === "recording" && recorder.stop(), 10000);
  } catch { oops("The browser did not let me use the microphone. Typing works too."); }
};

// Go ------------------------------------------------------------------------------------------------------------------

draw();
for (let tries = 0; tries < 10; tries++) {
  try { family = await api("/api/family"); oops(""); draw(); break; } catch { oops("Your cousin is still waking up. One moment\u2026"); await wait(2000); }
}
