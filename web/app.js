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

let family = { promises: [], you: "Sami", him: "Bilal" };
const mine = []; // promises this visitor made on this page

function row(p) {
  const his = p.his;
  const left = el("div", { className: "cell you" + (p.copied ? " copied" : "") },
    el("p", { className: "promise", textContent: `\u201c${p.text}\u201d` }),
    el("p", { className: "small", textContent: p.copied ? "Copied from your cousin. It still counts. A little." : `Promised on ${day(p.made_at)}. Still not done.` }));
  const right = el("div", { className: "cell him" });
  if (!his) {
    right.append(el("p", { className: "small", textContent: "He is on it." }));
  } else {
    right.append(
      el("h3", { textContent: his.homework.title }),
      el("p", { className: "small", textContent: `Done in ${seconds(his.started_at, his.ended_at)} seconds.` }),
      el("div", { className: "keys" },
        his.call && el("button", { className: "go", textContent: "Hear him brag", onclick: () => ring(p, true) }),
        el("button", { className: "go quiet", textContent: p.copied ? "Read it again" : "Copy his homework", onclick: () => copy(p) })),
      el("details", {}, el("summary", { textContent: "How he did it" }), el("ol", {}, ...his.steps.map((s) => el("li", { textContent: s.text })))));
  }
  return el("article", { className: "pair" }, left, right);
}

function draw() {
  const all = [...mine].reverse().concat(family.promises);
  $("#rows").replaceChildren(...all.map(row));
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
    const { job } = await post("/api/promise", { text });
    const p = { id: job, text, made_at: new Date().toISOString(), copied: false };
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

let sound;
const wakeSound = () => { sound ??= new (window.AudioContext || window.webkitAudioContext)(); sound.resume(); };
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
    el("button", { className: "go", textContent: "Pick up", onclick: () => answer(p) }),
    el("button", { className: "go quiet", textContent: "Pretend you did not hear", onclick: () => phone.close() }));
  if (!phone.open) phone.showModal();
  if (straightAway) return answer(p);
  while (phone.open && phone.classList.contains("ringing")) { trill(); await wait(2000); }
}

async function answer(p) {
  const { words, id } = p.his.call, parts = words.split(" ");
  $("#phone").classList.remove("ringing");
  $("#call-status").textContent = "on the phone";
  $("#keys").replaceChildren();
  const end = () => {
    $("#words").textContent = words;
    $("#call-status").textContent = "is waiting for you to say something";
    $("#keys").replaceChildren(
      el("button", { className: "go", textContent: "Copy his homework", onclick: () => { $("#phone").close(); copy(p); } }),
      el("button", { className: "go quiet", textContent: "Hang up", onclick: () => $("#phone").close() }));
  };
  audio.src = `/calls/${id}.mp3`;
  audio.ontimeupdate = () => { if (audio.duration) $("#words").textContent = parts.slice(0, Math.ceil((audio.currentTime / audio.duration) * parts.length) + 1).join(" "); };
  audio.onended = audio.onerror = end;
  audio.play().catch(end);
}
$("#phone").addEventListener("close", () => { audio.pause(); $("#phone").classList.remove("ringing"); });

// The homework --------------------------------------------------------------------------------------------------------

async function copy(p) {
  const { id } = p.his.homework;
  const paper = await post(`/api/copy/${id}`).catch(() => p.his.homework);
  p.copied = true;
  draw();
  $("#paper-title").textContent = paper.title;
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
api("/api/family").then((f) => { family = f; draw(); }).catch(() => oops("Your cousin is still waking up. Refresh in a few seconds."));
