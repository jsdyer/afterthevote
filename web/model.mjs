function normalize(value) {
  return value.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
}
export function matches(words,outcome,term,wanted) {
  if (wanted && wanted !== outcome) return false;
  const target = normalize(words);
  return normalize(term).split(/\s+/).every(token => target.includes(token));
}
export function selectPair(params, allowed, fallback) {
  const a = params.get("file"), b = params.get("with");
  const first = allowed.has(a) ? a : fallback;
  return [first, b !== first && allowed.has(b) ? b : ""];
}
export function offsets(days) {
  const start = Date.parse(days[0]);
  return days.map(day => (Date.parse(day) - start) / 86400000);
}
