// The plain words of Settings > Usage (usage.js): what each row of GET /api/usage says, never its raw numbers.
// A time comes as an ISO time in UTC and is told in this screen's own time.
//
//   whenLocal(iso, now) -> "today at 19:00" | "tomorrow at 19:00" | "on 29 November at 19:53" | ""
//   money(usd) -> "$0.00" | "under $0.01" | "$1.24"
//   decisionsRow(row, now), voiceRow(row, now), geminiRow(row) ->
//     {name, by, off?, used?, limit?, words: [lines], link?: {href, text}}

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];
const DAY_MS = 24 * 60 * 60 * 1000;

const whole = (n) => Math.round(Number(n) || 0).toLocaleString("en-US");
const two = (n) => String(n).padStart(2, "0");
const dayStart = (date) => new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();

export function whenLocal(iso, now = new Date()) {
  const date = new Date(iso);
  if (!iso || Number.isNaN(date.getTime())) return "";
  const clock = `${two(date.getHours())}:${two(date.getMinutes())}`;
  const days = Math.round((dayStart(date) - dayStart(now)) / DAY_MS);
  if (days === 0) return `today at ${clock}`;
  if (days === 1) return `tomorrow at ${clock}`;
  return `on ${date.getDate()} ${MONTHS[date.getMonth()]} at ${clock}`;
}

export function money(usd) {
  const value = Number(usd) || 0;
  if (value > 0 && value < 0.005) return "under $0.01";
  return `$${value.toFixed(2)}`;
}

function planName(plan) {
  const name = String(plan || "").trim();
  return name ? `${name[0].toUpperCase()}${name.slice(1)} plan. ` : "";
}

export function decisionsRow(row, now) {
  const base = { name: "Decisions", by: "Cloudflare" };
  if (row.off) return { ...base, off: true, words: [row.off] };
  const left = Math.max(0, row.cap - row.used);
  const main =
    left < 0.5
      ? "None left today: the world's small choices are made by code until it starts again."
      : `${whole(left)} of ${whole(row.cap)} neurons left today.`;
  const cap = whole(row.cap);
  const about = `${whole(row.used)} used. The game stops at ${cap}; Cloudflare's free allowance is ${whole(row.free)} a day.`;
  const words = [main, about];
  const when = whenLocal(row.resets, now);
  if (when) words.push(`Starts again ${when} (00:00 UTC).`);
  return { ...base, used: row.used, limit: row.cap, words };
}

export function voiceRow(row, now) {
  const base = { name: "Voices", by: "ElevenLabs" };
  if (row.off) return { ...base, off: true, words: [row.off] };
  const left = Math.max(0, row.limit - row.used);
  const words = [
    `${whole(left)} of ${whole(row.limit)} characters left.`,
    `${planName(row.plan)}${whole(row.used)} used this period.`,
  ];
  const when = whenLocal(row.resets, now);
  if (when) words.push(`Starts again ${when}.`);
  return { ...base, used: row.used, limit: row.limit, words };
}

export function geminiRow(row) {
  const calls = Number(row.calls) || 0;
  const counted = `${whole(calls)} ${calls === 1 ? "call" : "calls"} this month`;
  return {
    name: "Gemini",
    by: "the DM's brain, when chosen",
    words: [
      `About ${money(row.today)} today, ${money(row.month)} this month.`,
      `Counted by the game: ${counted}. Google keeps the real figure.`,
    ],
    link: { href: row.link, text: "Open Google's usage page" },
  };
}
