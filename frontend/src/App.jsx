import { useCallback, useEffect, useState } from "react";
import { api } from "./api";

const STATUSES = ["open", "in_progress", "resolved", "closed"];
const CATEGORIES = ["Billing", "Technical", "Account", "Shipping", "Feature Request", "General"];
const PRIORITIES = ["Critical", "High", "Medium", "Low"];
const SENTIMENTS = ["Negative", "Neutral", "Positive"];
const label = (s) => s.replace("_", " ");
const PAGE = 15;

function Badge({ kind, value }) {
  return <span className={`badge ${kind}-${value.replace(" ", "-")}`}>{label(value)}</span>;
}

function Select({ value, onChange, options, all, testid, ...rest }) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} data-testid={testid} {...rest}>
      {all && <option value="">{all}</option>}
      {options.map((o) => (
        <option key={o} value={o}>{label(o)}</option>
      ))}
    </select>
  );
}

function Detail({ ticket, onChange, onDeleted, onError }) {
  const run = async (fn) => {
    try { onChange(await fn()); } catch (e) { onError(e.message); }
  };
  const del = async () => {
    if (!window.confirm(`Delete ticket #${ticket.id}? This cannot be undone.`)) return;
    try { await api.remove(ticket.id); onDeleted(); } catch (e) { onError(e.message); }
  };
  return (
    <aside className="detail" data-testid="detail">
      <h2>#{ticket.id} {ticket.title}</h2>
      <p className="muted">{ticket.customer_email} · {new Date(ticket.created_at).toLocaleString()}</p>
      <p className="body">{ticket.description}</p>

      <div className="grid3">
        <label>Status
          <Select testid="status-select" value={ticket.status} options={STATUSES}
            onChange={(v) => run(() => api.patch(ticket.id, { status: v }))} />
        </label>
        <label>Priority
          <Select testid="priority-select" value={ticket.priority} options={PRIORITIES}
            onChange={(v) => run(() => api.patch(ticket.id, { priority: v }))} />
        </label>
        <label>Category
          <Select testid="category-select" value={ticket.category} options={CATEGORIES}
            onChange={(v) => run(() => api.patch(ticket.id, { category: v }))} />
        </label>
      </div>

      <p className="muted">
        Sentiment: <Badge kind="sent" value={ticket.sentiment} /> ({ticket.sentiment_score}) ·
        analysed by {ticket.analysis_source === "llm" ? "Claude" : "keyword rules"}
      </p>
      <h3>Suggested resolution</h3>
      <pre className="suggestion" data-testid="suggestion">{ticket.suggestion}</pre>
      <div className="row">
        <button onClick={() => run(() => api.reanalyze(ticket.id))}>Re-run analysis</button>
        <button className="danger" onClick={del}>Delete ticket</button>
      </div>
    </aside>
  );
}

