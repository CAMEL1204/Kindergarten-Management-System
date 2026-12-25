"use strict";

const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const fs = require("node:fs/promises");
const { existsSync } = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const readline = require("node:readline");
const test = require("node:test");
const { pathToFileURL } = require("node:url");
const { setTimeout: sleep } = require("node:timers/promises");

const root = path.resolve(__dirname, "../..");
const edge = [
  process.env.EDGE_PATH,
  ...[process.env["ProgramFiles(x86)"], process.env.ProgramFiles].filter(Boolean)
    .map(dir => path.join(dir, "Microsoft", "Edge", "Application", "msedge.exe")),
  "/usr/bin/microsoft-edge",
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
].find(file => file && existsSync(file));

const appServer = [
  "import sys, threading",
  "from pathlib import Path",
  "from http.server import ThreadingHTTPServer",
  "from src.app import Application",
  "from src.presentation.http_server import make_handler, with_clock",
  "from tests.support import make_settings",
  "app = Application(make_settings(Path(sys.argv[1]), demo={'login_file': None}))",
  "app.prepare()",
  "def follow_clock():",
  "    for line in sys.stdin:",
  "        app.settings = with_clock(app.settings, *line.split())",
  "        print('clock', flush=True)",
  "threading.Thread(target=follow_clock, daemon=True).start()",
  "with ThreadingHTTPServer(('127.0.0.1', 0), make_handler(app, quiet=True)) as server:",
  "    print(server.server_port, flush=True)",
  "    server.serve_forever()",
].join("\n");

async function waitFor(check, label) {
  for (let attempt = 0; attempt < 100; attempt++) {
    const result = await check();
    if (result) return result;
    await sleep(100);
  }
  assert.fail("Không nhận được trạng thái: " + label);
}

