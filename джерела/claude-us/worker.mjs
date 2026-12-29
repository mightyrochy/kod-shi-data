/* Приватний Durable Object. Вхід лише через прив'язку з моста в тому ж обліковому записі.
   Ключ і вміст запиту живуть лише до виклику API. Нічого не пишемо до сховища чи журналу. */
const АДРЕСА = "https://api.anthropic.com/v1/messages";

export class ClaudeUS {
  constructor(стан) {
    this.країна = стан.id.jurisdiction;
  }

  /** Пересилає тільки підготовлений запит Messages API, без переспрямувань. */
  async fetch(запит) {
    if (this.країна !== "us" || запит.method !== "POST" || запит.url !== АДРЕСА)
      throw new Error("Неправильна прив’язка ClaudeUS або запит");
    return fetch(АДРЕСА, {
      method:"POST", redirect:"manual", body:запит.body, signal:запит.signal,
      headers:{"content-type":"application/json", "x-api-key":запит.headers.get("x-api-key"),
               "anthropic-version":запит.headers.get("anthropic-version")},
    });
  }
}

/* Навіть випадково ввімкнена публічна адреса не викликає модель. */
export default {fetch() { return new Response(null, {status:404}); }};
