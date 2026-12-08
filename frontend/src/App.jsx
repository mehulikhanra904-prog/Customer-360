import { useEffect, useMemo, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const defaults = {
  gender: "Female", SeniorCitizen: 0, Partner: "No", Dependents: "No",
  tenure: 12, PhoneService: "Yes", MultipleLines: "No",
  InternetService: "Fiber optic", OnlineSecurity: "No", OnlineBackup: "No",
  DeviceProtection: "No", TechSupport: "No", StreamingTV: "No",
  StreamingMovies: "No", Contract: "Month-to-month", PaperlessBilling: "Yes",
  PaymentMethod: "Electronic check", MonthlyCharges: 75, TotalCharges: 900
};
const fields = [
  ["gender", "Gender", ["Female", "Male"]],
  ["SeniorCitizen", "Senior citizen", ["0", "1"]],
  ["Partner", "Partner", ["No", "Yes"]],
  ["Dependents", "Dependents", ["No", "Yes"]],
  ["tenure", "Tenure (months)", "number"],
  ["PhoneService", "Phone service", ["Yes", "No"]],
  ["MultipleLines", "Multiple lines", ["No", "Yes", "No phone service"]],
  ["InternetService", "Internet service", ["Fiber optic", "DSL", "No"]],
  ["OnlineSecurity", "Online security", ["No", "Yes", "No internet service"]],
  ["OnlineBackup", "Online backup", ["No", "Yes", "No internet service"]],
  ["DeviceProtection", "Device protection", ["No", "Yes", "No internet service"]],
  ["TechSupport", "Tech support", ["No", "Yes", "No internet service"]],
  ["StreamingTV", "Streaming TV", ["No", "Yes", "No internet service"]],
  ["StreamingMovies", "Streaming movies", ["No", "Yes", "No internet service"]],
  ["Contract", "Contract", ["Month-to-month", "One year", "Two year"]],
  ["PaperlessBilling", "Paperless billing", ["Yes", "No"]],
  ["PaymentMethod", "Payment method", ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]],
  ["MonthlyCharges", "Monthly charges", "number"],
  ["TotalCharges", "Total charges", "number"]
];

async function request(path, token, options = {}) {
  const response = await fetch(API + path, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers
    }
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Something went wrong. Please try again.");
  return data;
}

