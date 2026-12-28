import type { Row, Word } from "./types";

/** Make an element. Text is always set as text, never as HTML. */
export function make(tag: string, className = "", text = "", lang = ""): HTMLElement {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  if (lang) element.lang = lang;
  if (lang === "ur") element.dir = "rtl";
  return element;
}

export function find<T extends HTMLElement>(id: string): T {
  const element = document.getElementById(id);
  if (!element) throw new Error(`#${id} is missing from the page`);
  return element as T;
}

/** The same markup as components/WordRow.astro. */
export function wordRow([slug, roman, urdu, devanagari, english]: Row): HTMLElement {
  const item = make("li");
  const link = make("a", "row") as HTMLAnchorElement;
  link.href = `/words/${slug}`;
  link.append(
    make("span", "row-roman", roman),
    make("span", "row-devanagari", devanagari, "hi"),
    make("span", "row-english", english),
    make("span", "row-urdu", urdu, "ur"),
  );
  item.append(link);
  return item;
}

/** A short entry: the three scripts, both meanings and a link to the full page. */
export function wordCard(word: Word, level: "h2" | "h3"): HTMLElement {
  const card = make("article", "card");
  const heading = make(level, "card-roman");
  const link = make("a", "", word.roman) as HTMLAnchorElement;
  link.href = `/words/${word.slug}`;
  heading.append(link);
  card.append(
    make("p", "card-urdu", word.urdu, "ur"),
    heading,
    make("p", "card-devanagari", word.devanagari, "hi"),
    make("p", "card-english", word.english),
    make("p", "card-hindi", word.hindi, "hi"),
  );
  return card;
}
