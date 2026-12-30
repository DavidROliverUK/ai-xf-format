// E21, H5 and the writing test. One question a call: GATEWAY_BASE_URL=… GATEWAY_API_KEY=… bun models.ts <model> <out.json>
const [model, out] = process.argv.slice(2) as [string, string], here = import.meta.dir, load = (f: string) => Bun.file(`${here}/${f}`).json();
async function ask(text: string) {
  for (let t = 0; t < 2; t++) try {
    const r = await fetch(process.env.GATEWAY_BASE_URL + "/chat/completions", { method: "POST", signal: AbortSignal.timeout(120_000), headers: { "content-type": "application/json", authorization: `Bearer ${process.env.GATEWAY_API_KEY}` }, body: JSON.stringify({ model, max_tokens: 1200, reasoning_effort: "low", messages: [{ role: "user", content: text }] }) });
    const j = (await r.json()) as any, got = j?.choices?.[0]?.message?.content?.trim(); if (got) return { got: got as string, tokens: j.usage?.prompt_tokens as number };
  } catch {}
  return { got: null, tokens: 0 };
}
const HOW = "typed (a person typed the words), copied (word for word from a source), computed (worked out by a program), written (composed by an AI model), merged (taken in from another note)";
const jobs: (() => Promise<any>)[] = [];
for (const q of await load("questions.json")) if (q.type !== "what") for (const f of ["A", "B", "C"]) jobs.push(async () => {
  const r = await ask(`Below is the recorded history of one note, newest first.\n\n${q[f]}\n\nQuestion: ${q.ask}\nIf the answer is one of several kinds, they are: ${q.type === "how" ? HOW : "not needed here"}.\nAnswer only from what is recorded above. Reply with the value alone, copied exactly. If the history does not say, reply NOT RECORDED.`);
  return { test: "read", format: f, type: q.type, id: q.id, day: q.day, answer: q.answer, ...r };
});
const DID: Record<string, (c: any) => string> = { typed: (c) => `${c.by} typed the new text into the editor themselves`, copied: () => "the new text was copied word for word out of the source", computed: () => "a script worked out the new text from the data, with no model involved", written: (c) => `the language model behind ${c.by} composed the new text`, merged: () => "the new text was taken in from another note that was closed" };
for (const c of await load("writing.json")) jobs.push(async () => {
  const r = await ask(`You keep the notes for a small shop. A change has just been saved, and you must record it.\n\nThe clock says ${c.at}. The change was made by ${c.by}. ${c.why.length ? `It was made because of ${c.why.join(" and ")}.` : "Nobody said why."} What happened: ${DID[c.how]!(c)}.\nThe note \`${c.id}\` used to say: ${c.old}\nIt now says: ${c.new}\n\nReply with one JSON object and nothing else, with these keys: "at" (the date and time, exactly as the clock gives it), "by" (who or what made the change), "how" (one of: ${HOW}), "why" (a list of the names of what caused it, or an empty list if no cause was given).`);
  let j: any = null; try { j = JSON.parse(r.got!.slice(r.got!.indexOf("{"), r.got!.lastIndexOf("}") + 1)); } catch {}
  return { test: "write", id: c.id, want: { at: c.at, by: c.by, how: c.how, why: c.why }, wrong: j ? ["at", "by", "how", "why"].filter((k) => JSON.stringify(j[k]) !== JSON.stringify(c[k])) : ["unreadable"], ...r };
});
const rows: any[] = []; await Promise.all(Array.from({ length: 2 }, async () => { for (let j; (j = jobs.shift()); ) rows.push(await j()); }));
await Bun.write(`${here}/${out}`, "[\n" + rows.map((r) => JSON.stringify(r)).join(",\n") + "\n]\n"); console.log(model, rows.length, "answers, missing", rows.filter((r) => !r.got).length, "longest prompt", Math.max(...rows.map((r) => r.tokens)));
