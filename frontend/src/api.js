async function req(path, opts = {}) {
  const r = await fetch("/api" + path, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    const d = e.detail;
    throw new Error(
      typeof d === "string" ? d : Array.isArray(d) ? d.map((x) => x.msg).join("; ") : `Request failed (${r.status})`
    );
  }
  return r.status === 204 ? null : r.json();
}

const qs = (p) => new URLSearchParams(Object.entries(p).filter(([, v]) => v !== "" && v != null)).toString();

export const api = {
  list: (p) => req("/tickets?" + qs(p)),
  create: (b) => req("/tickets", { method: "POST", body: JSON.stringify(b) }),
  patch: (id, b) => req(`/tickets/${id}`, { method: "PATCH", body: JSON.stringify(b) }),
  reanalyze: (id) => req(`/tickets/${id}/reanalyze`, { method: "POST" }),
  remove: (id) => req(`/tickets/${id}`, { method: "DELETE" }),
  stats: () => req("/stats"),
};
