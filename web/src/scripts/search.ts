import { find, make, wordRow } from "./dom";
import type { Row, Word } from "./types";

const input = find<HTMLInputElement>("q");
const list = find("results");
const status = find("status");
const browse = find("browse");

let rows: Row[] | undefined;
let request: AbortController | undefined;
let timer = 0;

const plain = (text: string) =>
  text.toLowerCase().normalize("NFD").replace(/[^a-z\u0600-\u06ff\u0900-\u097f]/g, "");

/** Words that simply start with what was typed: shown at once, before the API answers. */
function quickMatches(query: string): Row[] {
  const wanted = plain(query);
  if (!wanted || !rows) return [];
  return rows.filter((row) => row.slice(1, 4).some((s) => plain(s).startsWith(wanted))).slice(0, 10);
}

function show(found: Row[], message: string): void {
  list.replaceChildren(...found.map(wordRow));
  status.textContent = message;
}

async function ask(query: string): Promise<void> {
  request?.abort();
  const mine = (request = new AbortController());
  try {
    const url = `/v1/search?limit=12&q=${encodeURIComponent(query)}`;
    const response = await fetch(url, { signal: mine.signal });
    if (response.status === 429) {
      const seconds = response.headers.get("Retry-After") ?? "60";
      show(quickMatches(query), `Too many searches. Full search is back in ${seconds} seconds.`);
      return;
    }
    if (!response.ok) throw new Error(String(response.status));
    const page: { results: { word: Word }[] } = await response.json();
    const found = page.results.map(
      ({ word: w }): Row => [w.slug, w.roman, w.urdu, w.devanagari, w.english],
    );
    const count = found.length === 1 ? "1 word" : `${found.length} words`;
    show(found, found.length ? count : "");
    if (!found.length) {
      status.append(`No word like “${query}” yet. Try another spelling, or `);
      const link = make("a", "", "browse every word") as HTMLAnchorElement;
      link.href = "/words";
      status.append(link, ".");
    }
  } catch {
    if (mine.signal.aborted) return;
    show(quickMatches(query), "Can’t reach full search, so these are only words that start this way.");
  }
}

function update(): void {
  const query = input.value.trim();
  clearTimeout(timer);
  history.replaceState(null, "", query ? `/?q=${encodeURIComponent(query)}` : "/");
  browse.hidden = query !== "";
  if (!query) {
    request?.abort();
    show([], "");
    return;
  }
  const quick = quickMatches(query);
  if (quick.length) show(quick, "");
  else if (!list.children.length) status.textContent = "Searching…";
  timer = window.setTimeout(() => void ask(query), 120);
}

async function loadRows(): Promise<void> {
  try {
    rows ??= (await (await fetch("/index.json")).json()) as Row[];
  } catch {
    // Quick matches are only a head start. The API still answers without them.
  }
}

input.addEventListener("input", update);
input.addEventListener("focus", () => void loadRows(), { once: true });
input.form?.addEventListener("submit", (event) => {
  event.preventDefault();
  update();
});

const shared = new URLSearchParams(location.search).get("q");
if (shared) input.value = shared.slice(0, 80);
if (input.value) void loadRows().then(update);