function Tickets({ refreshKey, bump, onError }) {
  const [f, setF] = useState({ q: "", status: "", category: "", priority: "", sentiment: "", sort: "newest" });
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState({ total: 0, items: [] });
  const [sel, setSel] = useState(null);
  const [loading, setLoading] = useState(true);
  const set = (k) => (v) => { setF((p) => ({ ...p, [k]: v })); setOffset(0); };

  useEffect(() => {
    setLoading(true);
    const t = setTimeout(() => {
      api.list({ ...f, limit: PAGE, offset })
        .then(setData).catch((e) => onError(e.message)).finally(() => setLoading(false));
    }, 250);
    return () => clearTimeout(t);
  }, [f, offset, refreshKey]);

  const selected = data.items.find((t) => t.id === sel) || null;
  const replace = (t) => setData((d) => ({ ...d, items: d.items.map((x) => (x.id === t.id ? t : x)) }));

  return (
    <div className="split">
      <section>
        <div className="filters">
          <input type="search" placeholder="Search title, text or email" value={f.q}
            onChange={(e) => set("q")(e.target.value)} aria-label="Search tickets" />
          <Select all="Any status" options={STATUSES} value={f.status} onChange={set("status")} aria-label="Status filter" />
          <Select all="Any priority" options={PRIORITIES} value={f.priority} onChange={set("priority")} aria-label="Priority filter" />
          <Select all="Any category" options={CATEGORIES} value={f.category} onChange={set("category")} aria-label="Category filter" />
          <Select all="Any sentiment" options={SENTIMENTS} value={f.sentiment} onChange={set("sentiment")} aria-label="Sentiment filter" />
          <select value={f.sort} onChange={(e) => set("sort")(e.target.value)} aria-label="Sort">
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
            <option value="priority">Highest priority first</option>
          </select>
        </div>

        <table>
          <thead><tr><th>#</th><th>Ticket</th><th>Priority</th><th>Category</th><th>Sentiment</th><th>Status</th></tr></thead>
          <tbody>
            {data.items.map((t) => (
              <tr key={t.id} data-testid="ticket-row" className={t.id === sel ? "active" : ""} onClick={() => setSel(t.id)}>
                <td>{t.id}</td>
                <td><strong>{t.title}</strong><br /><span className="muted">{t.customer_email}</span></td>
                <td><Badge kind="prio" value={t.priority} /></td>
                <td>{t.category}</td>
                <td><Badge kind="sent" value={t.sentiment} /></td>
                <td>{label(t.status)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && data.items.length === 0 && (
          <p className="empty">No tickets match. Clear a filter, or create a ticket from “New ticket”.</p>
        )}
        <div className="row pager">
          <button disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Previous</button>
          <span className="muted">{data.total === 0 ? 0 : offset + 1}–{Math.min(offset + PAGE, data.total)} of {data.total}</span>
          <button disabled={offset + PAGE >= data.total} onClick={() => setOffset(offset + PAGE)}>Next</button>
        </div>
      </section>
      {selected ? (
        <Detail key={selected.id} ticket={selected} onChange={(t) => { replace(t); bump(false); }}
          onDeleted={() => { setSel(null); bump(true); }} onError={onError} />
      ) : (
        <aside className="detail empty">Select a ticket to see its analysis and suggested resolution.</aside>
      )}
    </div>
  );
}

function NewTicket({ onCreated, onError }) {
  const [form, setForm] = useState({ title: "", description: "", customer_email: "" });
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm((p) => ({ ...p, [k]: e.target.value }));
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { await api.create(form); setForm({ title: "", description: "", customer_email: "" }); onCreated(); }
    catch (err) { onError(err.message); }
    finally { setBusy(false); }
  };
  return (
    <form className="new" onSubmit={submit}>
      <h2>New ticket</h2>
      <label>Customer email<input type="email" required value={form.customer_email} onChange={set("customer_email")} /></label>
      <label>Title<input required minLength={3} maxLength={200} value={form.title} onChange={set("title")} /></label>
      <label>Description<textarea required minLength={10} rows={7} value={form.description} onChange={set("description")} /></label>
      <button className="primary" disabled={busy}>{busy ? "Analysing…" : "Create ticket"}</button>
    </form>
  );
}

function Bars({ title, data, order, kind }) {
  const keys = order || Object.keys(data || {});
  const max = Math.max(1, ...keys.map((k) => data?.[k] || 0));
  return (
    <section className="panel">
      <h3>{title}</h3>
      {keys.map((k) => (
        <div className="bar" key={k}>
          <span>{label(k)}</span>
          <div><i className={kind ? `${kind}-${k.replace(" ", "-")}` : ""} style={{ width: `${((data?.[k] || 0) / max) * 100}%` }} /></div>
          <b>{data?.[k] || 0}</b>
        </div>
      ))}
    </section>
  );
}

function Dashboard({ refreshKey, onError }) {
  const [s, setS] = useState(null);
  useEffect(() => { api.stats().then(setS).catch((e) => onError(e.message)); }, [refreshKey]);
  if (!s) return <p className="muted">Loading…</p>;
  const open = (s.by_status.open || 0) + (s.by_status.in_progress || 0);
  return (
    <div data-testid="dashboard">
      <div className="kpis">
        <div><b data-testid="kpi-total">{s.total}</b><span>total tickets</span></div>
        <div><b>{open}</b><span>awaiting resolution</span></div>
        <div className={s.open_critical ? "alert" : ""}><b data-testid="kpi-critical">{s.open_critical}</b><span>critical and unresolved</span></div>
      </div>
      <div className="panels">
        <Bars title="By priority" data={s.by_priority} order={PRIORITIES} kind="prio" />
        <Bars title="By status" data={s.by_status} order={STATUSES} />
        <Bars title="By category" data={s.by_category} order={CATEGORIES} />
        <Bars title="By sentiment" data={s.by_sentiment} order={SENTIMENTS} kind="sent" />
        <Bars title="Created, last 7 days" data={Object.fromEntries(s.last7.map((d) => [d.date.slice(5), d.count]))} />
      </div>
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("tickets");
  const [refreshKey, setRefreshKey] = useState(0);
  const [error, setError] = useState("");
  const bump = useCallback((reload = true) => reload && setRefreshKey((k) => k + 1), []);
  const showError = useCallback((m) => { setError(m); setTimeout(() => setError(""), 6000); }, []);
  const tabs = [["tickets", "Tickets"], ["new", "New ticket"], ["dashboard", "Dashboard"]];

  return (
    <>
      <header>
        <h1>TicketLens</h1>
        <nav>
          {tabs.map(([id, name]) => (
            <button key={id} className={tab === id ? "on" : ""} onClick={() => setTab(id)}>{name}</button>
          ))}
        </nav>
      </header>
      {error && <div className="error" role="alert">{error}</div>}
      <main>
        {tab === "tickets" && <Tickets refreshKey={refreshKey} bump={bump} onError={showError} />}
        {tab === "new" && <NewTicket onError={showError} onCreated={() => { bump(); setTab("tickets"); }} />}
        {tab === "dashboard" && <Dashboard refreshKey={refreshKey} onError={showError} />}
      </main>
    </>
  );
}
