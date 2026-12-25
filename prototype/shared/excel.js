"use strict";

window.ExcelDownload = (() => {
  const type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
  const encoder = new TextEncoder();
  const main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
  const office = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
  const rels = "http://schemas.openxmlformats.org/package/2006/relationships";
  const mime = "http://schemas.openxmlformats.org/package/2006/content-types";
  const xml = value => String(value ?? "").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g, "")
    .replace(/[&<>"]/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"})[char]);

  const crcTable = Array.from({length:256}, (_, byte) => {
    for (let bit = 0; bit < 8; bit++) byte = (byte >>> 1) ^ (byte & 1 ? 0xedb88320 : 0);
    return byte;
  });

  // Các tệp demo nhỏ dùng ZIP không nén để chạy được cả qua file://.
  function archive(files) {
    const local = [], central = [];
    let offset = 0, directorySize = 0;
    for (const [filename, source] of Object.entries(files)) {
      const name = encoder.encode(filename), bytes = encoder.encode(source);
      const crc = bytes.reduce((value, byte) => (value >>> 8) ^ crcTable[(value ^ byte) & 255], -1) ^ -1;
      const entry = new Uint8Array(30);
      const header = new DataView(entry.buffer);
      header.setUint32(0, 0x04034b50, true);
      header.setUint16(4, 20, true);
      header.setUint16(12, 33, true); // 1980-01-01 (DOS)
      header.setUint32(14, crc, true);
      header.setUint32(18, bytes.length, true);
      header.setUint32(22, bytes.length, true);
      header.setUint16(26, name.length, true);
      const record = new Uint8Array(46);
      const index = new DataView(record.buffer);
      index.setUint32(0, 0x02014b50, true);
      index.setUint16(4, 20, true);
      record.set(entry.subarray(4), 6);
      index.setUint32(42, offset, true);
      local.push(entry, name, bytes);
      central.push(record, name);
      offset += entry.length + name.length + bytes.length;
      directorySize += record.length + name.length;
    }
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    end.setUint16(8, central.length / 2, true);
    end.setUint16(10, central.length / 2, true);
    end.setUint32(12, directorySize, true);
    end.setUint32(16, offset, true);
    return new Blob([...local, ...central, end.buffer], {type});
  }

  function workbook(headings, rows) {
    const sheet = [headings, ...rows].map((row, index) => '<row r="' + (index + 1) + '">' +
      Array.from(row, value => typeof value === "number" && Number.isFinite(value) ?
        "<c><v>" + value + "</v></c>" :
        '<c t="inlineStr"><is><t xml:space="preserve">' + xml(value) + "</t></is></c>").join("") + "</row>").join("");
    return archive({
      "[Content_Types].xml": `<Types xmlns="${mime}">
        <Default Extension="xml" ContentType="application/xml"/>
        <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
        <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
        <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
        </Types>`,
      "_rels/.rels": `<Relationships xmlns="${rels}"><Relationship Id="rId1" Type="${office}/officeDocument" Target="xl/workbook.xml"/></Relationships>`,
      "xl/_rels/workbook.xml.rels": `<Relationships xmlns="${rels}"><Relationship Id="rId1" Type="${office}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`,
      "xl/workbook.xml": `<workbook xmlns="${main}" xmlns:r="${office}"><sheets><sheet name="Dữ liệu" sheetId="1" r:id="rId1"/></sheets></workbook>`,
      "xl/worksheets/sheet1.xml": `<worksheet xmlns="${main}"><sheetData>${sheet}</sheetData></worksheet>`,
    });
  }

  function save(blob, filename) {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  async function fetchFile(address, headers, fallback) {
    const response = await DemoNav.request(address, {headers});
    if (!response.ok) {
      const result = await response.json().catch(() => ({}));
      throw new Error(result.error || "Không xuất được bảng.");
    }
    const disposition = response.headers.get("Content-Disposition") || "";
    const filename = disposition.match(/filename\*=UTF-8''([^;]+)/)?.[1];
    save(await response.blob(), filename ? decodeURIComponent(filename) : fallback);
  }

  function bind(container, filename, headings, rows, permitted = true) {
    let button = container.querySelector("[data-local-excel]");
    if (!button) {
      button = document.createElement("button");
      button.type = "button";
      button.dataset.localExcel = "";
      button.textContent = "Xuất Excel";
      container.append(button);
    }
    button.hidden = !permitted;
    button.disabled = !rows.length;
    button.onclick = () => save(workbook(headings, rows), filename + ".xlsx");
  }

  return { bind, fetchFile, save, workbook };
})();
