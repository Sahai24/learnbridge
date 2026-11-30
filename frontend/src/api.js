function csrf() {
  const m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : "";
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(method, url, data) {
  const upload = data instanceof FormData;    // the browser sets the content type for file uploads
  const res = await fetch(url, {
    method,
    credentials: "same-origin",
    headers: { ...(upload ? {} : { "Content-Type": "application/json" }), "X-CSRFToken": csrf() },
    body: data === undefined || upload ? data : JSON.stringify(data),
  });
  let json = {};
  try {
    json = await res.json();
  } catch (e) {
    /* empty body */
  }
  if (!res.ok) throw new ApiError(json.error || "Something went wrong. Try again.", res.status);
  return json;
}

export const api = {
  get: (url) => request("GET", url),
  post: (url, data = {}) => request("POST", url, data),
};

// Script letters used as the language switch: the letter "a" in each script.
export const SCRIPT = { en: "A", hi: "अ", kn: "ಅ" };
export const LANG_FULL = { en: "English", hi: "हिन्दी (Hindi)", kn: "ಕನ್ನಡ (Kannada)" };
