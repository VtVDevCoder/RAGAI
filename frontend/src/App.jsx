import { useState, useEffect, useRef, useCallback } from "react";

const API_BASE = "/api";

/* ═══════════════════════════════════════════════════════════════
   GLOBAL STYLES
═══════════════════════════════════════════════════════════════ */
const STYLES = `
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@400;500&family=Inter:wght@300;400;500&display=swap');

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --bg: #0b0d11;
    --surface: #13161c;
    --surface2: #1c2029;
    --border: #252933;
    --accent: #5d9cf5;
    --accent2: #a78bfa;
    --text: #e8eaf0;
    --muted: #5a6070;
    --muted2: #3d4455;
    --green: #4ade80;
    --amber: #fbbf24;
    --red: #f87171;
    --radius: 10px;
    --font-head: 'Syne', sans-serif;
    --font-body: 'Inter', sans-serif;
    --font-mono: 'JetBrains Mono', monospace;
  }

  html, body, #root { height: 100%; }
  body { background: var(--bg); color: var(--text); font-family: var(--font-body); font-size: 14px; line-height: 1.6; }

  /* ── Auth ── */
  .auth-root { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: var(--bg); position: relative; overflow: hidden; }
  .auth-glow { position: absolute; width: 600px; height: 600px; border-radius: 50%; background: radial-gradient(circle, rgba(93,156,245,.12) 0%, transparent 70%); top: 50%; left: 50%; transform: translate(-50%,-50%); pointer-events: none; }
  .auth-card { position: relative; z-index: 1; background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 40px; width: 380px; display: flex; flex-direction: column; gap: 16px; }
  .auth-logo { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
  .logo-mark { font-size: 22px; color: var(--accent); }
  .logo-text { font-family: var(--font-head); font-weight: 800; font-size: 18px; letter-spacing: -0.5px; }
  .auth-title { font-family: var(--font-head); font-size: 22px; font-weight: 700; }
  .auth-sub { color: var(--muted); font-size: 13px; margin-top: -8px; }
  .auth-error { color: var(--red); font-size: 12px; background: rgba(248,113,113,.08); border: 1px solid rgba(248,113,113,.2); border-radius: 6px; padding: 8px 12px; }
  .field-stack { display: flex; flex-direction: column; gap: 10px; }
  .field { background: var(--surface2); border: 1px solid var(--border); border-radius: var(--radius); padding: 10px 14px; color: var(--text); font-family: var(--font-body); font-size: 14px; outline: none; transition: border .2s; width: 100%; }
  .field:focus { border-color: var(--accent); }
  .field::placeholder { color: var(--muted); }
  .btn-primary { background: var(--accent); color: #fff; border: none; border-radius: var(--radius); padding: 11px 20px; font-family: var(--font-head); font-weight: 600; font-size: 14px; cursor: pointer; transition: opacity .2s, transform .1s; display: flex; align-items: center; justify-content: center; gap: 8px; }
  .btn-primary:hover:not(:disabled) { opacity: .88; }
  .btn-primary:active:not(:disabled) { transform: scale(.98); }
  .btn-primary:disabled { opacity: .45; cursor: not-allowed; }
  .btn-ghost { background: none; border: 1px solid var(--border); border-radius: var(--radius); color: var(--muted); padding: 10px 20px; font-size: 13px; cursor: pointer; transition: border-color .2s, color .2s; }
  .btn-ghost:hover { border-color: var(--accent); color: var(--text); }
  .btn-secondary { background: var(--surface2); border: 1px solid var(--border); border-radius: 7px; color: var(--text); padding: 7px 14px; font-size: 13px; cursor: pointer; transition: border-color .2s; }
  .btn-secondary:hover:not(:disabled) { border-color: var(--accent); }
  .btn-secondary:disabled { opacity: .4; cursor: not-allowed; }
  .btn-danger { background: none; border: 1px solid transparent; border-radius: 7px; color: var(--muted); padding: 7px 10px; font-size: 13px; cursor: pointer; transition: all .2s; }
  .btn-danger:hover { color: var(--red); border-color: rgba(248,113,113,.3); }

  /* ── Spinner ── */
  .spinner { width: 16px; height: 16px; border: 2px solid rgba(255,255,255,.2); border-top-color: #fff; border-radius: 50%; animation: spin .7s linear infinite; display: inline-block; }
  .spinner-lg { width: 28px; height: 28px; border-width: 3px; border-color: var(--border); border-top-color: var(--accent); }
  @keyframes spin { to { transform: rotate(360deg); } }

  /* ── Badge ── */
  .badge { font-family: var(--font-mono); font-size: 10px; padding: 2px 8px; border-radius: 20px; font-weight: 500; }
  .badge-pending { background: rgba(90,96,112,.2); color: var(--muted); border: 1px solid var(--muted2); }
  .badge-processing { background: rgba(251,191,36,.1); color: var(--amber); border: 1px solid rgba(251,191,36,.25); animation: pulse 1.5s ease infinite; }
  .badge-indexed { background: rgba(74,222,128,.1); color: var(--green); border: 1px solid rgba(74,222,128,.25); }
  .badge-failed { background: rgba(248,113,113,.1); color: var(--red); border: 1px solid rgba(248,113,113,.25); }
  @keyframes pulse { 0%,100% { opacity:1 } 50% { opacity:.55 } }

  /* ── App shell ── */
  .app-root { display: flex; height: 100vh; overflow: hidden; }
  .sidebar { width: 220px; min-width: 220px; background: var(--surface); border-right: 1px solid var(--border); display: flex; flex-direction: column; padding: 20px 0; }
  .sidebar-logo { display: flex; align-items: center; gap: 8px; padding: 0 20px 24px; }
  .sidebar-nav { display: flex; flex-direction: column; gap: 2px; padding: 0 10px; }
  .nav-item { display: flex; align-items: center; gap: 10px; background: none; border: none; border-radius: 8px; color: var(--muted); padding: 9px 12px; font-family: var(--font-body); font-size: 13px; cursor: pointer; transition: background .15s, color .15s; text-align: left; }
  .nav-item:hover { background: var(--surface2); color: var(--text); }
  .nav-item.active { background: var(--surface2); color: var(--text); }
  .nav-icon { font-size: 15px; width: 18px; text-align: center; }
  .sidebar-stats { margin-top: auto; padding: 16px 20px; border-top: 1px solid var(--border); display: flex; flex-direction: column; gap: 8px; }
  .stat-row { display: flex; justify-content: space-between; align-items: center; font-size: 12px; }
  .stat-label { color: var(--muted); }
  .stat-val { font-family: var(--font-mono); font-weight: 500; }
  .stat-green { color: var(--green); }
  .stat-amber { color: var(--amber); }
  .sidebar-logout { margin: 12px 10px 0; background: none; border: none; color: var(--muted); font-size: 12px; cursor: pointer; text-align: left; padding: 8px 12px; border-radius: 8px; transition: color .15s; }
  .sidebar-logout:hover { color: var(--red); }
  .main { flex: 1; overflow-y: auto; background: var(--bg); }
  .section { padding: 36px 40px; max-width: 900px; }
  .section-header { margin-bottom: 28px; }
  .section-title { font-family: var(--font-head); font-size: 22px; font-weight: 700; margin-bottom: 4px; }
  .section-sub { color: var(--muted); font-size: 13px; }

  /* ── Docs ── */
  .doc-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }
  .doc-card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 20px; display: flex; flex-direction: column; gap: 12px; transition: border-color .2s; }
  .doc-card:hover { border-color: var(--muted2); }
  .doc-card-top { display: flex; justify-content: space-between; align-items: flex-start; }
  .doc-icon { font-family: var(--font-mono); font-size: 10px; font-weight: 500; background: rgba(93,156,245,.12); color: var(--accent); border: 1px solid rgba(93,156,245,.2); border-radius: 5px; padding: 3px 7px; }
  .doc-title { font-family: var(--font-head); font-size: 15px; font-weight: 600; line-height: 1.3; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .doc-meta { display: flex; gap: 10px; flex-wrap: wrap; }
  .doc-meta span { font-size: 11px; color: var(--muted); font-family: var(--font-mono); }
  .doc-actions { display: flex; gap: 8px; margin-top: 4px; }
  .empty-state { display: flex; flex-direction: column; align-items: center; gap: 14px; padding: 80px 20px; color: var(--muted); }
  .empty-icon { font-size: 36px; }
  .empty-text { font-size: 14px; }

  /* ── Upload ── */
  .upload-zone-wrap { max-width: 480px; display: flex; flex-direction: column; gap: 14px; }
  .upload-zone { background: var(--surface); border: 2px dashed var(--border); border-radius: 14px; padding: 48px; text-align: center; cursor: pointer; transition: border-color .2s, background .2s; display: flex; flex-direction: column; align-items: center; gap: 12px; }
  .upload-zone:hover, .upload-zone.drag-over { border-color: var(--accent); background: rgba(93,156,245,.04); }
  .upload-zone.has-file { cursor: default; }
  .upload-icon { font-size: 24px; color: var(--muted); }
  .upload-label { color: var(--muted); font-size: 13px; }
  .file-selected { display: flex; align-items: center; gap: 10px; }
  .file-icon { font-size: 20px; }
  .file-name { font-family: var(--font-mono); font-size: 12px; color: var(--accent); }
  .file-remove { background: none; border: none; color: var(--muted); cursor: pointer; font-size: 14px; }
  .upload-meta { display: flex; gap: 10px; }
  .upload-meta .field { flex: 1; }
  .icon-btn { background: none; border: none; color: var(--muted); font-size: 16px; cursor: pointer; padding: 4px 8px; border-radius: 6px; transition: color .15s; }
  .icon-btn:hover { color: var(--text); }

  /* ════════════════════════════════════════════════
     CHAT TAB
  ════════════════════════════════════════════════ */
  .chat-root { display: flex; height: 100%; overflow: hidden; }

  .chat-sidebar { width: 260px; min-width: 260px; background: var(--surface); border-right: 1px solid var(--border); display: flex; flex-direction: column; overflow: hidden; }
  .chat-sidebar-header { padding: 18px 16px 12px; border-bottom: 1px solid var(--border); }
  .chat-sidebar-title { font-family: var(--font-head); font-size: 13px; font-weight: 700; letter-spacing: .04em; color: var(--muted); text-transform: uppercase; }
  .chat-sidebar-doc { margin-top: 8px; display: flex; align-items: center; gap: 8px; }
  .chat-sidebar-doc select { flex:1; background: var(--surface2); border: 1px solid var(--border); border-radius: 7px; color: var(--text); padding: 7px 10px; font-size: 12px; font-family: var(--font-body); cursor: pointer; outline: none; }
  .chat-sidebar-doc select:focus { border-color: var(--accent); }

  .chat-history { flex: 1; overflow-y: auto; padding: 8px; display: flex; flex-direction: column; gap: 2px; }
  .chat-history::-webkit-scrollbar { width: 4px; }
  .chat-history::-webkit-scrollbar-thumb { background: var(--muted2); border-radius: 4px; }

  .q-item { border-radius: 8px; padding: 10px 12px; cursor: pointer; transition: background .15s; border: 1px solid transparent; }
  .q-item:hover { background: var(--surface2); }
  .q-item.active { background: var(--surface2); border-color: var(--accent); }
  .q-item-text { font-size: 12px; color: var(--text); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; line-height: 1.4; }
  .q-item-meta { display: flex; align-items: center; gap: 6px; margin-top: 5px; }
  .q-item-status { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
  .q-item-status.done { background: var(--green); }
  .q-item-status.loading { background: var(--amber); animation: pulse 1s ease infinite; }
  .q-item-status.error { background: var(--red); }
  .q-item-status.queued { background: var(--muted2); }
  .q-item-doc { font-size: 10px; color: var(--muted); font-family: var(--font-mono); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex:1; }
  .q-item-delete { background: none; border: none; color: var(--muted2); cursor: pointer; font-size: 12px; padding: 0 2px; border-radius: 3px; line-height: 1; transition: color .15s; }
  .q-item-delete:hover { color: var(--red); }

  .chat-history-empty { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; color: var(--muted2); padding: 20px; text-align: center; }
  .chat-history-empty-icon { font-size: 28px; opacity: .5; }
  .chat-history-empty-text { font-size: 12px; line-height: 1.5; }

  .chat-main { flex: 1; display: flex; flex-direction: column; overflow: hidden; position: relative; }

  .chat-welcome { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 16px; padding: 40px; text-align: center; }
  .chat-welcome-icon { font-size: 40px; opacity: .3; }
  .chat-welcome-title { font-family: var(--font-head); font-size: 24px; font-weight: 800; color: var(--text); }
  .chat-welcome-sub { color: var(--muted); font-size: 14px; max-width: 380px; line-height: 1.6; }

  .chat-view { flex: 1; overflow-y: auto; padding: 32px 48px; display: flex; flex-direction: column; gap: 28px; }
  .chat-view::-webkit-scrollbar { width: 4px; }
  .chat-view::-webkit-scrollbar-thumb { background: var(--muted2); border-radius: 4px; }

  .chat-bubble-wrap { display: flex; flex-direction: column; gap: 12px; max-width: 700px; margin: 0 auto; width: 100%; }

  .chat-q { align-self: flex-end; background: var(--accent); color: #fff; border-radius: 14px 14px 4px 14px; padding: 12px 16px; font-size: 14px; max-width: 80%; line-height: 1.5; }
  .chat-q-doc { align-self: flex-end; font-size: 10px; color: var(--muted); font-family: var(--font-mono); }

  .chat-a { background: var(--surface); border: 1px solid var(--border); border-radius: 4px 14px 14px 14px; padding: 16px 18px; font-size: 14px; line-height: 1.7; white-space: pre-wrap; max-width: 100%; }
  .chat-a.loading-bubble { display: flex; align-items: center; gap: 8px; color: var(--muted); }
  .chat-a.error-bubble { color: var(--red); border-color: rgba(248,113,113,.25); }

  .chat-sources { display: flex; flex-direction: column; gap: 6px; }
  .chat-sources-label { font-family: var(--font-mono); font-size: 10px; color: var(--muted); letter-spacing: .06em; }
  .chat-source-chip { background: var(--surface2); border: 1px solid var(--border); border-radius: 6px; padding: 6px 10px; font-size: 11px; color: var(--muted); border-left: 3px solid var(--accent2); }
  .chat-source-chip strong { color: var(--accent2); font-family: var(--font-mono); margin-right: 6px; }

  /* sync indicator */
  .sync-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--green); display: inline-block; margin-right: 4px; }
  .sync-dot.syncing { background: var(--amber); animation: pulse 1s ease infinite; }

  /* prompt bar */
  .chat-bar { padding: 16px 48px 24px; border-top: 1px solid var(--border); background: var(--bg); }
  .chat-bar-inner { max-width: 700px; margin: 0 auto; display: flex; flex-direction: column; gap: 10px; }
  .chat-bar-row { display: flex; gap: 10px; align-items: flex-end; }
  .chat-textarea { flex: 1; background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 14px 16px; color: var(--text); font-family: var(--font-body); font-size: 14px; outline: none; resize: none; min-height: 52px; max-height: 160px; transition: border .2s; line-height: 1.5; }
  .chat-textarea:focus { border-color: var(--accent); }
  .chat-textarea::placeholder { color: var(--muted); }
  .chat-send { background: var(--accent); border: none; border-radius: 12px; color: #fff; width: 48px; height: 48px; font-size: 20px; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: opacity .2s, transform .1s; flex-shrink: 0; }
  .chat-send:hover:not(:disabled) { opacity: .85; }
  .chat-send:active:not(:disabled) { transform: scale(.95); }
  .chat-send:disabled { opacity: .4; cursor: not-allowed; }

  .chat-bar-meta { display: flex; align-items: center; gap: 8px; font-size: 11px; color: var(--muted); padding: 0 2px; }
  .queue-badge { background: rgba(251,191,36,.12); color: var(--amber); border: 1px solid rgba(251,191,36,.25); border-radius: 20px; padding: 2px 8px; font-family: var(--font-mono); font-size: 10px; }
  .no-doc-warn { color: var(--amber); font-size: 12px; }

  .thinking-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); animation: bounce .9s ease infinite; display: inline-block; }
  .thinking-dot:nth-child(2) { animation-delay: .15s; }
  .thinking-dot:nth-child(3) { animation-delay: .3s; }
  @keyframes bounce { 0%,100% { transform:translateY(0) } 50% { transform:translateY(-5px) } }
  @keyframes fadeIn { from { opacity:0 } to { opacity:1 } }
`;

