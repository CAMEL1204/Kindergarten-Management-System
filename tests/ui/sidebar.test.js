"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const read = file => fs.readFileSync(path.join(__dirname, "../..", file), "utf8");
test("Độ tương phản của chữ, trạng thái và dấu focus", () => {
  const colors = new Map([...read("prototype/shared/base.css").matchAll(/--([\w-]+):\s*#([a-f0-9]+);/gi)]
    .map(([,name,hex]) => [name, hex]));
  function luminance(name) {
    const hex = colors.get(name);
    const [r,g,b] = (hex.length===3 ? hex.replace(/./g,"$&$&") : hex).match(/../g).map(pair => {
      const channel = parseInt(pair,16)/255;
      return channel<=0.04045 ? channel/12.92 : ((channel+0.055)/1.055)**2.4;
    });
    return .2126*r+.7152*g+.0722*b;
  }
  const pairs = ["ink","muted","primary","danger","focus","control"].map(name=>[name,"panel"]);
  for (const state of ["neutral","info","pending","success","warning","danger","locked"]) {
    pairs.push([state+"-fg",state+"-bg"]);
  }
  for (const [fg,bg] of pairs) {
    const [dark,light] = [luminance(fg),luminance(bg)].sort((a,b)=>a-b);
    const ratio = (light+.05)/(dark+.05);
    assert.ok(ratio >= (["control","focus"].includes(fg) ? 3 : 4.5), fg+" / "+bg+" = "+ratio);
  }
});
const bfd = read("docs/analysis/diagrams/bfd-toan-he-thong.md");
const matrix = read("docs/design/ma-tran-chuc-nang.md").split("## Phụ lục B")[1];
const codes = {
  HT: ["bgh"], PHT: ["deputy"], VP: ["vp"], GV: ["gv", "gv2", "gv3"], KT: ["kt"], Bếp: ["bep"],
  Trực: ["truc"], NH: ["nh"], HY: ["hy"], CC: ["cc"], TD: ["td"],
};
const permissions = new Map([...matrix.matchAll(/^\| MH-(\d{2}) \| [^|]+ \| ([^|]+) \|$/gm)]
  .map(([, id, roles]) => [id, roles.split(",").flatMap(role => codes[role.trim()])]));
const leaves = [...bfd.matchAll(/^\| F1\.\d ([^|]+?) \| TV\d \| ([^|]+?) \| MH-(\d{2}) \|/gm)]
  .map(([, group, label, id]) => ({ group, label, id }));
const demo = { roles: {}, screens: {}, menuGroups: [] };
for (const role of Object.values(codes).flat()) demo.roles[role] = role;
for (const { group, label, id } of leaves) {
  if (demo.menuGroups.at(-1)?.[0] !== group) demo.menuGroups.push([group, []]);
  demo.menuGroups.at(-1)[1].push(id);
  demo.screens[id] = { menuLabel: label, roles: permissions.get(id) };
}

const desktop = {};
const mobile = {};
const document = {
  addEventListener() {},
  querySelector() { return null; },
  getElementById: id => id === "sidebar" ? desktop : mobile,
};
function localContext(search = "") {
  const context = vm.createContext({ window: {}, document, URLSearchParams, location: { search } });
  vm.runInContext(read("prototype/shared/scenario.js"), context);
  vm.runInContext(read("prototype/shared/navigation.js"), context);
  return context.window.DemoNav;
}

const nav = localContext();
const href = id => `../mh-${id}/index.html`;

function menuRows(html) {
  const mainNav = html.match(/<nav[^>]*>(.*?)<\/nav>/s)[1];
  return [...mainNav.matchAll(/<(?:p|summary) class="nav-group">([^<]+)<\/(?:p|summary)>|<a[^>]* href="(?:\.\.\/)?mh-(\d{2})\/index\.html[^>]*>([^<]+)<\/a>/g)]
    .map(([, group, id, label]) => group || [id, label]);
}

function expectedRows(role) {
  const rows = [];
  let lastGroup;
  for (const { group, label, id } of leaves) {
    if (!permissions.get(id).includes(role)) continue;
    if (group !== lastGroup) rows.push(group);
    rows.push([id, label]);
    lastGroup = group;
  }
  return rows;
}

test("Sidebar theo đúng tên và thứ tự BFD cho cả 13 vai trò máy chủ", () => {
  assert.equal(leaves.length, 14);
  assert.equal(Object.keys(demo.roles).length, 13);
  for (const role of Object.keys(demo.roles)) {
    const expected = expectedRows(role);
    const screen = expected[1][0];
    const html = nav.renderRoleSidebar(demo, role, href, "../index.html", screen);
    assert.deepEqual(menuRows(html), expected, role);
    assert.equal((html.match(/aria-current="page"/g) || []).length, 1, role);
    assert.equal((html.match(/<details class="nav-branch" open>/g) || []).length, 1, role);
    assert.match(html, /<details class="nav-branch" open>[^]*?aria-current="page"[^]*?<\/details>/);
    assert.doesNotMatch(html, /Việc chờ duyệt/);
    assert.doesNotMatch(nav.renderRoleSidebar(demo, role, href, "../index.html"), /aria-current/);
  }
});

test("Sidebar mở sẵn đúng nhánh của màn hình hiện tại", () => {
  const html = nav.renderRoleSidebar(demo, "bgh", href, "../index.html", "14");
  const branches = [...html.matchAll(/<details class="nav-branch"( open)?>(.*?)<\/details>/gs)];
  assert.equal(branches.length, 7);
  assert.match(branches.find(([,open]) => open)[2], /aria-current="page">Quản lý báo cáo/);
  assert.equal(branches.filter(([,open]) => open).length, 1);
});

test("Vai trò đã mất hiệu lực không còn mục hoặc tiêu đề nhóm", () => {
  const expired = { ...demo, roles: { vp: "Văn phòng" } };
  assert.deepEqual(menuRows(nav.renderRoleSidebar(expired, "nh", href, "../index.html")), []);
});

test("Liên kết vai trò trên Hub chỉ có vai chính và quyền chuyên trách đang hiệu lực", () => {
  const active = { ...demo, roles: { vp: "Văn phòng", nh: "Duyệt nhận trẻ hộ" } };
  const href = role => "?" + new URLSearchParams({hub:"1", role, date:"2026-10-12", time:"16:15"});
  const html = nav.renderHubRoles(active, "vp", href);
  assert.match(html, /^<details class="hub-roles"><summary>Chuyển vai trò<\/summary>/);
  assert.match(html, /<nav[^>]*aria-label="Vai trò được cấp"/);
  assert.match(html, /role=vp&amp;date=2026-10-12&amp;time=16%3A15" aria-current="page">Văn phòng/);
  assert.match(html, /role=nh&amp;date=2026-10-12&amp;time=16%3A15">Duyệt nhận trẻ hộ/);
  assert.doesNotMatch(html, /<select|role=hy/);
  assert.equal(nav.renderHubRoles({ ...active, roles: { vp: "Văn phòng" } }, "vp", href), "");
});

test("Hàng đợi gom nhóm theo BFD, bỏ mục ngoài quyền và giữ các tác vụ cùng màn hình", () => {
  const items = ["10", "09", "14", "04", "06", "02", "08", "02", "01"].map((screen, index) => ({screen, index}));
  for (const role of Object.keys(demo.roles)) {
    const orderedIds = leaves.filter(item => permissions.get(item.id).includes(role)).map(item => item.id);
    const expected = orderedIds.flatMap(id => items.filter(item => item.screen === id).map(item => item.index));
    const groups = nav.queueGroups(demo, role, items);
    assert.equal(groups.flatMap(([, rows]) => rows).map(item => item.index).join(","), expected.join(","), role);
    assert.ok(groups.every(([, rows]) => rows.length > 0), role);
  }
});

test("Sidebar và hub bản tĩnh dùng cùng thứ tự BFD cho 13 vai trò", () => {
  assert.deepEqual(Object.keys(nav.roles).sort(), Object.keys(demo.roles).sort());
  for (const role of Object.keys(demo.roles)) {
    const expected = expectedRows(role);
    nav.paint(expected[1][0], role, "menu");
    assert.deepEqual(menuRows(desktop.innerHTML), expected, role);
    assert.deepEqual(menuRows(mobile.innerHTML), expected, role);
    assert.deepEqual(menuRows(`<nav>${nav.renderLocalHub(role)}</nav>`), expected, role);
  }
  for (const { id, label } of leaves) assert.equal(nav.screenTitle(id), label);
});

test("Liên kết bản tĩnh giữ vai trò khi kịch bản dùng dữ liệu chung", () => {
  const deputy = localContext("?role=deputy");
  deputy.paint("03", deputy.localRole(deputy.scenarioRole("deputy")), "menu");
  assert.deepEqual(menuRows(desktop.innerHTML), expectedRows("deputy"));
  assert.match(desktop.innerHTML, /mh-03\/index.html\?role=deputy/);
  assert.equal(deputy.canOpenLocal("01", "deputy"), false);
  assert.equal(deputy.canOpenLocal("08", "bgh"), false);
});

test("Hub và sidebar tĩnh bỏ quyền chuyên trách khi hết hạn", () => {
  const expired = localContext("?date=2026-10-17&time=16%3A40");
  for (const [role, screen] of Object.entries({truc:"08", nh:"08", hy:"08", cc:"09", td:"10"})) {
    assert.equal(expired.canOpenLocal(screen, role), false, role);
    assert.equal(expired.renderLocalHub(role), "", role);
    expired.paint(screen, role, "menu");
    assert.deepEqual(menuRows(desktop.innerHTML), [], role);
  }
});
