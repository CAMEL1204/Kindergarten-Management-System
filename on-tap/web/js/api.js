// Nơi duy nhất gọi máy chủ.

export class ApiError extends Error {
  constructor(message, status, body = {}) {
    super(message);
    this.status = status;
    this.body = body;
  }

  get offline() {
    return this.status === 0;
  }
}

async function send(method, path, body, keepalive = false) {
  let reply;
  try {
    reply = await fetch(`/api${path}`, {
      method,
      keepalive,
      headers: body === undefined ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Không kết nối được máy chủ. Hãy kiểm tra cửa sổ đang chạy server.py.", 0);
  }
  let data;
  try {
    data = await reply.json();
  } catch {
    throw new ApiError("Máy chủ trả lời không đọc được.", reply.status);
  }
  if (!reply.ok) throw new ApiError(data.error || "Máy chủ báo lỗi.", reply.status, data);
  return data;
}

export const get = (path) => send("GET", path);
export const post = (path, body = {}) => send("POST", path, body);
export const put = (path, body, keepalive) => send("PUT", path, body, keepalive);

export function filterQuery({ topics = [], levels = [], status = "tat_ca" }) {
  return `topics=${topics.join(",")}&levels=${levels.join(",")}&status=${status}`;
}

let tree;
/** Nhánh và tên chủ đề. Phần này không đổi khi máy chủ đang chạy nên chỉ hỏi một lần. */
export async function branches() {
  if (!tree) {
    const { branches: list } = await get("/overview");
    tree = list.map((b) => ({
      code: b.code, name: branchName(b), topics: b.topics.map(({ code, title }) => ({ code, title })),
    }));
  }
  return tree;
}

export const branchName = (b) => (b.group ? `${b.group}: ${b.title.toLowerCase()}` : b.title);

export const LEVELS = { 1: "Nhận biết", 2: "Thông hiểu", 3: "Vận dụng", 4: "Vận dụng cao" };
export const STATUSES = {
  tat_ca: "Tất cả", chua_lam: "Chưa làm", can_on: "Cần ôn", hay_sai: "Hay sai", sai: "Sai", dang_on: "Đang ôn", da_nam: "Đã nắm",
};
