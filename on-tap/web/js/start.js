// Bắt đầu một phiên. Mọi nút "làm bài" trên trang đều đi qua đây.
import { post } from "./api.js";
import { ask, notify } from "./dom.js";

export const goTo = (id) => { location.hash = `#/phien/${id}`; };

/** Tạo phiên bằng `path` và `body`. Đang có phiên dở thì hỏi trước, không tự đóng. */
async function open(path, body) {
  try {
    goTo((await post(path, body)).id);
  } catch (error) {
    const old = error.body && error.body.open_session;
    if (!old) return notify(error.message);
    const exam = old.mode === "thi_thu";
    const answer = await ask(
      `Bạn đang làm dở ${old.mode_name.toLowerCase()}, ${old.answered}/${old.total} câu`,
      exam ? "Nếu nộp bài cũ bây giờ, các câu chưa chọn được tính là bỏ trống."
        : "Nếu kết thúc phiên cũ, các câu đã kiểm tra vẫn được giữ trong lịch sử. Câu chưa kiểm tra không tính.",
      [["tiep", "Làm tiếp phiên cũ", "chinh"], ["moi", exam ? "Nộp bài cũ, bắt đầu bài mới" : "Kết thúc phiên cũ, bắt đầu phiên mới"]]);
    if (answer === "tiep") goTo(old.id);
    if (answer === "moi") {
      try {
        await post(`/sessions/${old.id}/finish`);
      } catch (failed) {
        return notify(failed.message);
      }
      return open(path, body);
    }
  }
}

/** Bọc nút bấm để không gửi hai lần khi bấm nhanh. */
export function once(action) {
  return async (event) => {
    const button = event.currentTarget;
    if (button.disabled) return;
    button.disabled = true;
    try {
      await action(event);
    } finally {
      button.disabled = false;
    }
  };
}

export const startSession = (body) => open("/sessions", body);
export const retrySession = (id, onlyWrong) => open(`/sessions/${id}/retry`, { only_wrong: onlyWrong });
