// Variants of one model (docs/contracts.md 1.4): an entry of content/catalog/figures.json with `of: "<key>"` is the
// same model as the entry it names, with its own size, tall, tint and looks. The page fetches the catalogue as it is
// written, so it resolves the variants the way the server does (game/content/variants.py).
//
//   withVariants(figures) -> figures   every entry complete; a variant keeps `of`. One of nothing or of a variant
//                                      is left as written with a `fault`, which its model load throws (models.js):
//                                      an error on the board, never a stand-in.

const MODEL_FIELDS = ["file", "clips", "bones", "front", "moves", "hide", "emotes", "offsets"];

function faultOf(entry, figures) {
  const base = figures[entry.of];
  if (!base) return `it is a variant of ${entry.of}, which is not in the catalogue`;
  if (base.of) return `it is a variant of ${entry.of}, which is itself a variant`;
  return null;
}

function resolved(entry, figures) {
  if (!entry.of) return entry;
  const fault = faultOf(entry, figures);
  if (fault) return { ...entry, fault };
  const own = Object.fromEntries(Object.entries(entry).filter(([key]) => !MODEL_FIELDS.includes(key)));
  return { ...figures[entry.of], ...own };
}

export function withVariants(figures) {
  const out = {};
  for (const [key, entry] of Object.entries(figures || {})) out[key] = resolved(entry, figures);
  return out;
}