test("App Shell, Sidebar và FAB ngày giờ trên Edge ở desktop và mobile", {
  skip: !edge && "Không tìm thấy Edge. Đặt EDGE_PATH nếu cài ở vị trí khác.",
  timeout: 45000,
}, async t => {
  const temp = await fs.realpath(os.tmpdir());
  const directory = await fs.mkdtemp(path.join(temp, "kms-clock-"));
  assert.equal(path.dirname(await fs.realpath(directory)), temp);
  const profile = path.join(directory, "edge");
  const server = spawn(process.env.PYTHON || "python", ["-B", "-c", appServer, path.join(directory, "test.db")],
    {cwd:root, stdio:["pipe","pipe","inherit"], windowsHide:true});
  const browser = spawn(edge, ["--headless=new","--no-first-run","--disable-background-networking",
    "--remote-debugging-port=0", "--user-data-dir=" + profile, "about:blank"],
    {stdio:"ignore", windowsHide:true});
  const errors = [];
  for (const child of [server,browser]) child.on("error", error => errors.push(error));
  let socket;
  t.after(async () => {
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({id:0,method:"Browser.close"}));
      socket.close();
    }
    server.kill();
    if (browser.exitCode === null) await Promise.race([once(browser,"exit"),sleep(1000)]);
    if (browser.exitCode === null) browser.kill();
    await fs.rm(directory,{recursive:true,force:true,maxRetries:6,retryDelay:150});
  });

  const output = readline.createInterface({input:server.stdout});
  const port = await Promise.race([
    once(output,"line").then(([line]) => Number(line)),
    once(server,"close").then(() => { throw errors[0] || new Error("Máy chủ thử nghiệm không khởi động."); }),
  ]);
  const setClock = async (day, time) => {
    server.stdin.write(day + " " + time + "\n");
    await once(output,"line");
  };
  const debugPort = await waitFor(async () => {
    if (errors[0]) throw errors[0];
    try {
      return Number((await fs.readFile(path.join(profile,"DevToolsActivePort"),"utf8")).split("\n")[0]);
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
      return null;
    }
  }, "cổng DevTools của Edge");
  const tabs = await (await fetch("http://127.0.0.1:" + debugPort + "/json")).json();
  socket = new WebSocket(tabs.find(tab => tab.type === "page").webSocketDebuggerUrl);
  await once(socket,"open");
  const pending = new Map();
  let id = 0;
  socket.onmessage = ({data}) => {
    const {id, result, error} = JSON.parse(data);
    if (!pending.has(id)) return;
    const {resolve,reject} = pending.get(id);
    pending.delete(id);
    if (error) reject(new Error(error.message));
    else resolve(result);
  };
  const call = (method, params) => new Promise((resolve,reject) => {
    pending.set(++id,{resolve,reject});
    socket.send(JSON.stringify({id,method,params}));
  });
  async function evaluate(expression) {
    const result = await call("Runtime.evaluate", {expression, returnByValue:true, awaitPromise:true});
    assert.equal(result.exceptionDetails, undefined, result.exceptionDetails?.exception?.description);
    return result.result.value;
  }
  const isOpen = () => evaluate("document.querySelector('#api-context').matches(':popover-open')");
  const click = async ({x,y}) => {
    for (const type of ["mousePressed","mouseReleased"]) await call("Input.dispatchMouseEvent",{type,x,y,button:"left",clickCount:1});
  };
  const loginAs = async (username) => {
    assert.equal(await evaluate(`fetch('/api/login', {method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({ten_dang_nhap:${JSON.stringify(username)},mat_khau:'Kms-UAT-2026'})}).then(async response => {
        const result = await response.json();
        if (response.ok) {
          sessionStorage.removeItem('kindergarten-api-role');
          sessionStorage.setItem('kindergarten-session', result.token);
        }
        return response.status;
      })`), 200, username);
  };
  await call("Page.enable");
  await call("Emulation.setDeviceMetricsOverride",{width:1280,height:844,deviceScaleFactor:1,mobile:false});
  const roleByScreen = {
    "01":"bgh", "02":"kt", "03":"deputy", "04":"vp", "05":"vp", "06":"bgh", "07":"vp",
    "08":"vp", "09":"cc", "10":"bep", "11":"bep", "12":"kt", "13":"kt", "14":"bgh",
  };
  for (const [screen, role] of Object.entries(roleByScreen)) {
    const page = "/mh-" + screen + "/index.html";
    await call("Page.navigate",{url:"http://127.0.0.1:" + port + page + "?role=" + role});
    await waitFor(() => evaluate("location.pathname === " + JSON.stringify(page) +
      " && Boolean(document.querySelector('#api-records:not([hidden])'))"),"MH-" + screen);
    assert.equal(await evaluate("document.querySelector('main .heading > div').firstElementChild.tagName"),"H1",page);
    assert.equal(await evaluate("document.querySelector('main .heading .eyebrow')"),null,page);
    assert.equal(await evaluate("document.querySelector('#api-export-actions:not([hidden]) [data-export=xlsx]').textContent"),
      "Xuất Excel",page);
  }
  for (const width of [1280,390]) {
    await call("Emulation.setDeviceMetricsOverride",{width,height:844,deviceScaleFactor:1,mobile:width===390});
    await call("Page.navigate",{url:"http://127.0.0.1:" + port +
      "/mh-08/index.html?role=gv&date=2026-12-31&time=23%3A59"});  // Ngày giờ trên địa chỉ không có tác dụng.
    await waitFor(() => evaluate("Boolean(document.querySelector('#api-records:not([hidden])'))"),"màn hình giao nhận trẻ");
    assert.equal(await evaluate("document.querySelector('#api-export-actions').hidden"),true);
    assert.equal(await evaluate("!document.querySelector('#api-group-label').hidden"),true);
    assert.equal(await evaluate("Boolean(document.querySelector('#api-context-filters + #day-rail + #api-overview'))"),true);
    assert.equal(await evaluate("document.querySelectorAll('#api-clock-toggle').length"),1);
    assert.equal(await evaluate("Boolean(document.querySelector('body > #api-clock-toggle')?.querySelector('svg'))"),true);
    assert.equal(await evaluate("Boolean(document.querySelector('body > #api-context'))"),true);
    const fab = await evaluate("(" + (() => {
      const button = document.querySelector("#api-clock-toggle");
      const style = getComputedStyle(button);
      const rect = button.getBoundingClientRect();
      return {width:rect.width,height:rect.height,position:style.position,right:style.right,bottom:style.bottom,
        radius:style.borderRadius,padding:style.padding,z:style.zIndex,text:button.textContent.trim(),
        title:button.title,label:button.getAttribute("aria-label"),x:rect.x+rect.width/2,y:rect.y+rect.height/2};
    }).toString() + ")()");
    assert.deepEqual([fab.width,fab.height,fab.radius,fab.padding],[44,44,"9999px","0px"]);
    assert.deepEqual([fab.position,fab.right,fab.bottom,fab.z],["fixed","20px","20px","999"]);
    assert.equal(fab.text,"");
    assert.match(fab.title,/12\/10\/2026.+16:15/);
    assert.match(fab.label,/12\/10\/2026.+16:15/);
    assert.equal(await evaluate("document.querySelector('#api-context').getClientRects().length"),0);

    await click(fab);
    assert.equal(await isOpen(),true);
    assert.deepEqual(await evaluate("(" + (() => {
      const card = document.querySelector("#api-context");
      const style = getComputedStyle(card);
      return [style.right,style.bottom,card.querySelector(".api-clock-current strong").textContent,
        card.querySelectorAll("input, button").length];
    }).toString() + ")()"),["20px","72px","12/10/2026 · 16:15",0]);
    await click(fab);
    assert.equal(await isOpen(),false);
    await click(fab);
    await click({x:width/2,y:100});
    assert.equal(await isOpen(),false);
    await click(fab);
    for (const type of ["keyDown","keyUp"]) await call("Input.dispatchKeyEvent",{type,key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
    assert.equal(await isOpen(),false);
    assert.equal(await evaluate("document.activeElement.id"),"api-clock-toggle");

    await evaluate("window.scrollTo(0, document.documentElement.scrollHeight)");
    const clearance = await evaluate("(" + (() => {
      const button = document.querySelector("#api-clock-toggle").getBoundingClientRect();
      const rows = [...document.querySelectorAll("#api-records button")].filter(item => item.getClientRects().length);
      const last = rows.at(-1).getBoundingClientRect();
      return Math.round(button.top - last.bottom);
    }).toString() + ")()");
    assert.ok(clearance >= 0, "Nút nổi che thao tác cuối trang ở độ rộng " + width);

    await evaluate("document.querySelector('link[href*=\"/styles.css\"]').disabled = true");
    assert.deepEqual(await evaluate("(" + (() => {
      const button = document.querySelector("#api-clock-toggle");
      const css = getComputedStyle(button);
      const icon = button.querySelector("svg").getBoundingClientRect();
      return [css.position,css.right,css.bottom,css.zIndex,icon.width,icon.height];
    }).toString() + ")()"),["fixed","20px","20px","999",20,20]);
    await evaluate("document.querySelector('link[href*=\"/styles.css\"]').disabled = false");
  }
  await setClock("2026-10-12","16:20");
  await call("Page.reload",{});
  await waitFor(() => evaluate("document.querySelector('#api-clock-toggle')?.title.includes('16:20')"),"giờ mới của máy chủ");
  assert.equal(await evaluate("document.querySelector('.api-clock-current strong').textContent"),"12/10/2026 · 16:20");

  const origin = "http://127.0.0.1:" + port;
  await loginAs("bgh.lan");
  await call("Emulation.setDeviceMetricsOverride",{width:1280,height:844,deviceScaleFactor:1,mobile:false});
  await setClock("2026-11-06","16:15");
  await call("Page.navigate",{url:origin + "/mh-14/index.html?role=bgh&tab=school"});
  await waitFor(() => evaluate("!!document.querySelector('#api-report-period')"),"Bộ lọc tổng hợp báo cáo");
  assert.deepEqual(await evaluate("[innerWidth,innerHeight]"),[1280,844]);
  assert.match(await evaluate("document.querySelector('#api-report-plan').textContent"),/Chưa có kế hoạch/);
  await evaluate(`for(const [id,value] of Object.entries({
    'api-report-period':'2026-10','api-report-dept':'Giáo vụ','api-report-form':'Định kỳ','api-state':'Cần cập nhật'
  })){
    const field=document.getElementById(id); field.value=value; field.dispatchEvent(new Event('change'));
  }`);
  assert.match(await evaluate("document.querySelector('#api-report-plan').textContent"),/Chưa đủ.*0\/1/);
  assert.match(await evaluate("document.querySelector('#api-rows').textContent"),/Sĩ số · Lớp B · BC01/);
  assert.match(await evaluate("document.querySelector('#api-rows').textContent"),/Giá trị lúc gửi · 0/);
  assert.equal(await evaluate("document.documentElement.scrollWidth"),1280);
  await evaluate(`{
    const send=window.fetch.bind(window);
    window.fetch=async (...args)=>{
      const response=await send(...args);
      if(String(args[0]).includes('/export?')) window.reportExport={url:args[0],ok:response.ok,body:await response.clone().text()};
      return response;
    };
    HTMLAnchorElement.prototype.click=()=>{};
    document.querySelector('[data-export=csv]').click();
  }`);
  await waitFor(() => evaluate("window.reportExport?.ok"),"Xuất CSV tổng hợp đã lọc");
  const reportExport = await evaluate("window.reportExport");
  const reportQuery = new URL(reportExport.url, origin).searchParams;
  assert.deepEqual(["panel","report_period","report_department","report_form","report_status"].map(key=>reportQuery.get(key)),
    ["school","2026-10","Giáo vụ","Định kỳ","Cần cập nhật"]);
  assert.match(reportExport.body,/Giá trị lúc gửi/);
  await evaluate(`window.reportExport=null; document.querySelector('#api-rows [data-row]').click();
    document.querySelector('[data-report-export=xlsx]').click();`);
  await waitFor(() => evaluate("window.reportExport?.ok"),"Xuất Excel phiên báo cáo");
  const detailQuery = new URL(await evaluate("window.reportExport.url"), origin).searchParams;
  assert.equal(detailQuery.get("report_version"),"1");
  assert.equal(detailQuery.get("format"),"xlsx");
  await evaluate(`document.querySelector('#api-drawer').close();
    const search = document.querySelector('#api-search'); search.value = 'khong_co_ma_nay';
    search.dispatchEvent(new Event('input'));`);
  assert.equal(await evaluate("document.querySelector('[data-export=xlsx]').disabled"),true);

  await setClock("2026-10-12","16:15");
  await loginAs("vp.ngoc");
  await call("Page.navigate",{url:origin + "/mh-14/index.html?role=vp"});
  await waitFor(() => evaluate("!!document.querySelector('#api-rows [data-office-action=report_edit]')"),"Cập nhật nháp báo cáo");
  await evaluate(`[...document.querySelectorAll('#api-rows tr')].find(row=>row.textContent.includes('BC02'))
    .querySelector('[data-office-action=report_edit]').click()`);
  assert.equal(await evaluate("document.querySelector('#api-form [name=ghi_chu]').value"),"Kiểm tra phòng học");
  await evaluate("document.querySelector('#api-drawer').close(); document.querySelector('#api-office-primary').click()");
  assert.equal(await evaluate("document.querySelector('#api-form [name=ma]')"),null);
  assert.equal(await evaluate("document.querySelector('#api-form [name=loai]').value"),"SS");
  assert.equal(await evaluate("document.querySelector('#api-form [name=ma_su_viec]').disabled"),true);
  await evaluate(`const form=document.querySelector('#api-form');
    form.elements.hinh_thuc.value='Đột xuất'; form.elements.hinh_thuc.dispatchEvent(new Event('change'));`);
  assert.equal(await evaluate("document.querySelector('#api-form [name=ma_su_viec]').required"),true);
  await loginAs("bgh.lan");

  for (const width of [1280,390]) {
    const mobile = width === 390;
    await call("Emulation.setDeviceMetricsOverride",{width,height:844,deviceScaleFactor:1,mobile});
    await call("Page.navigate",{url:origin + "/mh-14/index.html?role=bgh"});
    await waitFor(() => evaluate("!!document.querySelector('#sidebar .sidebar-account')"),"thẻ Hiệu trưởng");
    assert.equal(await evaluate("getComputedStyle(document.querySelector('.app-menu-bar')).display"),mobile ? "flex" : "none");
    assert.equal(await evaluate("document.querySelector('.app-menu-bar').hidden"),!mobile);
    if (mobile) await evaluate("document.querySelector('#menu-open').click()");
    const side = mobile ? "dialog.menu-drawer[open]" : "#sidebar";
    const layout = await evaluate("(" + (selector => {
      const sidebar = document.querySelector(selector);
      const nav = sidebar.querySelector("nav");
      const footer = sidebar.querySelector(".sidebar-footer");
      const account = footer.querySelector(".sidebar-account");
      const name = account.querySelector("strong").getBoundingClientRect();
      const role = account.querySelector("small").getBoundingClientRect();
      const branch = nav.querySelector("[aria-current=page]").closest("details");
      const summary = branch.querySelector("summary");
      const activeInitially = branch.open;
      summary.click();
      const toggles = !branch.open;
      const top = footer.getBoundingClientRect().top;
      const brandTop = sidebar.querySelector(".brand").getBoundingClientRect().top;
      nav.querySelectorAll("details").forEach(item => item.open = true);
      nav.scrollTop = nav.scrollHeight;
      return {activeInitially,toggles,scroll:nav.scrollTop,footerFixed:top===footer.getBoundingClientRect().top,
        brandFixed:brandTop===sidebar.querySelector(".brand").getBoundingClientRect().top,
        bottom:Math.round(innerHeight-footer.getBoundingClientRect().bottom),
        separateLines:role.top >= name.bottom && Math.abs(role.left - name.left) < 1,
        accountBorder:getComputedStyle(account).borderTopWidth};
    }).toString() + ")(" + JSON.stringify(side) + ")");
    assert.ok(layout.activeInitially && layout.toggles && layout.footerFixed && layout.brandFixed && layout.scroll > 0, JSON.stringify(layout));
    assert.ok(layout.bottom <= 1);
    assert.equal(layout.separateLines,true);
    assert.equal(layout.accountBorder,"0px");
    const buttonSelector = JSON.stringify(side + " .sidebar-account");
    const accountPoint = await evaluate(`(() => { const r=document.querySelector(${buttonSelector}).getBoundingClientRect();
      return {x:r.x+r.width/2,y:r.y+r.height/2}; })()`);
    await click(accountPoint);
    const account = `document.querySelector(${JSON.stringify(side + " .account-popover")})`;
    assert.equal(await evaluate(`document.querySelector(${buttonSelector}).querySelector('.account-avatar').textContent`),"B");
    assert.equal(await evaluate(account + " .querySelector('.account-profile strong').textContent"),"bgh.lan");
    assert.deepEqual(await evaluate(`Array.from(${account}.querySelectorAll('a, button'), item => item.textContent.trim())`),
      ["Về trang chủ","Đổi mật khẩu","Đăng xuất"]);
    assert.equal(await evaluate(`getComputedStyle(${account}.querySelector('.account-exit')).borderTopWidth`),"1px");
    assert.ok(await evaluate(account + ".matches(':popover-open')"));
    assert.ok(await evaluate(`${account}.getBoundingClientRect().bottom < document.querySelector(${buttonSelector}).getBoundingClientRect().top`));
    assert.ok(await evaluate(`Math.abs(${account}.getBoundingClientRect().width -
      document.querySelector(${buttonSelector}).getBoundingClientRect().width) < 1`));
    for (const type of ["keyDown","keyUp"]) await call("Input.dispatchKeyEvent",{type,key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
    assert.equal(await evaluate("(" + account + " || document.querySelector('#menu .account-popover')).matches(':popover-open')"),false);
    if (mobile && !await evaluate("document.querySelector('dialog.menu-drawer').open")) {
      await evaluate("document.querySelector('#menu-open').click()");
    }
    await click(accountPoint);
    await click({x:5,y:75});
    assert.equal(await evaluate(account + ".matches(':popover-open')"),false);
  }
  const hubReady = () => evaluate("Boolean(document.querySelector('#queue-title') && document.querySelector('#sidebar .sidebar-account'))");
  await call("Page.navigate",{url:origin + "/index.html?hub=1&role=bgh"});
  await waitFor(hubReady,"Hub Hiệu trưởng");
  assert.equal(await evaluate("document.querySelectorAll('#sidebar .nav-branch').length"),7);
  await call("Emulation.setDeviceMetricsOverride",{width:1280,height:844,deviceScaleFactor:1,mobile:false});
  await waitFor(() => evaluate("document.querySelector('.app-menu-bar').hidden"),"header Hub ẩn sau khi đổi kích thước");
  assert.deepEqual(await evaluate("[innerWidth, innerHeight, document.documentElement.scrollWidth]"),[1280,844,1280]);
  assert.equal(await evaluate("document.title"),"Hàng đợi · Quản lý mầm non");
  assert.equal(await evaluate("document.querySelector('main h1').textContent"),"Hàng đợi");
  await evaluate(`{
  const originalClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = async function () {
    HTMLAnchorElement.prototype.click = originalClick;
    const bytes = new Uint8Array(await (await fetch(this.href)).arrayBuffer());
    window.queueWorkbook = {filename:this.download, signature:Array.from(bytes.slice(0, 4))};
  };
  document.querySelector('#hub-export').click();
  }`);
  await waitFor(() => evaluate("Boolean(window.queueWorkbook)"),"Tải Excel Hàng đợi");
  assert.deepEqual(await evaluate("window.queueWorkbook"),{filename:"hang-doi.xlsx",signature:[80,75,3,4]});
  assert.doesNotMatch(await evaluate("document.querySelector('.entry-inbox').textContent"),/Màn hình được mở|bgh\.lan/);
  await evaluate("document.querySelector('link[href*=\"/styles.css\"]').disabled = true");
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.app-menu-bar')).display"),"none");
  await evaluate("document.querySelector('link[href*=\"/styles.css\"]').disabled = false");

  const queueHref = new URL(await evaluate("document.querySelector('.entry-queue a').href"));
  assert.match(queueHref.pathname,/^\/mh-\d{2}\/index\.html$/);
  assert.ok(queueHref.searchParams.get("tab"));
  assert.deepEqual(["role","date","time","pending"].map(key => queueHref.searchParams.get(key)),
    ["bgh",null,null,"1"]);
  await evaluate("document.querySelector('.entry-queue a').click()");
  await waitFor(() => evaluate(`location.pathname === ${JSON.stringify(queueHref.pathname)} &&
    Boolean(document.querySelector('#api-records:not([hidden])'))`),"Mở màn hình nghiệp vụ từ hàng đợi");
  await evaluate("document.querySelector('#sidebar .sidebar-account').click(); document.querySelector('#sidebar .account-actions a').click()");
  await waitFor(hubReady,"Về trang chủ từ màn hình nghiệp vụ");
  assert.equal(await evaluate("location.search"),"?hub=1&role=bgh");

  assert.equal(await evaluate("document.querySelector('.hub-roles').open"),false);
  await evaluate("document.querySelector('.hub-roles summary').click()");
  assert.equal(await evaluate("document.querySelector('.hub-roles a[aria-current=page]').textContent"),"Hiệu trưởng");
  await evaluate("document.querySelector('.hub-roles a[href*=\"role=nh\"]').click()");
  await waitFor(() => evaluate("new URLSearchParams(location.search).get('role') === 'nh' && " +
    "Boolean(document.querySelector('#sidebar nav a'))"),"Chuyển sang quyền duyệt nhận trẻ hộ");
  assert.equal(await evaluate("location.search"),"?hub=1&role=nh");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('#sidebar nav a'), link => link.textContent)"),["Quản lý giao nhận trẻ"]);

  await evaluate("document.querySelector('#sidebar .sidebar-account').click(); document.querySelector('#sidebar [data-account-session]').click()");
  await waitFor(() => evaluate("Boolean(document.querySelector('#login'))"),"Đăng xuất từ Hub");
  assert.equal(await evaluate("document.title"),"Quản lý mầm non · Đăng nhập");

  for (const [username, screen] of Object.entries({
    "bgh.lan":null, "vp.ngoc":"04", "gv.an":"08", "gv.ha":"08", "gv.mai":"08", "kt.minh":"13", "bep.thu":"11", "bgh.huong":null,
  })) {
    await loginAs(username);
    await call("Page.navigate",{url:origin + "/index.html"});
    if (screen) {
      await waitFor(() => evaluate(`location.pathname === '/mh-${screen}/index.html' &&
        Boolean(document.querySelector('#api-records:not([hidden])'))`),"Màn hình mặc định của " + username);
    } else {
      await waitFor(hubReady,"Hàng đợi mặc định của " + username);
    }
  }

  await call("Emulation.setDeviceMetricsOverride",{width:1280,height:844,deviceScaleFactor:1,mobile:false});
  const profiles = pathToFileURL(path.join(root,"prototype","mh-04","index.html")).href;
  await call("Page.navigate",{url:profiles + "?role=vp"});
  await waitFor(() => evaluate("!!document.querySelector('#results-panel [data-local-excel]:enabled')"),"Xuất hồ sơ trẻ");
  await evaluate("document.querySelector('#query').value='__no_match__'; document.querySelector('#query').dispatchEvent(new Event('input'))");
  await waitFor(() => evaluate("document.querySelector('#results-panel [data-local-excel]').disabled"),"Không xuất danh sách trống");
  const offline = pathToFileURL(path.join(root,"prototype","mh-14","index.html")).href;
  for (const [role,metric,scope,expectedValue] of [
    ["vp","SS","A",/7 trẻ/], ["gv","CC","A",/2 lượt/],
    ["kt","THU","Toàn trường",/8[.\s]000[.\s]000/], ["bep","SUAT","A",/1 suất/],
  ]) {
    await call("Page.navigate",{url:offline + "?role=" + role});
    const code = "BC-" + metric + "-202610-0004";
    await waitFor(() => evaluate("document.querySelector('#create')?.textContent.endsWith(" + JSON.stringify(metric) + ")"),
      "Chỉ tiêu demo " + metric);
    assert.equal(await evaluate("document.querySelector('.table-heading [data-local-excel]:not([hidden])').textContent"),
      "Xuất Excel");
    if (role === "vp") {
      await evaluate(`document.querySelector('[data-record=BC02]').click();
        [...document.querySelectorAll('[data-action]')].find(button=>button.textContent==='Cập nhật nháp').click();`);
      assert.equal(await evaluate("document.querySelector('#drawer-form [name=note]').value"),"Kiểm tra phòng học");
      await evaluate("document.querySelector('#drawer').close()");
    }
    await evaluate(`document.querySelector('#create').click();
      {const form=document.querySelector('#drawer-form'); form.elements.scope.value=${JSON.stringify(scope)}; form.requestSubmit();}`);
    await evaluate(`document.querySelector('[data-record=${code}]').click();
      [...document.querySelectorAll('[data-action]')].find(button=>button.textContent==='Gửi báo cáo').click();`);
    assert.match(await evaluate("document.querySelector('#drawer-content').textContent"),expectedValue);
  }
});