/* ═══════════════════════════════════════════════════════════════
   useAuth
═══════════════════════════════════════════════════════════════ */
function useAuth() {
  const [tokens, setTokens] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("rag_tokens") || "null");
    } catch {
      return null;
    }
  });
  const tokensRef = useRef(tokens);
  useEffect(() => {
    tokensRef.current = tokens;
  }, [tokens]);
  const login = useCallback((t) => {
    localStorage.setItem("rag_tokens", JSON.stringify(t));
    tokensRef.current = t;
    setTokens(t);
  }, []);
  const logout = useCallback(() => {
    localStorage.removeItem("rag_tokens");
    setTokens(null);
  }, []);

  const authFetch = useCallback(
    async (url, opts = {}) => {
      const token =
        tokensRef.current?.access ||
        JSON.parse(localStorage.getItem("rag_tokens") || "null")?.access;

      const isFormData = opts.body instanceof FormData;
      const defaultHeaders = isFormData
        ? {}
        : { "Content-Type": "application/json" };

      const res = await fetch(url, {
        ...opts,
        headers: {
          Authorization: `Bearer ${token}`,
          ...defaultHeaders,
          ...(isFormData ? {} : opts.headers),
        },
      });

      if (res.status === 401) {
        logout();
        throw new Error("Unauthorized");
      }
      return res;
    },
    [logout],
  );

  return { tokens, login, logout, authFetch, isAuthed: !!tokens };
}

