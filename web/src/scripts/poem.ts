import { find, make, wordCard } from "./dom";
import type { Word } from "./types";

interface Explanation {
  tokens: { text: string; slugs: string[] }[];
  words: Record<string, Word>;
}

const form = find<HTMLFormElement>("poem-form");
const text = find<HTMLTextAreaElement>("poem");
const submit = find<HTMLButtonElement>("explain");
const sample = find<HTMLButtonElement>("sample");
const status = find("status");
const reading = find("reading");
const verse = find("verse");
const panel = find("panel");
const meaning = find("meaning");
const close = find<HTMLButtonElement>("close");
let chosen: HTMLButtonElement | undefined;

function closePanel(): void {
  panel.hidden = true;
  chosen?.setAttribute("aria-expanded", "false");
  chosen?.focus();
  chosen = undefined;
}

function open(button: HTMLButtonElement, words: Word[]): void {
  chosen?.setAttribute("aria-expanded", "false");
  chosen = button;
  button.setAttribute("aria-expanded", "true");
  const several = words.length > 1 ? [make("p", "note", "This spelling could be any of these.")] : [];
  meaning.replaceChildren(...several, ...words.map((word) => wordCard(word, "h2")));
  panel.hidden = false;
  panel.scrollTop = 0;
  // On a phone the panel covers the lower screen, so bring the chosen word above it.
  if (getComputedStyle(panel).position === "fixed") button.scrollIntoView({ block: "start" });
}

function render({ tokens, words }: Explanation): void {
  panel.hidden = true;
  chosen = undefined;
  let line = make("p");
  line.dir = "auto";
  const lines = [line];
  for (const token of tokens) {
    if (token.text === "\n") {
      line = make("p");
      line.dir = "auto";
      lines.push(line);
      continue;
    }
    const known = token.slugs.flatMap((slug) => words[slug] ?? []);
    if (!known.length) {
      line.append(token.text);
      continue;
    }
    const button = make("button", "known", token.text) as HTMLButtonElement;
    button.type = "button";
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("aria-controls", "panel");
    button.addEventListener("click", () => open(button, known));
    line.append(button);
  }
  verse.replaceChildren(...lines);
  const count = tokens.filter((token) => token.slugs.length).length;
  status.textContent = count
    ? `${count} ${count === 1 ? "word" : "words"} explained. Choose an underlined word.`
    : "Sher doesn’t know any of these words yet.";
  reading.hidden = false;
}

async function explain(): Promise<void> {
  if (!text.value.trim()) {
    status.textContent = "Paste or type a line first.";
    text.focus();
    return;
  }
  submit.disabled = true;
  status.textContent = "Looking up the words…";
  try {
    const response = await fetch("/v1/explain", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text.value.replace(/\r\n?/g, "\n") }),
    });
    if (response.status === 429) {
      status.textContent = "Too many requests. Wait a minute, then try again.";
      return;
    }
    if (!response.ok) throw new Error(String(response.status));
    render(await response.json());
  } catch {
    status.textContent = "Couldn’t look up the words. Check your connection and try again.";
  } finally {
    submit.disabled = false;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  void explain();
});
sample.addEventListener("click", () => {
  text.value = sample.dataset["text"] ?? "";
  void explain();
});
close.addEventListener("click", closePanel);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !panel.hidden) closePanel();
});
