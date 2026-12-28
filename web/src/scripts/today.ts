import { find, make, wordCard } from "./dom";
import type { Word } from "./types";

const box = find("today");
try {
  const response = await fetch("/v1/word-of-the-day");
  if (!response.ok) throw new Error(String(response.status));
  const { word }: { word: Word } = await response.json();
  box.replaceChildren(wordCard(word, "h3"));
} catch {
  box.replaceChildren(make("p", "note", "Today’s word didn’t load. Reload the page to try again."));
}
box.removeAttribute("aria-busy");