/* ═══════════════════════════════════════════════════════════════
   AuthScreen
═══════════════════════════════════════════════════════════════ */
function AuthScreen({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ username: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setLoading(true);
    setError("");
    try {
      if (mode === "register") {
        const r = await fetch(`${API_BASE}/auth/register/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(form),
        });
        if (!r.ok) {
          const d = await r.json();
          throw new Error(Object.values(d).flat().join(" "));
        }
      }
      const r = await fetch(`${API_BASE}/auth/token/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: form.username,
          password: form.password,
        }),
      });
      if (!r.ok) throw new Error("Credenciais inválidas");
      onLogin(await r.json());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-root">
      <div className="auth-glow" />
      <div className="auth-card">
        <div className="auth-logo">
          <span className="logo-mark">⬡</span>
          <span className="logo-text">RAG Enterprise</span>
        </div>
        <h1 className="auth-title">
          {mode === "login" ? "Bem-vindo de volta" : "Criar conta"}
        </h1>
        <p className="auth-sub">
          {mode === "login"
            ? "Entre para acessar seus documentos"
            : "Comece a indexar seus documentos"}
        </p>
        <div className="field-stack">
          <input
            className="field"
            type="text"
            placeholder="Usuário"
            value={form.username}
            onChange={(e) => setForm({ ...form, username: e.target.value })}
            onKeyDown={(e) => e.key === "Enter" && submit()}
          />
          {mode === "register" && (
            <input
              className="field"
              type="email"
              placeholder="E-mail"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          )}
          <input
            className="field"
            type="password"
            placeholder="Senha"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            onKeyDown={(e) => e.key === "Enter" && submit()}
          />
        </div>
        {error && <p className="auth-error">{error}</p>}
        <button className="btn-primary" onClick={submit} disabled={loading}>
          {loading ? (
            <span className="spinner" />
          ) : mode === "login" ? (
            "Entrar"
          ) : (
            "Criar conta"
          )}
        </button>
        <button
          className="btn-ghost"
          onClick={() => {
            setMode(mode === "login" ? "register" : "login");
            setError("");
          }}
        >
          {mode === "login"
            ? "Não tem conta? Registre-se"
            : "Já tem conta? Entrar"}
        </button>
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════
   StatusBadge
═══════════════════════════════════════════════════════════════ */
function StatusBadge({ status }) {
  const map = {
    PENDING: { label: "Pendente", cls: "badge-pending" },
    PROCESSING: { label: "Processando", cls: "badge-processing" },
    INDEXED: { label: "Indexado", cls: "badge-indexed" },
    FAILED: { label: "Falhou", cls: "badge-failed" },
  };
  const s = map[status] || { label: status, cls: "badge-pending" };
  return <span className={`badge ${s.cls}`}>{s.label}</span>;
}

/* ═══════════════════════════════════════════════════════════════
   UploadZone
═══════════════════════════════════════════════════════════════ */
function UploadZone({ onUpload }) {
  const [drag, setDrag] = useState(false);
  const [title, setTitle] = useState("");
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const inputRef = useRef();

  const handleFile = (f) => {
    setFile(f);
    if (!title) setTitle(f.name.replace(/\.pdf$/i, ""));
  };
  const submit = async () => {
    if (!file || !title) return;
    setUploading(true);
    await onUpload(file, title);
    setFile(null);
    setTitle("");
    setUploading(false);
  };

  return (
    <div className="upload-zone-wrap">
      <div
        className={`upload-zone ${drag ? "drag-over" : ""} ${file ? "has-file" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          const f = e.dataTransfer.files[0];
          if (f?.type === "application/pdf") handleFile(f);
        }}
        onClick={() => !file && inputRef.current.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf"
          style={{ display: "none" }}
          onChange={(e) => e.target.files[0] && handleFile(e.target.files[0])}
        />
        {file ? (
          <div className="file-selected">
            <span className="file-icon">📄</span>
            <span className="file-name">{file.name}</span>
            <button
              className="file-remove"
              onClick={(e) => {
                e.stopPropagation();
                setFile(null);
                setTitle("");
              }}
            >
              ✕
            </button>
          </div>
        ) : (
          <>
            <div className="upload-icon">↑</div>
            <p className="upload-label">
              Arraste um PDF ou clique para selecionar
            </p>
          </>
        )}
      </div>
      {file && (
        <div className="upload-meta">
          <input
            className="field"
            type="text"
            placeholder="Título do documento"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <button
            className="btn-primary"
            onClick={submit}
            disabled={uploading || !title}
          >
            {uploading ? <span className="spinner" /> : "Enviar"}
          </button>
        </div>
      )}
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════
   DocCard
═══════════════════════════════════════════════════════════════ */
function DocCard({ doc, onDelete }) {
  return (
    <div className="doc-card">
      <div className="doc-card-top">
        <div className="doc-icon">PDF</div>
        <StatusBadge status={doc.status} />
      </div>
      <h3 className="doc-title">{doc.title}</h3>
      <div className="doc-meta">
        {doc.page_count != null && <span>{doc.page_count} págs.</span>}
        {doc.chunk_count != null && <span>{doc.chunk_count} chunks</span>}
        <span>{new Date(doc.created_at).toLocaleDateString("pt-BR")}</span>
      </div>
      <div className="doc-actions">
        <button className="btn-danger" onClick={() => onDelete(doc.id)}>
          ✕ Remover
        </button>
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════
   CHAT TAB  — server-driven queue
   • POST /api/documents/queries/         → create (backend enqueues via Celery)
   • GET  /api/documents/queries/         → full history (all devices)
   • GET  /api/documents/queries/?document=<id> → filtered
   • DELETE /api/documents/queries/<id>/  → delete entry
   • Polling every 2 s while any item is queued/processing
═══════════════════════════════════════════════════════════════ */
function ChatTab({ authFetch, docs }) {
  const [queries, setQueries] = useState([]); // server query objects
  const [selectedId, setSelectedId] = useState(null);
  const [input, setInput] = useState("");
  const [selectedDocId, setSelectedDocId] = useState("");
  const [sending, setSending] = useState(false);
  const [syncing, setSyncing] = useState(false); // true while polling
  const [loadingHistory, setLoadingHistory] = useState(true);
  const pollTimer = useRef(null);
  const textareaRef = useRef();
  const viewRef = useRef();

  const indexedDocs = docs.filter((d) => d.status === "INDEXED");

  // ── helpers ─────────────────────────────────────────────────
  const hasPending = (list) =>
    list.some((q) => q.status === "queued" || q.status === "processing");

  // ── fetch history from server ────────────────────────────────
  const fetchQueries = useCallback(
    async (quiet = false) => {
      if (!quiet) setLoadingHistory(true);
      try {
        const r = await authFetch(`${API_BASE}/queries/`);
        if (!r.ok) return;
        const d = await r.json();
        const list = d.results || d;
        setQueries(list);
        return list;
      } catch {
        /* network error, ignore */
      } finally {
        if (!quiet) setLoadingHistory(false);
      }
    },
    [authFetch],
  );

  // ── polling: runs every 2 s while items are pending ─────────
  const startPolling = useCallback(() => {
    if (pollTimer.current) return;
    pollTimer.current = setInterval(async () => {
      setSyncing(true);
      const list = await fetchQueries(true);
      setSyncing(false);
      if (list && !hasPending(list)) {
        clearInterval(pollTimer.current);
        pollTimer.current = null;
      }
    }, 2000);
  }, [fetchQueries]);

  const stopPolling = useCallback(() => {
    if (pollTimer.current) {
      clearInterval(pollTimer.current);
      pollTimer.current = null;
    }
  }, []);

  // ── mount: load history; also poll if needed ─────────────────
  useEffect(() => {
    fetchQueries().then((list) => {
      if (list && hasPending(list)) startPolling();
    });
    return () => stopPolling();
  }, [fetchQueries, startPolling, stopPolling]);

  // ── re-focus polling when tab becomes visible ────────────────
  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState === "visible") {
        fetchQueries(true).then((list) => {
          if (list && hasPending(list)) startPolling();
          else stopPolling();
        });
      }
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, [fetchQueries, startPolling, stopPolling]);

  // ── scroll to bottom when selected item updates ──────────────
  useEffect(() => {
    if (viewRef.current)
      viewRef.current.scrollTop = viewRef.current.scrollHeight;
  }, [queries, selectedId]);

  // ── send question ────────────────────────────────────────────
  const sendQuestion = async () => {
    const q = input.trim();
    if (!q || !selectedDocId || sending) return;
    setSending(true);
    try {
      const r = await authFetch(`${API_BASE}/queries/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ document: selectedDocId, question: q }),
      });
      if (!r.ok) throw new Error("Erro ao criar consulta");
      const newQuery = await r.json();
      setQueries((prev) => [newQuery, ...prev]);
      setSelectedId(newQuery.id);
      setInput("");
      textareaRef.current?.focus();
      startPolling();
    } catch (e) {
      console.error(e);
    } finally {
      setSending(false);
    }
  };

  // ── delete query ─────────────────────────────────────────────
  const deleteQuery = async (id, e) => {
    e.stopPropagation();
    try {
      await authFetch(`${API_BASE}/queries/${id}/`, { method: "DELETE" });
      setQueries((prev) => prev.filter((x) => x.id !== id));
      if (selectedId === id) setSelectedId(null);
    } catch {}
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendQuestion();
    }
  };

  const selected = queries.find((e) => e.id === selectedId);
  const pendingCount = queries.filter(
    (q) => q.status === "queued" || q.status === "processing",
  ).length;

  // ── status dot class ─────────────────────────────────────────
  const dotClass = (s) =>
    s === "done"
      ? "done"
      : s === "processing"
        ? "loading"
        : s === "error"
          ? "error"
          : "queued";

  return (
    <div className="chat-root">
      {/* ── left: history sidebar ── */}
      <div className="chat-sidebar">
        <div className="chat-sidebar-header">
          <div
            className="chat-sidebar-title"
            style={{ display: "flex", alignItems: "center", gap: 6 }}
          >
            <span
              className={`sync-dot ${syncing ? "syncing" : ""}`}
              title={syncing ? "Sincronizando…" : "Sincronizado"}
            />
            Histórico
          </div>
          <div className="chat-sidebar-doc">
            <select
              value={selectedDocId}
              onChange={(e) => setSelectedDocId(e.target.value)}
            >
              <option value="">— Selecione um documento —</option>
              {indexedDocs.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.title}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="chat-history">
          {loadingHistory ? (
            <div className="chat-history-empty">
              <span className="spinner spinner-lg" />
            </div>
          ) : queries.length === 0 ? (
            <div className="chat-history-empty">
              <div className="chat-history-empty-icon">💬</div>
              <div className="chat-history-empty-text">
                Suas perguntas aparecerão aqui
              </div>
            </div>
          ) : (
            queries.map((e) => (
              <div
                key={e.id}
                className={`q-item ${selectedId === e.id ? "active" : ""}`}
                onClick={() => setSelectedId(e.id)}
              >
                <div className="q-item-text">{e.question}</div>
                <div className="q-item-meta">
                  <div className={`q-item-status ${dotClass(e.status)}`} />
                  <div className="q-item-doc">{e.doc_title || e.document}</div>
                  <button
                    className="q-item-delete"
                    onClick={(ev) => deleteQuery(e.id, ev)}
                  >
                    ✕
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* ── center: chat area ── */}
      <div className="chat-main">
        {!selected ? (
          <div className="chat-welcome">
            <div className="chat-welcome-icon">🧠</div>
            <div className="chat-welcome-title">Pergunte ao documento</div>
            <div className="chat-welcome-sub">
              Selecione um documento indexado, escreva sua pergunta e pressione
              Enter. O processamento acontece no servidor — você pode fechar o
              navegador e voltar depois.
            </div>
          </div>
        ) : (
          <div className="chat-view" ref={viewRef}>
            <div className="chat-bubble-wrap">
              <div className="chat-q-doc">
                {selected.doc_title || selected.document}
              </div>
              <div className="chat-q">{selected.question}</div>

              {selected.status === "queued" && (
                <div className="chat-a loading-bubble">
                  <span style={{ color: "var(--muted)" }}>⏳ Na fila…</span>
                </div>
              )}
              {selected.status === "processing" && (
                <div className="chat-a loading-bubble">
                  <span className="thinking-dot" />
                  <span className="thinking-dot" />
                  <span className="thinking-dot" />
                  <span style={{ marginLeft: 8, color: "var(--muted)" }}>
                    Processando…
                  </span>
                </div>
              )}
              {selected.status === "error" && (
                <div className="chat-a error-bubble">⚠ {selected.answer}</div>
              )}
              {selected.status === "done" && (
                <>
                  <div className="chat-a">{selected.answer}</div>
                  {selected.sources?.length > 0 && (
                    <div className="chat-sources">
                      <div className="chat-sources-label">FONTES</div>
                      {selected.sources.map((s, i) => (
                        <div key={i} className="chat-source-chip">
                          <strong>p.{s.page}</strong>
                          {s.text}
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        )}

        {/* prompt bar */}
        <div className="chat-bar">
          <div className="chat-bar-inner">
            <div className="chat-bar-row">
              <textarea
                ref={textareaRef}
                className="chat-textarea"
                placeholder={
                  !selectedDocId
                    ? "Selecione um documento acima…"
                    : "Faça uma pergunta… (Enter para enviar)"
                }
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={!selectedDocId || sending}
                rows={1}
                style={{ overflow: "hidden" }}
                onInput={(e) => {
                  e.target.style.height = "auto";
                  e.target.style.height =
                    Math.min(e.target.scrollHeight, 160) + "px";
                }}
              />
              <button
                className="chat-send"
                onClick={sendQuestion}
                disabled={!input.trim() || !selectedDocId || sending}
              >
                {sending ? (
                  <span
                    className="spinner"
                    style={{ borderTopColor: "#fff" }}
                  />
                ) : (
                  "↑"
                )}
              </button>
            </div>
            <div className="chat-bar-meta">
              {!selectedDocId && (
                <span className="no-doc-warn">
                  ⚠ Selecione um documento indexado
                </span>
              )}
              {pendingCount > 0 && (
                <span className="queue-badge">{pendingCount} na fila</span>
              )}
              {indexedDocs.length === 0 && docs.length > 0 && (
                <span className="no-doc-warn">
                  Nenhum documento indexado ainda
                </span>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════
   Dashboard
═══════════════════════════════════════════════════════════════ */
function Dashboard({ authFetch, logout }) {
  const [docs, setDocs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState("chat");

  const fetchDocs = useCallback(async () => {
    try {
      const r = await authFetch(`${API_BASE}/documents/`);
      if (!r.ok) return;
      const d = await r.json();
      setDocs(d.results || d);
    } catch {}
    setLoading(false);
  }, [authFetch]);

  useEffect(() => {
    fetchDocs();
    const interval = setInterval(fetchDocs, 5000);
    return () => clearInterval(interval);
  }, [fetchDocs]);

  const handleUpload = async (file, title) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("title", title);

    console.log("file object:", file);
    console.log("file name:", file?.name);
    console.log("file size:", file?.size);
    console.log("file type:", file?.type);
    for (const [k, v] of fd.entries()) {
      console.log("fd entry:", k, v);
    }
    try {
      const r = await authFetch(`${API_BASE}/documents/`, {
        method: "POST",
        body: fd,
      });
      const body = await r.json();
      console.log("upload response:", r.status, body);
      setTab("docs");
      fetchDocs();
    } catch {}
  };

  const handleDelete = async (id) => {
    if (!confirm("Remover este documento?")) return;
    await authFetch(`${API_BASE}/documents/${id}/`, { method: "DELETE" });
    fetchDocs();
  };

  const indexed = docs.filter((d) => d.status === "INDEXED").length;
  const processing = docs.filter((d) =>
    ["PENDING", "PROCESSING"].includes(d.status),
  ).length;

  return (
    <div className="app-root">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <span className="logo-mark">⬡</span>
          <span className="logo-text">RAG</span>
        </div>
        <nav className="sidebar-nav">
          <button
            className={`nav-item ${tab === "chat" ? "active" : ""}`}
            onClick={() => setTab("chat")}
          >
            <span className="nav-icon">💬</span> Chat
          </button>
          <button
            className={`nav-item ${tab === "docs" ? "active" : ""}`}
            onClick={() => setTab("docs")}
          >
            <span className="nav-icon">◫</span> Documentos
          </button>
          <button
            className={`nav-item ${tab === "upload" ? "active" : ""}`}
            onClick={() => setTab("upload")}
          >
            <span className="nav-icon">↑</span> Upload
          </button>
        </nav>
        <div className="sidebar-stats">
          <div className="stat-row">
            <span className="stat-label">Indexados</span>
            <span className="stat-val stat-green">{indexed}</span>
          </div>
          <div className="stat-row">
            <span className="stat-label">Processando</span>
            <span className="stat-val stat-amber">{processing}</span>
          </div>
          <div className="stat-row">
            <span className="stat-label">Total</span>
            <span className="stat-val">{docs.length}</span>
          </div>
        </div>
        <button className="sidebar-logout" onClick={logout}>
          Sair →
        </button>
      </aside>

      <main
        className="main"
        style={{ padding: 0, overflow: tab === "chat" ? "hidden" : "auto" }}
      >
        {tab === "chat" && (
          <div style={{ height: "100%" }}>
            {loading ? (
              <div
                className="empty-state"
                style={{
                  height: "100%",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <span className="spinner spinner-lg" />
              </div>
            ) : (
              <ChatTab authFetch={authFetch} docs={docs} />
            )}
          </div>
        )}

        {tab === "upload" && (
          <div className="section">
            <div className="section-header">
              <h2 className="section-title">Enviar documento</h2>
              <p className="section-sub">
                Faça upload de um PDF para indexação semântica
              </p>
            </div>
            <UploadZone onUpload={handleUpload} />
          </div>
        )}

        {tab === "docs" && (
          <div className="section">
            <div className="section-header">
              <h2 className="section-title">Seus documentos</h2>
              <p className="section-sub">
                {docs.length} documento{docs.length !== 1 ? "s" : ""} no acervo
              </p>
            </div>
            {loading ? (
              <div className="empty-state">
                <span className="spinner spinner-lg" />
              </div>
            ) : docs.length === 0 ? (
              <div className="empty-state">
                <p className="empty-icon">📂</p>
                <p className="empty-text">Nenhum documento ainda</p>
                <button
                  className="btn-primary"
                  onClick={() => setTab("upload")}
                >
                  Fazer upload
                </button>
              </div>
            ) : (
              <div className="doc-grid">
                {docs.map((d) => (
                  <DocCard key={d.id} doc={d} onDelete={handleDelete} />
                ))}
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════
   ROOT
═══════════════════════════════════════════════════════════════ */
export default function App() {
  const { login, logout, authFetch, isAuthed } = useAuth();
  return (
    <>
      <style>{STYLES}</style>
      {!isAuthed ? (
        <AuthScreen onLogin={login} />
      ) : (
        <Dashboard authFetch={authFetch} logout={logout} />
      )}
    </>
  );
}
