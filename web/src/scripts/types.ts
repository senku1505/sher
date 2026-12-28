/** One dictionary entry, as the API returns it and as words.json stores it. */
export interface Word {
  slug: string;
  roman: string;
  urdu: string;
  devanagari: string;
  part_of_speech: string;
  english: string;
  hindi: string;
  theme: string;
  origin: string | null;
  related: string[];
  example: { lines: string[]; poet: string; url: string } | null;
  sources: { name: string; url: string; licence: string; covers: string }[];
  verified: boolean;
}

/** The few fields a search result needs: slug, roman, urdu, devanagari, english. */
export type Row = [string, string, string, string, string];
