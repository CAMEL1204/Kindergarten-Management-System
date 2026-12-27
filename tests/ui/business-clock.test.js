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
  timeout: 90000,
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
  const audit = [];
  for (const [screen, role] of Object.entries(roleByScreen)) {
    const page = "/mh-" + screen + "/index.html";
    await call("Page.navigate",{url:"http://127.0.0.1:" + port + page + "?role=" + role});
    await waitFor(() => evaluate("location.pathname === " + JSON.stringify(page) +
      " && Boolean(document.querySelector('#api-records:not([hidden])'))"),"MH-" + screen);
    assert.equal(await evaluate("document.querySelector('main .heading > div').firstElementChild.tagName"),"H1",page);
    assert.equal(await evaluate("document.querySelector('main .heading .eyebrow')"),null,page);
    assert.equal(await evaluate("document.querySelector('#api-export-actions:not([hidden]) [data-export=xlsx]').textContent"),
      "Xuất Excel",page);
    const elapsed = await evaluate("Math.round(performance.now())");
    const issues = [];
    for (const width of [1280, 320, 390]) {
      await call("Emulation.setDeviceMetricsOverride",{width,height:844,deviceScaleFactor:1,mobile:width<768});
      const overflow = await evaluate("document.documentElement.scrollWidth - innerWidth");
      if (overflow > 1) issues.push({width,overflow});
      const tree = await call("Accessibility.getFullAXTree");
      const unnamed = tree.nodes.filter(n => !n.ignored &&
        ["button","link","combobox","searchbox","textbox","checkbox"].includes(n.role.value) && !n.name?.value);
      if (unnamed.length) issues.push({width, unnamed:unnamed.map(n=>n.role.value)});
    }
    audit.push({screen, elapsed, issues});
    await call("Emulation.setDeviceMetricsOverride",{width:1280,height:844,deviceScaleFactor:1,mobile:false});
  }
  console.log("Edge 14 màn hình", JSON.stringify(audit));
  assert.deepEqual(audit.filter(row=>row.issues.length),[]);
  const testOrigin = "http://127.0.0.1:" + port;
  for (const [screen,role,tab,expected] of [
    ["04","vp","children","Giám hộ"], ["06","vp","staff","Bằng cấp"],
    ["11","bep","batches","Trẻ trong danh sách"], ["12","kt","bill","Tổng theo bảng"],
  ]) {
    const path = "/mh-" + screen + "/index.html";
    await call("Page.navigate",{url:testOrigin+path+"?role="+role+"&tab="+tab+"&date=2026-10-12"});
    await waitFor(() => evaluate("location.pathname==="+JSON.stringify(path)+" && !!document.querySelector('#api-rows [data-row]')"),tab);
    await evaluate("document.querySelector('#api-rows [data-row]').click()");
    const totals = await evaluate(`[...document.querySelectorAll('#api-drawer .detail-totals div')].map(node=>
      [node.querySelector('dt').textContent,node.querySelector('dd').textContent])`);
    assert.ok(totals.some(([label])=>label===expected),screen+JSON.stringify(totals));
    if (screen==="11") assert.equal(totals[0][1],"2");
    if (screen==="12") assert.match(totals.find(([label])=>label===expected)[1],/3.700.000/);
    if (screen==="04" || screen==="06") {
      assert.equal(totals[0][1],"1");
      await evaluate("document.querySelector('#api-close').click(); document.querySelector('#api-rows [data-row=\"1\"]').click()");
      await waitFor(() => evaluate("document.querySelector('#api-drawer .detail-totals dd')?.textContent==='0'"),"Đổi hồ sơ "+screen);
    }
    await call("Emulation.setDeviceMetricsOverride",{width:320,height:740,deviceScaleFactor:1,mobile:true});
    assert.equal(await evaluate("document.querySelector('#api-fields').scrollWidth <= document.querySelector('#api-fields').clientWidth + 1"),true,screen);
    await call("Emulation.setDeviceMetricsOverride",{width:1280,height:844,deviceScaleFactor:1,mobile:false});
    await call("Input.dispatchKeyEvent",{type:"keyDown",key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
    await call("Input.dispatchKeyEvent",{type:"keyUp",key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
    await waitFor(() => evaluate("!document.querySelector('#api-drawer').open"),"Escape "+screen);
  }
  await call("Page.navigate",{url:testOrigin+"/mh-03/index.html?role=deputy"});
  await waitFor(() => evaluate("location.pathname.includes('mh-03') && !!document.querySelector('#api-office-primary:not([hidden])')"),"Cấu hình");
  await evaluate(`{
    document.querySelector('#api-office-primary').click();
    const field=document.querySelector('#api-fields [name=chot_sang]');
    field.value='07:33';
    field.dispatchEvent(new Event('input',{bubbles:true}));
  }`);
  assert.match(await evaluate("document.querySelector('#api-config-diff').textContent"),/07:45.*07:33/);
  await evaluate("document.querySelector('#api-drawer').close()");
  await setClock("2026-10-13","09:15");
  await call("Page.navigate",{url:testOrigin+"/mh-09/index.html?role=cc&tab=adjustments&date=2026-10-13&time=09:15"});
  await waitFor(() => evaluate("location.pathname.includes('mh-09') && !!document.querySelector('#api-rows [data-row]')"),"Điều chỉnh sau khóa");
  await evaluate("document.querySelector('#api-rows [data-row]').click()");
  assert.match(await evaluate("document.querySelector('#api-drawer .value-comparison')?.textContent"),/đến muộn.*đúng giờ/);
  await evaluate("document.querySelector('#api-drawer').close()");
  for (const [date,time,due] of [["2026-10-12","16:15",false],["2026-10-14","08:00",false],["2026-10-14","09:00",true]]) {
    const address = testOrigin + "/mh-09/index.html?role=gv&date=" + date + "&time=" + time;
    await setClock(date,time);
    await call("Page.navigate",{url:address});
    await waitFor(() => evaluate("location.href===" + JSON.stringify(address) +
      " && !!document.querySelector('.daily-summary')"),"Điểm danh theo lớp " + time);
    assert.equal(await evaluate("document.querySelector('main h1').textContent"),"Điểm danh");
    assert.equal(await evaluate("document.querySelector('#api-single-action').hidden"),true);
    assert.equal(await evaluate("!!document.querySelector('[data-lock-class]')"),due);
    assert.equal(await evaluate("document.querySelector('#api-notices').hidden"),true);
    assert.equal(await evaluate("Number(document.querySelector('.daily-stat strong').textContent)"),
      await evaluate("document.querySelectorAll('#api-rows tr').length"));
    if (due) {
      await evaluate("document.querySelector('[data-lock-class]').click()");
      assert.match(await evaluate("document.querySelector('#api-save').textContent"),/Xác nhận chốt lớp A/);
      await evaluate("document.querySelector('#review-day').click()");
      assert.equal(await evaluate("document.querySelector('#api-drawer').open"),false);
    }
    await evaluate("document.querySelector('[data-panel=period]').click()");
    assert.match(await evaluate("document.querySelector('#api-head').textContent"),/Tỷ lệ đi học/);
    await evaluate("document.querySelector('[data-daily-filter=\"\"]').click()");
    assert.equal(await evaluate("document.querySelector('#api-records').classList.contains('daily-list')"),true);
  }
  await setClock("2026-10-12","16:15");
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
      return {width:rect.width,height:rect.height,position:style.position,right:style.right,top:style.top,bottom:style.bottom,
        radius:style.borderRadius,padding:style.padding,z:style.zIndex,text:button.textContent.trim(),
        title:button.title,label:button.getAttribute("aria-label"),x:rect.x+rect.width/2,y:rect.y+rect.height/2};
    }).toString() + ")()");
    assert.deepEqual([fab.width,fab.height,fab.radius,fab.padding],[44,44,"9999px","0px"]);
    assert.deepEqual([fab.position,fab.right,width === 390 ? fab.top : fab.bottom,fab.z],["fixed","20px",width === 390 ? "4px" : "20px","999"]);
    assert.equal(fab.text,"");
    assert.match(fab.title,/12\/10\/2026.+16:15/);
    assert.match(fab.label,/12\/10\/2026.+16:15/);
    assert.equal(await evaluate("document.querySelector('#api-context').getClientRects().length"),0);

    await click(fab);
    assert.equal(await isOpen(),true);
    assert.deepEqual(await evaluate("(" + (() => {
      const card = document.querySelector("#api-context");
      const style = getComputedStyle(card);
      return [style.right,innerWidth === 390 ? style.top : style.bottom,card.querySelector(".api-clock-current strong").textContent,
        card.querySelectorAll("input, button").length];
    }).toString() + ")()"),["20px",width === 390 ? "60px" : "72px","12/10/2026 · 16:15",0]);
    await click(fab);
    assert.equal(await isOpen(),false);
    await click(fab);
    await click({x:width/2,y:520});
    assert.equal(await isOpen(),false);
    await click(fab);
    for (const type of ["keyDown","keyUp"]) await call("Input.dispatchKeyEvent",{type,key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
    assert.equal(await isOpen(),false);
    assert.equal(await evaluate("document.activeElement.id"),"api-clock-toggle");

    assert.equal(await evaluate("[...document.querySelectorAll('.roster-actions button')].every(b=>b.scrollWidth<=b.clientWidth && b.offsetHeight<=48)"),true);
    await evaluate("window.scrollTo(0, document.documentElement.scrollHeight)");
    const clearance = await evaluate("(" + (() => {
      const button = document.querySelector("#api-clock-toggle").getBoundingClientRect();
      const rows = [...document.querySelectorAll("#api-records button")].filter(item => item.getClientRects().length);
      const last = rows.at(-1).getBoundingClientRect();
      if (innerWidth === 390) {
        const header = document.querySelector(".app-menu-bar").getBoundingClientRect();
        return Math.round(Math.min(header.bottom - button.bottom, button.top - header.top, last.top - button.bottom));
      }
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
  await setClock("2026-10-14","08:00");
  await call("Page.navigate",{url:origin + "/mh-08/index.html?role=gv&date=2026-10-14&time=08:00"});
  await waitFor(() => evaluate("location.search.includes('2026-10-14') && !!document.querySelector('[data-pick]')"),"Trẻ chờ đón");
  await evaluate(`{
    document.querySelector('[data-pick]').click();
    const field = document.querySelector('#api-search');
    field.value = 'không có kết quả';
    field.dispatchEvent(new Event('input'));
    document.querySelector('#api-group-save').click();
  }`);
  assert.match(await evaluate("document.querySelector('.session-dialog[open] ol').textContent"),/ngoài bộ lọc/);
  await evaluate("document.querySelector('.session-dialog [data-cancel]').click()");
  await waitFor(() => evaluate("!document.querySelector('.session-dialog')"),"hộp xác nhận đóng");
  await evaluate(`{
    const send = window.fetch.bind(window);
    window.fetch = async (url, options) => {
      if (String(url).includes('/actions/group_arrival')) return send(url, options);
      throw new Error('Mất kết nối sau khi ghi');
    };
    document.querySelector('#api-group-save').click();
    document.querySelector('.session-dialog [type=submit]').click();
  }`);
  await waitFor(() => evaluate("!!document.querySelector('#api-message button')"),"Tải lại sau khi ghi đón");
  assert.equal(await evaluate("document.querySelector('#api-records').inert"),true);
  assert.match(await evaluate("document.querySelector('#api-message').textContent"),/Đã ghi đón 1\/1/);
  await setClock("2026-11-06","16:15");
  await call("Page.navigate",{url:origin + "/mh-12/index.html?role=kt&date=2026-11-06"});
  await waitFor(() => evaluate("!!document.querySelector('[data-payment-link]')"),"Liên kết thu tiền");
  await evaluate(`{
    const period = document.querySelector('#api-period');
    period.value = '2026-10';
    period.dispatchEvent(new Event('change'));
    document.querySelector('[data-payment-link]').click();
  }`);
  await waitFor(() => evaluate("location.pathname.includes('mh-13') && document.querySelector('#api-period')?.value === '2026-10'"),"Giữ kỳ tháng 10");
  await evaluate(`{
    document.querySelector('#api-office-primary').click();
    const child = document.querySelector('#api-form [name=tre]');
    child.value = '1';
    child.dispatchEvent(new Event('change',{bubbles:true}));
    window.confirm = () => false;
    document.querySelector('#api-close').click();
  }`);
  assert.equal(await evaluate("document.querySelector('#api-drawer').open"),true);
  assert.equal(await evaluate("document.querySelector('#api-form [name=so_tien]').value"),"");
  await evaluate("document.querySelector('#api-pay-all').click()");
  assert.match(await evaluate("document.querySelector('#api-receipt-preview').textContent"),/ngoài kỳ đang xem/);
  await evaluate("window.confirm = () => true; document.querySelector('#api-close').click()");
  assert.equal(await evaluate("document.querySelector('#api-drawer').open"),false);
  await call("Page.navigate",{url:origin + "/mh-13/index.html?role=kt&tab=debts&period=2026-10&date=2026-11-06"});
  await waitFor(() => evaluate("location.search.includes('tab=debts') && !!document.querySelector('#api-rows tr')"),"Bảng nợ");
  for (const query of ["hoc phi", "3.700.000", "01/10/2026"]) {
    assert.equal(await evaluate(`{
      const field = document.querySelector('#api-search');
      field.value = ${JSON.stringify(query)};
      field.dispatchEvent(new Event('input'));
      document.querySelectorAll('#api-rows tr').length;
    }`), 2, query);
  }
  await evaluate("document.querySelector('#api-clear-filters').click()");
  assert.equal(await evaluate("document.querySelector('#api-search').value"),"");
  assert.equal(await evaluate("document.querySelector('#api-period').value"),"2026-10");
  await evaluate("document.querySelector('button.metric[title*=số]').click()");
  assert.equal(await evaluate("document.querySelector('#api-tabs [aria-pressed=true]').dataset.panel"),"credit");
  assert.equal(await evaluate("document.querySelector('#api-period').value"),"2026-10");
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
  assert.match(await evaluate("document.querySelector('#api-drawer .value-comparison')?.textContent"),/Chênh lệch/);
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
  assert.equal(await evaluate("document.title"),"Việc hôm nay · Quản lý mầm non");
  assert.equal(await evaluate("document.querySelector('main h1').textContent"),"Việc hôm nay");
  await waitFor(() => evaluate("!!document.querySelector('#queue-items a')"),"Việc cần duyệt trên trang đầu");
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
    await waitFor(() => evaluate("!!document.querySelector('#wd-shortcuts a') && document.querySelector('#sidebar .sidebar-identity strong')?.textContent===" +
      JSON.stringify(username)), "Việc hôm nay của " + username);
    const allowed = await evaluate("Array.from(document.querySelectorAll('#sidebar nav a'),a=>a.pathname)");
    const destinations = await evaluate("Array.from(document.querySelectorAll('.wd-board a'),a=>a.pathname)");
    assert.ok(destinations.every(path=>allowed.includes(path)),username);
    if (screen) assert.ok(destinations.includes("/mh-"+screen+"/index.html"),username);
    if (username === "gv.an") {
      await call("Input.dispatchKeyEvent",{type:"keyDown",modifiers:2,key:"k",code:"KeyK",windowsVirtualKeyCode:75});
      await waitFor(() => evaluate("!!document.querySelector('.wd-dialog[open] input:focus')"),"Mở tìm nhanh");
      await evaluate("const quick=document.querySelector('.wd-dialog input');quick.value='bao an';quick.dispatchEvent(new Event('input'))");
      await waitFor(() => evaluate("!!document.querySelector('.wd-results a[href*=\"mh-04\"]')"),"Tìm tên không dấu");
      assert.equal(await evaluate("!!document.querySelector('.wd-results a[href*=\"mh-13\"]')"),false);
      await evaluate("document.querySelector('.wd-results a[href*=\"mh-04\"]').click()");
      await waitFor(() => evaluate("!!document.querySelector('#api-drawer[open]')"),"Hồ sơ từ tìm nhanh");
      await evaluate("document.querySelector('#api-close').click();document.querySelector('[data-wd=recent]').click()");
      await waitFor(() => evaluate("document.querySelector('.wd-results')?.textContent.includes('Bảo An')"),"Mở lại hồ sơ đã xem");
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
