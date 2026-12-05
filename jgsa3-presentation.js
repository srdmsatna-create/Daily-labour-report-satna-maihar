"use strict";

const statusLine = document.getElementById("status");
const source = document.getElementById("source");
const ppt = document.getElementById("ppt");
const printButton = document.getElementById("print");
const districtNames = { SATNA: "सतना", MAIHAR: "मैहर" };
const expectedCounts = { SATNA: 5, MAIHAR: 3 };

function rowsFor(current, previous, district) {
  const oldScores = new Map(previous?.rows.map(row => [row.block, Number(row.score)]));
  return current.rows.filter(row => row.district === district)
    .sort((a, b) => a.rank - b.rank || a.block.localeCompare(b.block))
    .map(row => {
      const oldScore = oldScores.get(row.block);
      const change = oldScore === undefined ? null : Number(row.score) - oldScore;
      return [row.block, row.rank, row.score, oldScore ?? "—",
        change === null ? "—" : (change > 0 ? "+" : "") + Number(change.toFixed(4))];
    });
}

function makeTable(headers, rows) {
  const table = document.createElement("table");
  const headings = table.createTHead().insertRow();
  for (const label of headers) {
    const heading = document.createElement("th");
    heading.scope = "col";
    heading.textContent = label;
    headings.append(heading);
  }
  const body = table.createTBody();
  for (const values of rows) {
    const row = body.insertRow();
    for (const value of values) row.insertCell().textContent = value;
  }
  return table;
}

async function loadRankings() {
  const response = await fetch("data/jgsa3-rankings.json", { cache: "no-cache" });
  if (!response.ok) throw new Error("Ranking snapshot unavailable");
  const { current, previous } = await response.json();
  const comparison = previous ? ` • पिछला सत्यापित दिनांक ${previous.sourceDate}` : "";
  const headers = ["जनपद", "पोर्टल रैंक", "अंक / 100", "पिछले अंक", "बदलाव"];
  const groups = Object.entries(districtNames).map(([key, name]) => ({
    name, rows: rowsFor(current, previous, key),
  }));
  if (current.rows.length !== 8 || groups.some((group, i) =>
    group.rows.length !== Object.values(expectedCounts)[i])) {
    throw new Error("Ranking snapshot incomplete");
  }
  const checkedToday = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Kolkata" }).format(new Date());
  const dateLine = `आधिकारिक डेटा दिनांक ${current.sourceDate}${comparison}`;
  const label = current.sourceDate === checkedToday ? dateLine : `${dateLine} • अंतिम सत्यापित स्नैपशॉट`;
  const sections = document.createDocumentFragment();
  for (const { name, rows } of groups) {
    const section = document.createElement("section");
    const heading = document.createElement("h2");
    heading.textContent = `${name} • ${rows.length} जनपद`;
    const wrap = document.createElement("div");
    wrap.className = "table-wrap";
    wrap.append(makeTable(headers, rows));
    section.append(heading, wrap);
    sections.append(section);
  }
  document.getElementById("rankings").replaceChildren(sections);
  statusLine.textContent = label;
  source.href = current.source;
  printButton.disabled = false;
  printButton.onclick = () => window.print();
  ppt.disabled = typeof PptxGenJS === "undefined";
  ppt.onclick = async () => {
    ppt.disabled = true;
    try {
      const deck = new PptxGenJS();
      deck.layout = "LAYOUT_WIDE";
      deck.title = `Jal Ganga 3.0 — ${current.sourceDate}`;
      for (const { name, rows } of groups) {
        const slide = deck.addSlide();
        slide.addText(`जल गंगा 3.0 — ${name} • ${rows.length} जनपद`,
          { x: .55, y: .45, w: 12.2, h: .55, fontSize: 28, bold: true, color: "075744", fontFace: "Nirmala UI" });
        slide.addText(dateLine, { x: .55, y: 1.15, w: 12.1, h: .4, fontSize: 15, fontFace: "Nirmala UI" });
        slide.addTable([headers.map(text => ({ text, options: { bold: true, color: "FFFFFF", fill: { color: "075744" } } })), ...rows.map(row => row.map(String))],
          { x: .55, y: 1.85, w: 12.15, colW: [3.6, 2.1, 2.1, 2.2, 2.15], fontFace: "Nirmala UI",
            fontSize: 16, rowH: .55, border: { type: "solid", color: "A5BAAE", pt: .7 } });
        slide.addText("आधिकारिक जनपद रैंकिंग", { x: .55, y: 6.6, w: 6, h: .3, fontSize: 12,
          fontFace: "Nirmala UI", color: "075744", hyperlink: { url: current.source } });
      }
      await deck.writeFile({ fileName: `Jal_Ganga_3_Rankings_${current.sourceDate}.pptx` });
      statusLine.textContent = label;
    } catch {
      statusLine.textContent = `${label} • PPTX डाउनलोड विफल।`;
    } finally {
      ppt.disabled = false;
    }
  };
}

loadRankings().catch(() => {
  statusLine.textContent = "सत्यापित जल गंगा 3.0 रैंकिंग उपलब्ध नहीं है। आधिकारिक स्रोत खोलें।";
});
