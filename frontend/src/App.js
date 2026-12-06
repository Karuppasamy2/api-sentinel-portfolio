import React, { useState, useEffect, useCallback } from "react";

// ─── Config ───────────────────────────────────────────────────────
const BASE     = process.env.REACT_APP_API_URL || "http://localhost:8000";
const APP_NAME = process.env.REACT_APP_APP_NAME || "API Sentinel";

// ─── Design tokens — Light theme ─────────────────────────────────
const C = {
  bg:           "#f5f6fa",
  bgWhite:      "#ffffff",
  surface:      "#ffffff",
  surfaceHigh:  "#f8f9fc",
  border:       "#e4e7ef",
  borderHigh:   "#d0d5e8",
  accent:       "#4f6ef7",
  accentLight:  "#eef0fe",
  accentBorder: "#c7cefc",
  green:        "#12b76a",
  greenLight:   "#ecfdf3",
  greenBorder:  "#a9efcc",
  yellow:       "#f79009",
  yellowLight:  "#fffaeb",
  yellowBorder: "#fec84b",
  red:          "#f04438",
  redLight:     "#fef3f2",
  redBorder:    "#fecdca",
  purple:       "#7c3aed",
  purpleLight:  "#f5f3ff",
  purpleBorder: "#c4b5fd",
  text:         "#101828",
  textSub:      "#344054",
  textMuted:    "#667085",
  textFaint:    "#98a2b3",
  sidebar:      "#ffffff",
  sidebarBg:    "#f9fafb",
  shadow:       "0 1px 3px rgba(16,24,40,0.08), 0 1px 2px rgba(16,24,40,0.04)",
  shadowMd:     "0 4px 8px rgba(16,24,40,0.08), 0 2px 4px rgba(16,24,40,0.04)",
};

const mono = `'JetBrains Mono', 'Fira Code', 'Courier New', monospace`;
const sans = `'Plus Jakarta Sans', 'DM Sans', system-ui, sans-serif`;

// ─── Helpers ──────────────────────────────────────────────────────
const sevColor = (s) =>
  s === "CRITICAL" ? C.red :
  s === "HIGH"     ? C.red :
  s === "MEDIUM"   ? C.yellow : C.green;

const sevBg = (s) =>
  s === "CRITICAL" ? C.redLight :
  s === "HIGH"     ? C.redLight :
  s === "MEDIUM"   ? C.yellowLight : C.greenLight;

const sevBorder = (s) =>
  s === "CRITICAL" ? C.redBorder :
  s === "HIGH"     ? C.redBorder :
  s === "MEDIUM"   ? C.yellowBorder : C.greenBorder;

const timeAgo = (iso) => {
  if (!iso) return "";
  const diff = Date.now() - new Date(iso).getTime();
  const m = Math.floor(diff / 60000);
  if (m < 1)  return "just now";
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  return `${Math.floor(h / 24)}d ago`;
};

