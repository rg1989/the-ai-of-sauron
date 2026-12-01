// What a spoken line shows on screen: its words without the sound tags the voice reads (<short pause>, <laugh>,
// <whispers>). The server keeps them in the text for the voice; the subtitle and the story log never show them.
//
//   shownText(text) -> string

const TAG = /<[a-z][a-z -]*>/gi;

export function shownText(text) {
  return String(text || "")
    .replace(TAG, " ")
    .replace(/\s+([.,!?;:])/g, "$1")
    .replace(/\s{2,}/g, " ")
    .trim();
}
