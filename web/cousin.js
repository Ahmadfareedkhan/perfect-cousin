const el = (tag, props = {}, ...kids) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...kids.filter((k) => k != null));
  return node;
};
const voice = new Audio();
const when = (t) => new Date(t).toLocaleString("en-GB", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });

const { born, promises } = await (await fetch("/api/family")).json();
if (born) document.querySelector("#born").textContent =
  `Copied from Sami's computer on ${when(born.at)}, from checkpoint ${born.checkpoint}, in ${born.seconds} seconds. ` +
  "Same memories, same papers, same promises. Different afternoon.";

document.querySelector("#wall").append(...promises.filter((p) => p.his).map(({ text, his }) => el("article", { className: "frame" },
  el("p", { className: "small", textContent: `Sami said: \u201c${text}\u201d` }),
  el("h3", { textContent: his.homework.title }),
  el("p", { className: "small", textContent: `Finished ${when(his.ended_at)}. ${his.homework.proof.length} quotes checked against his papers.` }),
  el("div", { className: "keys" }, his.call && el("button", { className: "go", textContent: "Let me tell you about it", onclick: () => { voice.src = `/calls/${his.call.id}.mp3`; voice.play(); } })),
  el("details", {}, el("summary", { textContent: "Read it" }), el("pre", { textContent: his.homework.body })))));