function CustomerFields({ value, onChange }) {
  return <div className="form-grid">
    {fields.map(([key, label, kind]) => <label className="field" key={key}>
      <span>{label}</span>
      {kind === "number" ? <input type="number" min="0" step="any" required value={value[key]} onChange={e => onChange({ ...value, [key]: Number(e.target.value) })} /> :
        <select value={String(value[key])} onChange={e => onChange({ ...value, [key]: key === "SeniorCitizen" ? Number(e.target.value) : e.target.value })}>
          {kind.map(option => <option key={option} value={option}>{option}</option>)}
        </select>}
    </label>)}
  </div>;
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("customer360_token") || "");
  const [user, setUser] = useState(null);
  const [mode, setMode] = useState("login");
  const [page, setPage] = useState("overview");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [overview, setOverview] = useState(null);
  const [customers, setCustomers] = useState([]);
  const [history, setHistory] = useState([]);
  const [result, setResult] = useState(null);
  const [credentials, setCredentials] = useState({ full_name: "", email: "", password: "" });
  const [customerId, setCustomerId] = useState("");
  const [customerForm, setCustomerForm] = useState({ ...defaults });
  const [externalId, setExternalId] = useState("");

  const headers = useMemo(() => token, [token]);

  async function loadDashboard(activeToken = headers) {
    const [me, stats, customerData, predictionData] = await Promise.all([
      request("/me", activeToken),
      request("/analytics/overview", activeToken),
      request("/customers?limit=100", activeToken),
      request("/predictions?limit=100", activeToken)
    ]);
    setUser(me); setOverview(stats); setCustomers(customerData.items || []);
    setHistory(predictionData.items || []);
  }

  useEffect(() => {
    if (!token) return;
    loadDashboard().catch(err => {
      setError(err.message);
      if (err.message.toLowerCase().includes("token") || err.message.toLowerCase().includes("credential")) logout();
    });
  }, [token]);

  function logout() {
    localStorage.removeItem("customer360_token");
    setToken(""); setUser(null); setOverview(null); setCustomers([]); setHistory([]);
  }

  async function authenticate(event) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      if (mode === "register") {
        await request("/register", "", { method: "POST", body: JSON.stringify(credentials) });
      }
      const form = new URLSearchParams({ username: credentials.email, password: credentials.password });
      const response = await fetch(API + "/login", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: form });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Login failed");
      localStorage.setItem("customer360_token", data.access_token);
      setToken(data.access_token);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function refresh() {
    setError("");
    try { await loadDashboard(); }
    catch (err) { setError(err.message); }
  }

  async function addCustomer(event) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      await request("/customers", token, { method: "POST", body: JSON.stringify({ ...customerForm, external_customer_id: externalId || null }) });
      setNotice("Customer saved successfully."); setExternalId(""); await refresh();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function runPrediction(event) {
    event.preventDefault(); setBusy(true); setError(""); setNotice(""); setResult(null);
    try {
      const payload = { ...customerForm };
      if (customerId) payload.customer_id = Number(customerId);
      const prediction = await request("/predict", token, { method: "POST", body: JSON.stringify(payload) });
      setResult(prediction); setNotice("Prediction saved to your history."); await refresh();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function removeCustomer(id) {
    if (!window.confirm("Delete this customer? Existing prediction history will be retained.")) return;
    setError(""); setNotice("");
    try {
      await request("/customers/" + id, token, { method: "DELETE" });
      setNotice("Customer deleted."); await refresh();
    } catch (err) { setError(err.message); }
  }

  if (!token || !user) {
    return <main className="auth-shell">
      <section className="auth-card">
        <div className="brand-mark">C<span>360</span></div>
        <p className="eyebrow">CUSTOMER INTELLIGENCE PLATFORM</p>
        <h1>{mode === "login" ? "Welcome back." : "Create your workspace."}</h1>
        <p className="muted">Understand customer behaviour. Identify churn risk. Take action earlier.</p>
        <form onSubmit={authenticate} className="stack-form">
          {mode === "register" && <label className="field"><span>Full name</span><input required minLength="2" value={credentials.full_name} onChange={e => setCredentials({ ...credentials, full_name: e.target.value })} /></label>}
          <label className="field"><span>Email address</span><input required type="email" value={credentials.email} onChange={e => setCredentials({ ...credentials, email: e.target.value })} /></label>
          <label className="field"><span>Password</span><input required type="password" minLength="8" value={credentials.password} onChange={e => setCredentials({ ...credentials, password: e.target.value })} /></label>
          {error && <p className="error">{error}</p>}
          <button className="primary-btn" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</button>
        </form>
        <button className="text-btn" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
          {mode === "login" ? "New to Customer360? Create an account" : "Already registered? Sign in"}
        </button>
        <p className="tiny">Your account is private. Predictions and customers are scoped to your login.</p>
      </section>
    </main>;
  }

  const nav = [["overview", "Overview"], ["customers", "Customers"], ["add", "Add customer"], ["predict", "Churn prediction"], ["history", "Prediction history"]];

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand-mark">C<span>360</span></div>
      <p className="side-label">WORKSPACE</p>
      <nav>{nav.map(([key, label]) => <button key={key} className={page === key ? "nav-item active" : "nav-item"} onClick={() => { setPage(key); setError(""); setNotice(""); }}>{label}</button>)}</nav>
      <div className="side-bottom"><div className="avatar">{user.full_name?.slice(0, 1).toUpperCase()}</div><div className="user-meta"><strong>{user.full_name}</strong><small>{user.email}</small></div><button className="logout" onClick={logout}>↗</button></div>
    </aside>

    <main className="main-area">
      <header className="topbar"><div><p className="eyebrow">CUSTOMER360 / WORKSPACE</p><h1>{nav.find(item => item[0] === page)?.[1]}</h1></div><button className="outline-btn" onClick={refresh}>↻ Refresh data</button></header>
      {error && <div className="alert error">{error}</div>}
      {notice && <div className="alert success">{notice}</div>}

      {page === "overview" && <section className="content">
        <div className="welcome"><div><p className="eyebrow">YOUR CUSTOMER SNAPSHOT</p><h2>Good to see you, {user.full_name.split(" ")[0]}.</h2><p>Here’s the latest view of your customer portfolio and churn predictions.</p></div><div className="welcome-icon">◈</div></div>
        <div className="stats-grid">
          <Stat label="Customers" value={overview?.total_customers ?? "—"} hint="Saved in your workspace" />
          <Stat label="Predictions run" value={overview?.total_predictions ?? "—"} hint="Historical predictions" />
          <Stat label="Churn predictions" value={overview?.churn_predictions ?? "—"} hint="Model classified as churn" />
          <Stat label="Average churn probability" value={`${overview?.average_churn_probability ?? 0}%`} hint="Across your prediction history" />
        </div>
        <div className="panel-grid">
          <section className="panel"><div className="panel-heading"><div><p className="eyebrow">RISK BREAKDOWN</p><h3>Prediction risk levels</h3></div></div>
            {["High", "Medium", "Low"].map(level => <div className="risk-row" key={level}><span>{level}</span><div className="bar-track"><i className={level.toLowerCase()} style={{ width: `${overview?.total_predictions ? (overview.risk_distribution[level] / overview.total_predictions) * 100 : 0}%` }} /></div><strong>{overview?.risk_distribution?.[level] ?? 0}</strong></div>)}
          </section>
          <section className="panel"><p className="eyebrow">MODEL OUTPUT</p><h3>Prediction mix</h3><div className="mix-number">{overview?.churn_prediction_rate ?? 0}%</div><p className="muted">Churn-classified predictions in your saved history. This is not the real-world churn rate of your entire customer base.</p></section>
        </div>
        <section className="panel"><div className="panel-heading"><div><p className="eyebrow">RECENT ACTIVITY</p><h3>Latest predictions</h3></div><button className="text-btn" onClick={() => setPage("history")}>View history →</button></div><HistoryTable items={overview?.recent_predictions || []} /></section>
      </section>}

      {page === "customers" && <section className="content"><div className="section-intro"><div><p className="eyebrow">CUSTOMER DIRECTORY</p><h2>Your customers</h2><p>Customer records are visible only to the account that created them.</p></div><button className="primary-btn compact" onClick={() => setPage("add")}>+ Add customer</button></div>
        <div className="panel table-wrap"><table><thead><tr><th>Record</th><th>Customer ID</th><th>Contract</th><th>Tenure</th><th>Monthly charge</th><th>Action</th></tr></thead><tbody>
          {customers.map(c => <tr key={c.id}><td>Customer #{c.id}</td><td>{c.external_customer_id || "—"}</td><td>{c.Contract}</td><td>{c.tenure} mo</td><td>{Number(c.MonthlyCharges).toFixed(2)}</td><td><button className="danger-btn" onClick={() => removeCustomer(c.id)}>Delete</button></td></tr>)}
          {!customers.length && <tr><td colSpan="6" className="empty">No customers yet. Add your first customer to get started.</td></tr>}
        </tbody></table></div>
      </section>}

      {page === "add" && <section className="content"><div className="section-intro"><div><p className="eyebrow">CUSTOMER MANAGEMENT</p><h2>Add a customer</h2><p>Enter the telecom service and billing details used by the churn model.</p></div></div>
        <form className="panel data-form" onSubmit={addCustomer}><label className="field id-field"><span>External customer ID (optional)</span><input value={externalId} onChange={e => setExternalId(e.target.value)} placeholder="e.g. CUST-1001" maxLength="50" /></label><CustomerFields value={customerForm} onChange={setCustomerForm} /><div className="form-actions"><button className="primary-btn" disabled={busy}>{busy ? "Saving…" : "Save customer"}</button></div></form>
      </section>}

      {page === "predict" && <section className="content"><div className="section-intro"><div><p className="eyebrow">MACHINE LEARNING</p><h2>Predict churn risk</h2><p>Submit customer attributes to estimate churn probability and receive retention suggestions.</p></div></div>
        <form className="panel data-form" onSubmit={runPrediction}><label className="field id-field"><span>Link to saved customer (optional)</span><select value={customerId} onChange={e => setCustomerId(e.target.value)}><option value="">No linked customer</option>{customers.map(c => <option key={c.id} value={c.id}>#{c.id} — {c.external_customer_id || "Customer"}</option>)}</select></label><CustomerFields value={customerForm} onChange={setCustomerForm} /><div className="form-actions"><button className="primary-btn" disabled={busy}>{busy ? "Analysing…" : "Run churn prediction"}</button></div></form>
        {result && <section className="result-card"><p className="eyebrow">PREDICTION RESULT</p><div className="result-top"><div><h2>{result.customer_churn_prediction}</h2><p className="muted">Prediction #{result.id} · {new Date(result.created_at).toLocaleString()}</p></div><span className={`risk-pill ${result.risk_level.toLowerCase()}`}>{result.risk_level} risk</span></div><div className="probability">{result.churn_probability}% <small>churn probability</small></div><h4>Suggested retention actions</h4><ul>{result.recommendations.map(item => <li key={item}>{item}</li>)}</ul></section>}
      </section>}

      {page === "history" && <section className="content"><div className="section-intro"><div><p className="eyebrow">MODEL ACTIVITY</p><h2>Prediction history</h2><p>Your latest saved churn predictions.</p></div></div><div className="panel table-wrap"><table><thead><tr><th>Prediction</th><th>Churn probability</th><th>Risk</th><th>Customer</th><th>Date</th></tr></thead><tbody>{history.map(item => <tr key={item.id}><td><span className={item.prediction === "Churn" ? "status-bad" : "status-good"}>{item.prediction}</span></td><td>{item.churn_probability}%</td><td><span className={`risk-pill ${item.risk_level.toLowerCase()}`}>{item.risk_level}</span></td><td>{item.customer_id ? `#${item.customer_id}` : "Unlinked"}</td><td>{new Date(item.created_at).toLocaleString()}</td></tr>)}{!history.length && <tr><td colSpan="5" className="empty">No predictions saved yet. Run your first prediction.</td></tr>}</tbody></table></div></section>}
      <footer className="footer">Customer360 · AI-assisted customer intelligence <span>Predictions support decisions; they do not replace human review.</span></footer>
    </main>
  </div>;
}

function Stat({ label, value, hint }) {
  return <article className="stat-card"><p>{label}</p><strong>{value}</strong><small>{hint}</small></article>;
}
function HistoryTable({ items }) {
  return <div className="mini-list">{items.length ? items.map(item => <div className="mini-row" key={item.id}><div><strong>{item.prediction}</strong><small>{new Date(item.created_at).toLocaleString()}</small></div><span className={`risk-pill ${item.risk_level.toLowerCase()}`}>{item.risk_level}</span><b>{item.churn_probability}%</b></div>) : <p className="empty">No prediction activity yet.</p>}</div>;
}
