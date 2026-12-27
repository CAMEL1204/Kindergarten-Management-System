// Lưu bài đang làm. Các lần lưu đi lần lượt, lưu hỏng thì giữ lại và thử lại.
import { put } from "./api.js";

const RETRY_MS = 5000;

export class Saver {
  /** onState nhận "dang-luu", "da-luu" hoặc "hong". onRefused chạy khi máy chủ từ chối (hết giờ, câu đã khóa). */
  constructor(sessionId, onState, onRefused) {
    this.sessionId = sessionId;
    this.onState = onState;
    this.onRefused = onRefused;
    this.waiting = new Map();
    this.chain = Promise.resolve();
    this.timer = null;
    /** Lần lưu gần nhất hỏng, nên đóng trang lúc này sẽ mất bài. */
    this.failed = false;
  }

  later(order, change, delay = 0) {
    this.waiting.set(order, { ...this.waiting.get(order), ...change });
    this.onState("dang-luu");
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.flush(), delay);
  }

  /** Bỏ phần chờ của một câu vì thao tác khác sẽ gửi thay. */
  take(order) {
    const change = this.waiting.get(order) || {};
    this.waiting.delete(order);
    return change;
  }

  flush(keepalive = false) {
    clearTimeout(this.timer);
    // Khi trang sắp đóng thì gửi ngay, không chờ lượt trước trả lời.
    this.chain = keepalive
      ? Promise.all([this.chain, ...[...this.waiting.keys()].map((order) => this._send(order, true))])
      : this.chain.then(() => this._sendAll());
    return this.chain;
  }

  async _sendAll() {
    for (const order of [...this.waiting.keys()]) {
      if (this.waiting.has(order)) await this._send(order, false);
    }
  }

  /** Lấy phần chờ đúng lúc gửi. Lấy sớm hơn thì lượt trước hỏng sẽ thử lại sau và đè chữ cũ lên chữ mới. */
  async _send(order, keepalive) {
    const change = this.take(order);
    try {
      await put(`/sessions/${this.sessionId}/answers/${order}`, change, keepalive);
      this.failed = false;
      if (!this.waiting.size) this.onState("da-luu");
    } catch (error) {
      if (error.offline || error.status >= 500) {
        // Thay đổi mới hơn được ưu tiên.
        this.waiting.set(order, { ...change, ...this.waiting.get(order) });
        this.failed = true;
        this.onState("hong");
        clearTimeout(this.timer);
        this.timer = setTimeout(() => this.flush(), RETRY_MS);
      } else {
        this.onRefused(error);
      }
    }
  }

  get unsaved() {
    return this.waiting.size > 0;
  }

  stop() {
    clearTimeout(this.timer);
  }
}
