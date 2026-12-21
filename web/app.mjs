import {matches,selectPair,offsets} from "./model.mjs";

const get = id => document.getElementById(id);
const rows = Array.from(document.querySelectorAll(".choices li"));
function filter() {
  let shown = 0;
  for (const row of rows) {
    row.hidden = !matches(row.dataset.words,row.dataset.outcome,get("term").value,get("outcome").value);
    if (!row.hidden) shown++;
  }
  get("found").textContent = shown ? shown+" of "+rows.length+" files" : "No matches. Try fewer words.";
}
function reset() {
  get("term").value = get("outcome").value = "";
  filter();
}
if (get("term")) {
  get("term").addEventListener("input",filter);
  get("outcome").addEventListener("change",filter);
  get("clear").addEventListener("click",() => {reset();get("term").focus()});
  filter();
}

function add(parent,tag,text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  parent.append(node);
  return node;
}
function compare(records) {
  const pair = get("pair");
  pair.replaceChildren();
  const events = records.map(file => Array.from(file.querySelectorAll(".event")));
  const spans = events.map(rows => offsets(rows.map(row => row.dataset.day)));
  const scale = Math.max(1,...spans.map(days => days.at(-1)));
  records.forEach((file,i) => {
    const column = add(pair,"div");
    add(column,"span",file.querySelector(".ref").textContent).className = "ref";
    const link = add(add(column,"h3"),"a",file.querySelector("h2").textContent);
    link.href = file.querySelector(".permalink").href;
    add(column,"p",file.querySelector(".stamp").textContent);
    const track = add(column,"div");
    track.className = "track";
    track.setAttribute("aria-hidden","true");
    const days = spans[i];
    add(track,"i").style.width = 100*days.at(-1)/scale+"%";
    days.forEach((elapsed,j) => {
      const point = add(track,"span");
      point.style.left = 100*elapsed/scale+"%";
      const event = events[i][j];
      point.title = event.querySelector("time").textContent+" · "+event.querySelector("h3").textContent;
    });
    add(column,"b",days.at(-1).toLocaleString("en-CA")+" days");
    add(column,"p",events[i][0].querySelector("time").textContent+" – "+events[i].at(-1).querySelector("time").textContent);
    add(column,"p",file.querySelector(".finding").textContent).style.marginTop = ".65rem";
  });
}
function reader(output) {
  const first = output.dataset.first;
  const sheets = new Map([[first,output.firstElementChild.cloneNode(true)]]);
  for (const template of document.querySelectorAll("template[data-sheet]")) {
    sheets.set(template.dataset.sheet,template.content.firstElementChild);
  }
  const links = Array.from(document.querySelectorAll("[data-open]"));
  const second = get("second");
  let [a,b] = selectPair(new URLSearchParams(location.search),sheets,first);
  function show(change = true) {
    if (a === b) b = "";
    if (output.firstElementChild.dataset.id !== a) output.replaceChildren(sheets.get(a).cloneNode(true));
    for (const option of second.options) option.disabled = option.value === a;
    second.value = b;
    for (const link of links) {
      if (link.dataset.open === a) link.setAttribute("aria-current","true");
      else link.removeAttribute("aria-current");
    }
    get("contrast").hidden = !b;
    const url = new URL("./",location.href);
    if (a !== first || b) url.searchParams.set("file",a);
    if (b) {
      url.searchParams.set("with",b);
      compare([sheets.get(a),sheets.get(b)]);
      get("share").href = url.href+"#compare";
    }
    if (change) history.replaceState(null,"",url);
  }
  for (const link of links) link.addEventListener("click",event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    a = link.dataset.open;
    show();
    (b ? second : output).focus({preventScroll:true});
    const pane = get("compare");
    if (pane.getBoundingClientRect().top < 0 || matchMedia("(max-width:820px)").matches)
      pane.scrollIntoView({block:"start"});
  });
  second.addEventListener("change",() => {b = second.value;show()});
  get("swap").addEventListener("click",() => {
    [a,b] = [b,a];
    reset();
    show();
  });
  get("single").addEventListener("click",() => {
    b = "";
    show();
    second.focus();
  });
  show(false);
}
if (get("selected")) reader(get("selected"));
document.addEventListener("click",event => {if (event.target.closest(".print")) window.print()});
document.documentElement.classList.add("ready");
