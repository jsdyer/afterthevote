import test from "node:test";
import assert from "node:assert/strict";
import {matches,offsets,selectPair} from "../web/model.mjs";

test("search accepts changed headings, accents, numbers and reordered terms",()=>{
  const corpus="A47 Breaking up with the X speaker updates 11254 mémos";
  assert.ok(matches(corpus,"Public evidence","11254  SPEAKER  memos",""));
  assert.ok(matches(corpus,"Public evidence","a47","Public evidence"));
  assert.ok(!matches(corpus,"Public evidence","A47","Scaled back"));
  assert.ok(!matches(corpus,"Public evidence","<script>",""));
});
test("public file links ignore invalid IDs and self-comparison",()=>{
  const read=query=>selectPair(new URLSearchParams(query),new Set(["speaker-updates","cornwall","future"]),"speaker-updates");
  assert.deepEqual(read(""),["speaker-updates",""]);
  assert.deepEqual(read("file=../../&with=speaker-updates"),["speaker-updates",""]);
  assert.deepEqual(read("file=cornwall&with=cornwall"),["cornwall",""]);
  assert.deepEqual(read("file=future&with=cornwall"),["future","cornwall"]);
});
test("evidence spans count calendar days across leap years and clock changes",()=>{
  assert.deepEqual(offsets(["2024-02-28","2024-03-01","2024-03-12"]),[0,2,13]);
  assert.deepEqual(offsets(["2025-12-10","2026-12-21"]),[0,376]);
});
