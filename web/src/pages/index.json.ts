import words from "../data/words.json";
import type { Row } from "../scripts/types";

/** A small list for instant matches while the API is still answering. */
export const GET = () =>
  Response.json(words.map((w): Row => [w.slug, w.roman, w.urdu, w.devanagari, w.english]));