const renderMarkdown = (text) => {
  if (!text) return "";
  return text
    .replace(/\*\*(.+?)\*\*/g, `<strong style="color:${C.text}">$1</strong>`)
    .replace(/\*(.+?)\*/g, `<em>$1</em>`)
    .replace(/^### (.+)$/gm, `<div style="font-weight:600;font-size:13px;color:${C.text};margin:18px 0 8px">$1</div>`)
    .replace(/^## (.+)$/gm, `<div style="font-weight:700;font-size:14px;color:${C.text};margin:20px 0 10px">$1</div>`)
    .replace(/^\d+\. (.+)$/gm, `<div style="padding:5px 0 5px 16px;border-left:2px solid ${C.accentBorder};margin-bottom:5px;color:${C.textSub}">$1</div>`)
    .replace(/\n\n/g, `<div style="margin:10px 0"></div>`)
    .replace(/\n/g, `<br/>`);
};

function useApi() {
  const apiFetch = useCallback(async (path, opts = {}) => {
    const headers = { "Content-Type": "application/json", ...opts.headers };
    const res = await fetch(BASE + path, { ...opts, headers });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    return data;
  }, []);

  const apiUpload = useCallback(async (path, formData) => {
    const res = await fetch(BASE + path, { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    return data;
  }, []);

  return { apiFetch, apiUpload };
}

// ─── Primitives ───────────────────────────────────────────────────
function Badge({ label, color, bg, border, small }) {
  return (
    <span style={{
      display: "inline-flex", alignItems: "center",
      fontFamily: mono, fontSize: small ? 10 : 11, fontWeight: 600,
      letterSpacing: "0.04em",
      padding: small ? "1px 7px" : "3px 9px",
      borderRadius: 4,
      background: bg || `${color}18`,
      color: color,
      border: `1px solid ${border || color + "44"}`,
      whiteSpace: "nowrap",
    }}>{label}</span>
  );
}

function Btn({ onClick, children, variant = "primary", disabled, small }) {
  const map = {
    primary: { bg: C.accent, color: "#fff", border: `1px solid ${C.accent}` },
    ghost:   { bg: "transparent", color: C.accent, border: `1px solid ${C.accentBorder}` },
    subtle:  { bg: C.surface, color: C.textSub, border: `1px solid ${C.border}` },
    purple:  { bg: C.purpleLight, color: C.purple, border: `1px solid ${C.purpleBorder}` },
  };
  const s = map[variant] || map.primary;
  return (
    <button onClick={onClick} disabled={disabled} style={{
      fontFamily: sans, fontSize: small ? 12 : 13, fontWeight: 600,
      padding: small ? "6px 14px" : "9px 18px", borderRadius: 7,
      cursor: disabled ? "not-allowed" : "pointer",
      opacity: disabled ? 0.45 : 1,
      background: s.bg, color: s.color, border: s.border,
      transition: "all 0.15s",
      boxShadow: variant === "primary" && !disabled ? "0 1px 3px rgba(79,110,247,0.25)" : "none",
      display: "inline-flex", alignItems: "center", gap: 6,
      whiteSpace: "nowrap",
    }}>{children}</button>
  );
}

function SectionHeader({ title, count, color }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
      <span style={{ fontFamily: sans, fontSize: 14, fontWeight: 700, color: C.text }}>{title}</span>
      {count !== undefined && (
        <span style={{
          fontFamily: mono, fontSize: 11, fontWeight: 600,
          background: color ? `${color}15` : C.surfaceHigh,
          color: color || C.textMuted,
          border: `1px solid ${color ? color + "30" : C.border}`,
          padding: "1px 8px", borderRadius: 20,
        }}>{count}</span>
      )}
    </div>
  );
}

function SeveritySummary({ summary: s }) {
  const bars = [
    { label: "Critical", value: s.critical_risks ?? 0, color: C.red },
    { label: "High",     value: s.high_risks     ?? 0, color: C.red },
    { label: "Medium",   value: s.medium_risks   ?? 0, color: C.yellow },
    { label: "Low",      value: s.low_risks      ?? 0, color: C.green },
  ];
  const max = Math.max(...bars.map(b => b.value), 1);

  return (
    <div style={{
      display: "grid",
      gridTemplateColumns: "1fr 1fr",
      gap: 14,
      marginBottom: 20,
    }}>
      <div style={{
        background: C.surface, border: `1px solid ${C.border}`,
        borderRadius: 10, padding: "18px 20px", boxShadow: C.shadow,
      }}>
        <div style={{
          fontFamily: sans, fontSize: 11, fontWeight: 600,
          color: C.textFaint, textTransform: "uppercase",
          letterSpacing: "0.06em", marginBottom: 14,
        }}>Combined passive review findings</div>
        {bars.map(({ label, value, color }) => (
          <div key={label} style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
            <span style={{ fontFamily: sans, fontSize: 12, color: C.textMuted, width: 52, flexShrink: 0 }}>
              {label}
            </span>
            <div style={{ flex: 1, height: 6, background: C.bg, borderRadius: 3, overflow: "hidden" }}>
              <div style={{
                height: "100%",
                width: `${Math.round((value / max) * 100)}%`,
                background: color,
                borderRadius: 3,
                transition: "width 0.5s cubic-bezier(0.4,0,0.2,1)",
                minWidth: value > 0 ? 6 : 0,
              }} />
            </div>
            <span style={{
              fontFamily: mono, fontSize: 12, fontWeight: 600,
              color: value > 0 ? color : C.textFaint,
              width: 16, textAlign: "right", flexShrink: 0,
            }}>{value}</span>
          </div>
        ))}
      </div>

      <div style={{
        background: C.surface, border: `1px solid ${C.border}`,
        borderRadius: 10, padding: "18px 20px", boxShadow: C.shadow,
        display: "grid", gridTemplateColumns: "1fr 1fr",
        gap: 12, alignContent: "start",
      }}>
        {[
          { label: "Endpoints parsed",   value: s.endpoints_reviewed ?? 0 },
          { label: "Mock responses",     value: s.responses_reviewed ?? 0 },
          { label: "Cookies audited",    value: s.cookies_reviewed ?? 0 },
          { label: "Header score",       value: s.header_checks_ran ? (s.header_security_score || "N/A") : "N/A" },
        ].map(({ label, value }) => (
          <div key={label} style={{
            background: C.surfaceHigh, border: `1px solid ${C.border}`,
            borderRadius: 8, padding: "10px 12px",
          }}>
            <div style={{ fontFamily: mono, fontSize: 20, fontWeight: 700, color: C.text, lineHeight: 1 }}>
              {value ?? "—"}
            </div>
            <div style={{ fontFamily: sans, fontSize: 11, color: C.textMuted, marginTop: 5 }}>
              {label}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Streaming Progress ───────────────────────────────────────────
function ScanProgress({ events }) {
  const started   = events.some(e => e.status === "scan_started");
  const completed = events.some(e => e.agent === "report" && e.status === "completed");
  const hasError  = events.some(e => e.agent === "error");
  const pct       = hasError ? 100 : completed ? 100 : started ? 60 : 10;

  return (
    <div style={{
      background: C.surface, border: `1px solid ${C.border}`,
      borderRadius: 12, padding: "22px 24px", marginBottom: 20, boxShadow: C.shadow,
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
        <div style={{ fontFamily: sans, fontSize: 14, fontWeight: 700, color: C.text }}>
          {hasError ? "Review failed" : completed ? "Passive review complete" : "Running passive review pipeline…"}
        </div>
        <Badge label="Mock Fixture Mode" color={C.accent} bg={C.accentLight} border={C.accentBorder} small />
      </div>
      <div style={{ height: 4, background: C.bg, borderRadius: 4, overflow: "hidden", marginBottom: 12 }}>
        <div style={{
          height: "100%", width: `${pct}%`,
          background: hasError ? C.red : `linear-gradient(90deg, ${C.accent}, #7c9fff)`,
          borderRadius: 4,
          transition: "width 0.6s cubic-bezier(0.4,0,0.2,1)",
        }} />
      </div>
      <div style={{ fontFamily: sans, fontSize: 12, color: C.textMuted }}>
        {hasError
          ? "An error occurred while executing the defensive workflow."
          : completed
          ? "Report ready."
          : "Parsing OpenAPI spec and inspecting saved response headers and cookies…"}
      </div>
    </div>
  );
}

// ─── History Sidebar ──────────────────────────────────────────────
function HistorySidebar({ apiFetch, onSelect, activeId, collapsed, onToggle }) {
  const [scans,   setScans]   = useState([]);
  const [loading, setLoading] = useState(false);
  const [search,  setSearch]  = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    try { setScans(await apiFetch("/api/scans")); }
    catch { }
    finally { setLoading(false); }
  }, [apiFetch]);

  useEffect(() => { refresh(); }, [refresh]);

  const handleDelete = async (e, id) => {
    e.stopPropagation();
    try {
      await apiFetch(`/api/scans/${id}`, { method: "DELETE" });
      setScans(s => s.filter(x => x.id !== id));
    } catch { }
  };

  const filtered = scans.filter(s =>
    !search || (s.api_title || s.name || "").toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div style={{
      width: collapsed ? 48 : 260, minWidth: collapsed ? 48 : 260,
      background: C.sidebar, borderRight: `1px solid ${C.border}`,
      display: "flex", flexDirection: "column", height: "100vh", overflow: "hidden",
      transition: "width 0.2s cubic-bezier(0.4,0,0.2,1), min-width 0.2s cubic-bezier(0.4,0,0.2,1)",
    }}>
      <div style={{
        padding: collapsed ? "12px 0" : "16px 16px 12px",
        borderBottom: `1px solid ${C.border}`,
        display: "flex", flexDirection: "column",
        alignItems: collapsed ? "center" : "stretch",
      }}>
        <div style={{
          display: "flex", alignItems: "center",
          justifyContent: collapsed ? "center" : "space-between",
          marginBottom: collapsed ? 0 : 12,
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div style={{
              width: 28, height: 28, borderRadius: 8,
              background: C.accentLight, border: `1px solid ${C.accentBorder}`,
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 14, color: C.accent, flexShrink: 0, cursor: "pointer",
            }} onClick={onToggle}>◈</div>
            {!collapsed && (
              <span style={{ fontFamily: sans, fontSize: 14, fontWeight: 700, color: C.text }}>
                {APP_NAME}
              </span>
            )}
          </div>
          {!collapsed && (
            <div style={{ display: "flex", gap: 4 }}>
              <button onClick={refresh} title="Refresh history" style={{
                fontFamily: mono, fontSize: 14, color: C.textMuted,
                background: "none", border: "none", cursor: "pointer",
                padding: "2px 4px", borderRadius: 4,
              }}>↻</button>
              <button onClick={onToggle} title="Collapse sidebar" style={{
                fontFamily: mono, fontSize: 14, color: C.textMuted,
                background: "none", border: "none", cursor: "pointer",
                padding: "2px 4px", borderRadius: 4,
              }}>←</button>
            </div>
          )}
        </div>
        {!collapsed && (
          <input value={search} onChange={e => setSearch(e.target.value)}
            placeholder="Filter reviews…"
            style={{
              fontFamily: sans, fontSize: 12, background: C.sidebarBg,
              color: C.text, border: `1px solid ${C.border}`, borderRadius: 7,
              padding: "7px 10px", width: "100%", outline: "none",
              boxSizing: "border-box",
            }} />
        )}
      </div>

      {!collapsed && (
        <div style={{ padding: "6px 10px", borderBottom: `1px solid ${C.border}` }}>
          <span style={{
            fontFamily: sans, fontSize: 11, color: C.textFaint,
            textTransform: "uppercase", letterSpacing: "0.06em", fontWeight: 600,
          }}>
            Review history {scans.length > 0 && `· ${scans.length}`}
          </span>
        </div>
      )}

      <div style={{ flex: 1, overflowY: "auto", display: collapsed ? "none" : "block" }}>
        {filtered.length === 0 && !loading && (
          <div style={{
            padding: "32px 16px", textAlign: "center",
            fontFamily: sans, fontSize: 13, color: C.textFaint,
          }}>
            {search ? "No matches found" : "No reviews yet"}
          </div>
        )}
        {filtered.map(s => {
          const isActive = s.id === activeId;
          return (
            <div key={s.id} onClick={() => onSelect(s)} style={{
              padding: "10px 14px", cursor: "pointer",
              background: isActive ? C.accentLight : "transparent",
              borderLeft: `2px solid ${isActive ? C.accent : "transparent"}`,
              borderBottom: `1px solid ${C.border}18`,
              transition: "background 0.12s",
            }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                <div style={{
                  fontFamily: sans, fontSize: 13, fontWeight: 500,
                  color: isActive ? C.accent : C.text,
                  marginBottom: 3, wordBreak: "break-all", flex: 1,
                }}>
                  {s.api_title || s.name}
                </div>
                <button onClick={e => handleDelete(e, s.id)} title="Delete review" style={{
                  background: "none", border: "none", color: C.textFaint,
                  cursor: "pointer", fontSize: 16, lineHeight: 1,
                  marginLeft: 6, flexShrink: 0, padding: "0 2px",
                }}>×</button>
              </div>
              <div style={{ fontFamily: sans, fontSize: 11, color: C.textFaint, marginBottom: 6 }}>
                {s.endpoint_count} endpoints · {timeAgo(s.created_at)}
              </div>
              <Badge
                label={s.status}
                color={s.status === "completed" ? C.green : C.yellow}
                bg={s.status === "completed" ? C.greenLight : C.yellowLight}
                border={s.status === "completed" ? C.greenBorder : C.yellowBorder}
                small
              />
            </div>
          );
        })}
      </div>

      {!collapsed && (
        <div style={{ padding: "10px 14px", borderTop: `1px solid ${C.border}`, background: C.sidebarBg }}>
          <div style={{ fontFamily: mono, fontSize: 10, color: C.textFaint }}>
            {BASE.replace(/https?:\/\//, "")}
          </div>
        </div>
      )}
    </div>
  );
}

// ─── OpenAPI Findings Table ───────────────────────────────────────
function SecurityTable({ findings = [] }) {
  const [exp, setExp] = useState(null);
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [sortBy, setSortBy] = useState("severity");

  if (!findings.length) return (
    <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "20px 0", fontFamily: sans, fontSize: 14, color: C.green }}>
      <span style={{ fontSize: 18 }}>✓</span> No OpenAPI design issues flagged.
    </div>
  );

  const sevOrder = { CRITICAL: 4, HIGH: 3, MEDIUM: 2, LOW: 1 };
  const filtered = findings
    .filter(f => severityFilter === "ALL" || f.severity === severityFilter)
    .sort((a, b) =>
      sortBy === "severity"
        ? (sevOrder[b.severity] || 0) - (sevOrder[a.severity] || 0)
        : a.endpoint.localeCompare(b.endpoint)
    );

  const FilterBtn = ({ label, active, onClick, activeColor }) => (
    <button onClick={onClick} style={{
      fontFamily: sans, fontSize: 12, fontWeight: 500, padding: "4px 12px", borderRadius: 6,
      border: `1px solid ${active ? (activeColor || C.accent) : C.border}`,
      background: active ? (activeColor ? `${activeColor}12` : C.accentLight) : C.surface,
      color: active ? (activeColor || C.accent) : C.textMuted,
      cursor: "pointer",
    }}>{label}</button>
  );

  return (
    <div>
      <div style={{
        display: "flex", gap: 6, marginBottom: 16, flexWrap: "wrap", alignItems: "center",
        padding: "10px 14px", background: C.surfaceHigh,
        border: `1px solid ${C.border}`, borderRadius: 8,
      }}>
        <span style={{ fontFamily: sans, fontSize: 11, color: C.textFaint, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em", marginRight: 4 }}>Severity</span>
        {["ALL", "MEDIUM", "LOW"].map(s => (
          <FilterBtn key={s} label={s} active={severityFilter === s} onClick={() => setSeverityFilter(s)}
            activeColor={s === "MEDIUM" ? C.yellow : s === "LOW" ? C.green : undefined} />
        ))}
        <div style={{ width: 1, height: 20, background: C.border, margin: "0 4px" }} />
        <span style={{ fontFamily: sans, fontSize: 11, color: C.textFaint, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em", marginRight: 4 }}>Sort</span>
        <FilterBtn label="Severity" active={sortBy === "severity"} onClick={() => setSortBy("severity")} />
        <FilterBtn label="Endpoint" active={sortBy === "endpoint"} onClick={() => setSortBy("endpoint")} />
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {filtered.map((f, i) => {
          const vulnName = f.vulnerability || f.risk_type || "Design Observation";
          const isOpen = exp === i;
          return (
            <div key={i} style={{
              border: `1px solid ${isOpen ? C.accentBorder : C.border}`,
              borderRadius: 8, background: C.surface, overflow: "hidden",
            }}>
              <div onClick={() => setExp(isOpen ? null : i)} style={{
                display: "grid", gridTemplateColumns: "1fr 2fr auto auto 32px",
                gap: 12, alignItems: "center", padding: "12px 16px", cursor: "pointer",
                background: isOpen ? C.accentLight : "transparent",
              }}>
                <div style={{ fontFamily: mono, fontSize: 12, color: C.accent, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {f.endpoint}
                </div>
                <div style={{ fontFamily: sans, fontSize: 13, color: C.textSub, fontWeight: 500 }}>
                  {vulnName}
                </div>
                <Badge label={f.severity} color={sevColor(f.severity)} bg={sevBg(f.severity)} border={sevBorder(f.severity)} small />
                <span style={{ fontFamily: sans, fontSize: 11, color: C.textFaint }}>○ Spec Review</span>
                <div style={{ color: C.textFaint, fontSize: 12, textAlign: "center" }}>{isOpen ? "▲" : "▼"}</div>
              </div>
              {isOpen && (
                <div style={{ padding: "16px 20px", borderTop: `1px solid ${C.border}`, background: C.surfaceHigh }}>
                  <p style={{ fontFamily: sans, fontSize: 13, color: C.textSub, lineHeight: 1.7, margin: "0 0 12px" }}>
                    {f.description}
                  </p>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    {f.owasp_category && <Badge label={f.owasp_category} color={C.purple} bg={C.purpleLight} border={C.purpleBorder} small />}
                    {f.confidence && <Badge label={`Confidence: ${f.confidence}`} color={C.textMuted} small />}
                    {f.method && <Badge label={f.method} color={C.accent} bg={C.accentLight} border={C.accentBorder} small />}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ─── Passive Header & Cookie Review View ──────────────────────────
function HeaderAndCookieView({ headerReview, cookieReview }) {
  if (!headerReview && !cookieReview) {
    return <div style={{ fontFamily: sans, color: C.textMuted, fontSize: 13 }}>No header or cookie data available.</div>;
  }

  const hr = headerReview || {};
  const cr = cookieReview || {};
  const scoreNum = parseInt(hr.security_score, 10);
  const scoreColor = !hr.security_score || hr.security_score === "N/A"
    ? C.textFaint : scoreNum >= 5 ? C.green : scoreNum >= 3 ? C.yellow : C.red;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10, padding: "16px 20px", flex: 1, minWidth: 150, boxShadow: C.shadow }}>
          <div style={{ fontFamily: mono, fontSize: 30, fontWeight: 700, color: scoreColor, lineHeight: 1 }}>
            {hr.security_score || "N/A"}
          </div>
          <div style={{ fontFamily: sans, fontSize: 12, color: C.textMuted, marginTop: 6 }}>Header Security Score</div>
        </div>
        <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10, padding: "16px 20px", flex: 1, minWidth: 150, boxShadow: C.shadow }}>
          <div style={{ fontFamily: mono, fontSize: 30, fontWeight: 700, color: C.accent, lineHeight: 1 }}>
            {hr.responses_reviewed ?? 0}
          </div>
          <div style={{ fontFamily: sans, fontSize: 12, color: C.textMuted, marginTop: 6 }}>
            Mock Responses Reviewed {hr.avg_latency_ms ? `· ${hr.avg_latency_ms}ms avg` : ""}
          </div>
        </div>
        <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10, padding: "16px 20px", flex: 1, minWidth: 150, boxShadow: C.shadow }}>
          <div style={{ fontFamily: mono, fontSize: 30, fontWeight: 700, color: (cr.cookie_findings || []).length ? C.yellow : C.green, lineHeight: 1 }}>
            {cr.compliant_cookies ?? 0}/{cr.cookies_reviewed ?? 0}
          </div>
          <div style={{ fontFamily: sans, fontSize: 12, color: C.textMuted, marginTop: 6 }}>Compliant Cookies</div>
        </div>
      </div>

      {hr.security_headers && (
        <div>
          <SectionHeader title="Security Response Headers" />
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {hr.security_headers.present?.map(h => (
              <Badge key={h} label={`✓ ${h}`} color={C.green} bg={C.greenLight} border={C.greenBorder} small />
            ))}
            {hr.security_headers.missing?.map(h => (
              <Badge key={h} label={`✗ ${h}`} color={C.red} bg={C.redLight} border={C.redBorder} small />
            ))}
          </div>
        </div>
      )}

      {hr.header_findings?.length > 0 && (
        <div>
          <SectionHeader title="Header & CORS Observations" count={hr.header_findings.length} color={C.yellow} />
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {hr.header_findings.map((hf, i) => (
              <div key={i} style={{
                display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12,
                padding: "10px 14px", background: C.yellowLight,
                border: `1px solid ${C.yellowBorder}`, borderLeft: `3px solid ${hf.check === "cors" ? C.red : C.yellow}`,
                borderRadius: 8,
              }}>
                <span style={{ fontFamily: sans, fontSize: 13, color: C.textSub }}>{hf.issue}</span>
                <Badge label={hf.severity || "LOW"} color={sevColor(hf.severity)} bg={sevBg(hf.severity)} border={sevBorder(hf.severity)} small />
              </div>
            ))}
          </div>
        </div>
      )}

      <div>
        <SectionHeader title="Passive Set-Cookie Review" count={(cr.cookies || []).length} color={C.accent} />
        {!(cr.cookies || []).length ? (
          <div style={{ fontFamily: sans, fontSize: 13, color: C.textMuted }}>
            No Set-Cookie headers present in the saved response fixture.
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {cr.cookies.map((c, i) => (
              <div key={i} style={{
                background: C.surfaceHigh, border: `1px solid ${C.border}`,
                borderRadius: 8, padding: "12px 16px",
              }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8, flexWrap: "wrap", gap: 8 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span style={{ fontFamily: mono, fontSize: 13, fontWeight: 700, color: C.text }}>{c.cookie_name}</span>
                    <span style={{ fontFamily: mono, fontSize: 11, color: C.textFaint }}>{c.endpoint}</span>
                  </div>
                  <Badge
                    label={c.status === "compliant" ? "Compliant" : "Needs Hardening"}
                    color={c.status === "compliant" ? C.green : C.yellow}
                    bg={c.status === "compliant" ? C.greenLight : C.yellowLight}
                    border={c.status === "compliant" ? C.greenBorder : C.yellowBorder}
                    small
                  />
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <Badge label={`HttpOnly: ${c.http_only ? "Yes" : "No"}`} color={c.http_only ? C.green : C.red} bg={c.http_only ? C.greenLight : C.redLight} border={c.http_only ? C.greenBorder : C.redBorder} small />
                  <Badge label={`Secure: ${c.secure ? "Yes" : "No"}`} color={c.secure ? C.green : C.red} bg={c.secure ? C.greenLight : C.redLight} border={c.secure ? C.greenBorder : C.redBorder} small />
                  <Badge label={`SameSite: ${c.same_site}`} color={c.same_site !== "Missing" ? C.green : C.yellow} bg={c.same_site !== "Missing" ? C.greenLight : C.yellowLight} border={c.same_site !== "Missing" ? C.greenBorder : C.yellowBorder} small />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Mock Responses Inspector ─────────────────────────────────────
function MockResponsesView({ responses = [], metadata = {} }) {
  if (!responses.length) {
    return <div style={{ fontFamily: sans, color: C.textMuted, fontSize: 13 }}>No mock responses recorded.</div>;
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      {metadata.service && (
        <div style={{ fontFamily: sans, fontSize: 12, color: C.textMuted }}>
          Fixture source: <strong style={{ color: C.text }}>{metadata.service}</strong> ({metadata.fixture_id || "mock"})
        </div>
      )}
      {responses.map((r, i) => (
        <div key={i} style={{ border: `1px solid ${C.border}`, borderRadius: 8, overflow: "hidden", background: C.surface }}>
          <div style={{
            display: "flex", justifyContent: "space-between", alignItems: "center",
            padding: "10px 14px", background: C.surfaceHigh, borderBottom: `1px solid ${C.border}`,
          }}>
            <span style={{ fontFamily: mono, fontSize: 12, fontWeight: 700, color: C.accent }}>
              {r.method} {r.endpoint}
            </span>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <Badge label={`HTTP ${r.status_code}`} color={C.green} bg={C.greenLight} border={C.greenBorder} small />
              {r.latency_ms && <span style={{ fontFamily: mono, fontSize: 11, color: C.textFaint }}>{r.latency_ms}ms</span>}
            </div>
          </div>
          <div style={{ padding: "12px 14px", fontFamily: mono, fontSize: 11, color: C.textSub, overflowX: "auto" }}>
            <div style={{ color: C.textFaint, marginBottom: 4 }}>RESPONSE HEADERS</div>
            <pre style={{ margin: 0, whiteSpace: "pre-wrap" }}>{JSON.stringify(r.headers || {}, null, 2)}</pre>
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Planner View ─────────────────────────────────────────────────
function PlannerView({ plan }) {
  if (!plan || !Object.keys(plan).length) return (
    <div style={{ fontFamily: sans, color: C.textMuted, fontSize: 13, padding: "16px 0" }}>No planner assessment available.</div>
  );
  const riskColor = (l) => l === "CRITICAL" || l === "HIGH" ? C.red : l === "MEDIUM" ? C.yellow : C.green;
  const riskBg    = (l) => l === "CRITICAL" || l === "HIGH" ? C.redLight : l === "MEDIUM" ? C.yellowLight : C.greenLight;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <div style={{ background: C.accentLight, border: `1px solid ${C.accentBorder}`, borderRadius: 10, padding: "16px 18px" }}>
        <div style={{ fontFamily: sans, fontSize: 12, fontWeight: 700, color: C.accent, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 8 }}>Review Summary</div>
        <div style={{ fontFamily: sans, fontSize: 13, color: C.textSub, lineHeight: 1.7 }}>{plan.risk_summary}</div>
        {plan.auth_pattern_detected && (
          <div style={{ marginTop: 12 }}>
            <Badge label={`Auth: ${plan.auth_pattern_detected}`}
              color={plan.auth_pattern_detected === "none" ? C.red : C.green}
              bg={plan.auth_pattern_detected === "none" ? C.redLight : C.greenLight}
              border={plan.auth_pattern_detected === "none" ? C.redBorder : C.greenBorder} />
          </div>
        )}
      </div>

      {plan.high_risk_endpoints?.length > 0 && (
        <div>
          <SectionHeader title="Priority Endpoints for Review" count={plan.high_risk_endpoints.length} color={C.red} />
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {plan.high_risk_endpoints.map((ep, i) => (
              <div key={i} style={{ background: C.surface, border: `1px solid ${C.border}`, borderLeft: `3px solid ${riskColor(ep.risk_level)}`, borderRadius: 8, padding: "12px 16px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                  <span style={{ fontFamily: mono, fontSize: 12, color: C.accent, fontWeight: 600 }}>{ep.method} {ep.path}</span>
                  <Badge label={ep.risk_level} color={riskColor(ep.risk_level)} bg={riskBg(ep.risk_level)} border={`${riskColor(ep.risk_level)}40`} small />
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  {ep.risk_reasons?.map((r, ri) => (
                    <span key={ri} style={{ fontFamily: sans, fontSize: 11, color: C.textMuted, background: C.surfaceHigh, border: `1px solid ${C.border}`, borderRadius: 4, padding: "2px 8px" }}>{r}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {plan.business_logic_risks?.length > 0 && (
        <div>
          <SectionHeader title="Governance Notes" color={C.yellow} />
          {plan.business_logic_risks.map((r, i) => (
            <div key={i} style={{ fontFamily: sans, fontSize: 13, color: C.textSub, padding: "8px 14px", borderLeft: `3px solid ${C.yellowBorder}`, marginBottom: 6, lineHeight: 1.6, background: C.yellowLight, borderRadius: "0 6px 6px 0" }}>{r}</div>
          ))}
        </div>
      )}
    </div>
  );
}

// ─── Scan Header ──────────────────────────────────────────────────
function ScanHeader({ report }) {
  const plan = report.planner_assessment || {};
  const hr = report.header_review || {};
  const findings = report.security_findings || [];
  const hasMedium = findings.some(f => f.severity === "MEDIUM") || (hr.header_findings || []).some(h => h.severity === "MEDIUM");
  const badge = hasMedium
    ? { label: "Review Needed", color: C.yellow }
    : { label: "Hardened", color: C.green };

  return (
    <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10, padding: "16px 20px", marginBottom: 20, boxShadow: C.shadow, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
        <div style={{ width: 40, height: 40, borderRadius: 10, background: C.accentLight, border: `1px solid ${C.accentBorder}`, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 18, color: C.accent, flexShrink: 0 }}>◈</div>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 3 }}>
            <span style={{ fontFamily: sans, fontSize: 15, fontWeight: 700, color: C.text }}>{plan.title || "API Review Report"}</span>
            {plan.auth_pattern_detected && (
              <Badge label={`Auth: ${plan.auth_pattern_detected}`}
                color={plan.auth_pattern_detected === "none" ? C.red : C.green}
                bg={plan.auth_pattern_detected === "none" ? C.redLight : C.greenLight}
                border={plan.auth_pattern_detected === "none" ? C.redBorder : C.greenBorder} small />
            )}
          </div>
          <div style={{ display: "flex", gap: 14, alignItems: "center", fontFamily: sans, fontSize: 12, color: C.textFaint }}>
            <span>{report.summary?.endpoints_reviewed ?? 0} endpoints</span>
            <span>{report.summary?.responses_reviewed ?? 0} mock responses</span>
            <span>Header score: {report.summary?.header_security_score || "N/A"}</span>
          </div>
        </div>
      </div>
      <Badge label={badge.label} color={badge.color} bg={`${badge.color}12`} border={`${badge.color}30`} />
    </div>
  );
}

// ─── Report View ──────────────────────────────────────────────────
function ReportView({ report, onRescan, specId }) {
  const [tab, setTab] = useState("headers");
  const s = report.summary || {};

  const exportJSON = () => {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement("a");
    a.href = url; a.download = `sentinel-portfolio-report-${Date.now()}.json`; a.click();
    URL.revokeObjectURL(url);
  };

  const tabs = [
    { key: "headers",  label: "Headers & Cookies", count: (report.header_review?.header_findings?.length || 0) + (report.cookie_review?.cookie_findings?.length || 0) },
    { key: "security", label: "OpenAPI Findings",  count: s.total_security_findings },
    { key: "mock",     label: "Mock Responses",    count: s.responses_reviewed },
    { key: "planner",  label: "Planner" },
    { key: "recs",     label: "Recommendations",   count: report.recommendations?.length },
    { key: "llm",      label: "Summary" },
  ];

  return (
    <div>
      <ScanHeader report={report} />
      <SeveritySummary summary={s} />

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", background: C.accentLight, border: `1px solid ${C.accentBorder}`, borderRadius: 8, padding: "10px 16px", marginBottom: 16, fontFamily: sans, fontSize: 13 }}>
        <span style={{ color: C.accent, fontWeight: 500 }}>
          Passive review · {s.endpoints_reviewed ?? 0} OpenAPI endpoints · {s.responses_reviewed ?? 0} mock responses
        </span>
        <div style={{ display: "flex", gap: 8 }}>
          {specId && onRescan && <Btn onClick={onRescan} variant="ghost" small>↺ Re-run</Btn>}
          <Btn onClick={exportJSON} variant="subtle" small>↓ Export JSON</Btn>
        </div>
      </div>

      <div style={{ display: "flex", borderBottom: `1px solid ${C.border}`, overflowX: "auto" }}>
        {tabs.map(t => (
          <button key={t.key} onClick={() => setTab(t.key)} style={{
            fontFamily: sans, fontSize: 13, fontWeight: 600, padding: "10px 18px",
            cursor: "pointer", border: "none",
            borderBottom: tab === t.key ? `2px solid ${C.accent}` : "2px solid transparent",
            background: "transparent", color: tab === t.key ? C.accent : C.textMuted,
            whiteSpace: "nowrap", display: "flex", alignItems: "center", gap: 6,
          }}>
            {t.label}
            {t.count !== undefined && t.count > 0 && (
              <span style={{ fontFamily: mono, fontSize: 10, fontWeight: 700, background: tab === t.key ? C.accent : C.border, color: tab === t.key ? "#fff" : C.textMuted, padding: "1px 6px", borderRadius: 10 }}>{t.count}</span>
            )}
          </button>
        ))}
      </div>

      <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderTop: "none", borderRadius: "0 0 10px 10px", padding: "20px", minHeight: 200 }}>
        {tab === "headers"  && <HeaderAndCookieView headerReview={report.header_review} cookieReview={report.cookie_review} />}
        {tab === "security" && <SecurityTable findings={report.security_findings} />}
        {tab === "mock"     && <MockResponsesView responses={report.mock_responses} metadata={report.fixture_metadata} />}
        {tab === "planner"  && <PlannerView plan={report.planner_assessment} />}
        {tab === "recs" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {(report.recommendations || []).map((r, i) => (
              <div key={i} style={{ display: "flex", gap: 12, padding: "12px 16px", background: C.yellowLight, border: `1px solid ${C.yellowBorder}`, borderLeft: `3px solid ${C.yellow}`, borderRadius: 8 }}>
                <span style={{ color: C.yellow, fontSize: 16, flexShrink: 0 }}>▲</span>
                <span style={{ fontFamily: sans, fontSize: 13, color: C.textSub, lineHeight: 1.6 }}>{r}</span>
              </div>
            ))}
          </div>
        )}
        {tab === "llm" && (
          <div style={{ fontFamily: sans, fontSize: 13, color: C.textSub, lineHeight: 1.8 }}
            dangerouslySetInnerHTML={{ __html: renderMarkdown(report.llm_analysis || "No summary generated.") }} />
        )}
      </div>
    </div>
  );
}

// ─── Main App ─────────────────────────────────────────────────────
export default function App() {
  const { apiFetch, apiUpload } = useApi();

  const [specId,       setSpecId]       = useState(null);
  const [report,       setReport]       = useState(null);
  const [activeScanId, setActiveScanId] = useState(null);
  const [loading,      setLoading]      = useState(false);
  const [streaming,    setStreaming]    = useState(false);
  const [streamEvents, setStreamEvents] = useState([]);
  const [error,        setError]        = useState("");
  const [sidebarKey,   setSidebarKey]   = useState(0);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [showPaste,    setShowPaste]    = useState(false);
  const [specName,     setSpecName]     = useState("Custom OpenAPI Spec");
  const [specText,     setSpecText]     = useState("");

  const runScanStream = async (id) => {
    const targetId = id || specId;
    if (!targetId) return;
    setStreaming(true); setStreamEvents([]); setReport(null); setError("");

    try {
      const response = await fetch(`${BASE}/api/run/${targetId}/stream`, { method: "POST" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const reader  = response.body.getReader();
      const decoder = new TextDecoder();
      const events  = [];

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const text  = decoder.decode(value, { stream: true });
        const lines = text.split("\n").filter(l => l.startsWith("data: "));
        for (const line of lines) {
          const raw = line.slice(6).trim();
          if (raw === "[DONE]") break;
          try {
            const ev = JSON.parse(raw);
            events.push(ev);
            setStreamEvents([...events]);
            if (ev.agent === "report" && ev.status === "completed") {
              setReport(ev.data.report);
              setActiveScanId(targetId);
              setSidebarKey(k => k + 1);
            }
            if (ev.agent === "error") setError(ev.data?.message || "Review failed");
          } catch { }
        }
      }
    } catch (e) {
      setError(e.message || "Review failed");
    } finally {
      setStreaming(false); setStreamEvents([]);
    }
  };

  const runDemoPreset = async (presetId) => {
    setLoading(true); setError(""); setReport(null);
    try {
      const data = await apiFetch("/api/demo/run", {
        method: "POST",
        body: JSON.stringify({ preset_id: presetId }),
      });
      setSpecId(data.spec_id);
      setActiveScanId(data.spec_id);
      setReport(data.result);
      setSidebarKey(k => k + 1);
    } catch (e) {
      setError(e.message || "Failed to run mock demo");
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true); setError(""); setReport(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const data = await apiUpload("/api/specs/upload-file", form);
      setSpecId(data.id);
      setActiveScanId(data.id);
      await runScanStream(data.id);
    } catch (err) {
      setError(err.message || "Failed to upload spec file");
    } finally {
      setLoading(false);
      e.target.value = "";
    }
  };

  const handlePasteUpload = async () => {
    setLoading(true); setError(""); setReport(null);
    try {
      const parsedJson = JSON.parse(specText);
      const data = await apiFetch("/api/specs/upload", {
        method: "POST",
        body: JSON.stringify({ name: specName || "Custom Spec", spec: parsedJson }),
      });
      setSpecId(data.id);
      setActiveScanId(data.id);
      setShowPaste(false);
      await runScanStream(data.id);
    } catch (err) {
      setError(err.message || "Invalid JSON OpenAPI specification");
    } finally {
      setLoading(false);
    }
  };

  const loadHistoryScan = async (scan) => {
    setError(""); setActiveScanId(scan.id);
    if (scan.status !== "completed") {
      setReport(null); setSpecId(scan.id); return;
    }
    try {
      const rep = await apiFetch(`/api/scans/${scan.id}/report`);
      setReport(rep); setSpecId(scan.id);
    } catch (e) { setError(e.message); }
  };

  return (
    <div style={{ display: "flex", height: "100vh", background: C.bg, fontFamily: sans, color: C.text, overflow: "hidden" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600;700&display=swap');
        * { box-sizing: border-box; margin: 0; padding: 0; }
        button:hover { opacity: 0.9; }
      `}</style>

      <HistorySidebar
        key={sidebarKey}
        apiFetch={apiFetch}
        onSelect={loadHistoryScan}
        activeId={activeScanId}
        collapsed={sidebarCollapsed}
        onToggle={() => setSidebarCollapsed(c => !c)}
      />

      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <div style={{
          height: 54, background: C.surface, borderBottom: `1px solid ${C.border}`,
          display: "flex", alignItems: "center", padding: "0 24px",
          flexShrink: 0, justifyContent: "space-between",
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span style={{ fontFamily: sans, fontSize: 15, fontWeight: 700, color: C.text }}>
              API Sentinel — Passive Review Dashboard
            </span>
            <Badge label="Portfolio Demo" color={C.accent} bg={C.accentLight} border={C.accentBorder} small />
          </div>
          <Badge label="Mock Response Mode" color={C.green} bg={C.greenLight} border={C.greenBorder} small />
        </div>

        <div style={{ flex: 1, overflowY: "auto", padding: "24px 28px" }}>
          {error && (
            <div style={{ background: C.redLight, border: `1px solid ${C.redBorder}`, borderRadius: 8, padding: "10px 16px", fontFamily: sans, fontSize: 13, color: C.red, marginBottom: 18 }}>
              ✕ {error}
            </div>
          )}

          <div style={{
            background: C.surface, border: `1px solid ${C.border}`,
            borderRadius: 12, padding: "20px 24px", marginBottom: 20, boxShadow: C.shadow,
          }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
              <div>
                <div style={{ fontFamily: sans, fontSize: 15, fontWeight: 700, color: C.text }}>
                  Defensive API Review Console
                </div>
                <div style={{ fontFamily: sans, fontSize: 12, color: C.textMuted, marginTop: 2 }}>
                  Run a passive OpenAPI, header, and cookie review using saved mock responses or upload an OpenAPI file.
                </div>
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                <Btn onClick={() => runDemoPreset("baseline")} disabled={loading || streaming}>
                  ▶ Baseline Mock Demo
                </Btn>
                <Btn onClick={() => runDemoPreset("hardened")} variant="purple" disabled={loading || streaming}>
                  ✓ Hardened Mock Demo
                </Btn>
                <label style={{
                  fontFamily: sans, fontSize: 13, fontWeight: 600,
                  padding: "9px 14px", borderRadius: 7, cursor: "pointer",
                  background: C.surfaceHigh, color: C.textSub, border: `1px solid ${C.border}`,
                }}>
                  ↑ Upload OpenAPI File
                  <input type="file" accept=".json,.yaml,.yml" onChange={handleFileUpload} style={{ display: "none" }} />
                </label>
                <Btn onClick={() => setShowPaste(s => !s)} variant="subtle">
                  {showPaste ? "Hide JSON Editor" : "{ } Paste OpenAPI JSON"}
                </Btn>
              </div>
            </div>

            {showPaste && (
              <div style={{ marginTop: 16, paddingTop: 16, borderTop: `1px solid ${C.border}` }}>
                <div style={{ display: "flex", gap: 10, marginBottom: 10 }}>
                  <input
                    value={specName}
                    onChange={e => setSpecName(e.target.value)}
                    placeholder="API Name"
                    style={{
                      fontFamily: sans, fontSize: 13, padding: "8px 12px",
                      border: `1px solid ${C.border}`, borderRadius: 7, flex: 1,
                    }}
                  />
                  <Btn onClick={handlePasteUpload} disabled={loading || streaming || !specText.trim()}>
                    Parse & Review
                  </Btn>
                </div>
                <textarea
                  value={specText}
                  onChange={e => setSpecText(e.target.value)}
                  rows={6}
                  placeholder='Paste OpenAPI JSON here, e.g. {"openapi":"3.0.3","info":{"title":"Sample","version":"1.0"},"paths":{...}}'
                  style={{
                    width: "100%", fontFamily: mono, fontSize: 12, padding: 12,
                    border: `1px solid ${C.border}`, borderRadius: 8, background: C.surfaceHigh,
                  }}
                />
              </div>
            )}
          </div>

          {streaming && <ScanProgress events={streamEvents} />}

          {report && !streaming && (
            <ReportView report={report} specId={specId} onRescan={() => runScanStream(specId)} />
          )}

          {!report && !streaming && (
            <div style={{ textAlign: "center", marginTop: 56, padding: "0 40px" }}>
              <div style={{ width: 64, height: 64, borderRadius: 16, background: C.accentLight, border: `1px solid ${C.accentBorder}`, display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 20px", fontSize: 28, color: C.accent }}>◈</div>
              <div style={{ fontFamily: sans, fontSize: 18, fontWeight: 700, color: C.text, marginBottom: 10 }}>
                Passive OpenAPI & Response Hygiene Review
              </div>
              <div style={{ fontFamily: sans, fontSize: 14, color: C.textMuted, maxWidth: 480, margin: "0 auto", lineHeight: 1.7 }}>
                Click <strong>Baseline Mock Demo</strong> or <strong>Hardened Mock Demo</strong> above to inspect OpenAPI design findings, security headers, and Set-Cookie attributes without sending live traffic.
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
