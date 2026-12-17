// 形式② 整屏（FullCover）：不透明底 #0E1116 + 暖金呼吸辉光 + 细网格（沿用 v1 的 Full 底），整屏期间默认隐藏字幕、保留标题。
// 版面：内容区 y 440–1270、x 80–1000；字号 ≥54，关键词 60–110。
import React from "react";
import { Easing } from "remotion";
import { Full, useS } from "../lib";
import { C, SANS, SERIF, Icon, IconDisc, StampBox, GOLD_INK, SHADOW } from "./ui";
import { hit, ramp, drawP, mix, LEAD } from "./motion";

const A: React.FC<{ style: React.CSSProperties; children?: React.ReactNode }> = ({ style, children }) => <div style={{ position: "absolute", ...style }}>{children}</div>;
const popIn = (v: number, from = 0.5) => ({ opacity: Math.min(1, v * 1.6), transform: `scale(${mix(from, 1, v)})` });
const fmt = (n: number) => Math.round(n).toLocaleString("en-US");

// ---------- 变体 1：图表（柱状对比，数据弹簧不过冲） ----------
export type Bar = { label: string; value: number; lo?: number; tLo?: number; t: number; tone: "gray" | "white"; prefix?: string };
export type ChartProps = { axis: string; max: number; bars: Bar[]; diff?: { text: string; t: number } };
export const Chart: React.FC<ChartProps> = (p) => {
  const { f, fps, s } = useS();
  const base = 1040, H = 440, W = 220, xs = [120, 520];
  return (<Full>
    <A style={{ left: 90, top: 470, fontSize: 56, fontWeight: 500, color: C.ink2, opacity: ramp(s, 0, 0.3) }}>{p.axis}</A>
    {[0, 1, 2, 3].map((i) => <A key={i} style={{ left: 120, top: base - (H / 4) * (i + 1), width: 840, height: 2, background: "rgba(247,247,247,.08)" }} />)}
    <A style={{ left: 120, top: base, width: 840, height: 4, background: "rgba(247,247,247,.6)", transform: `scaleX(${ramp(s, 0, 0.4, 0, 1, Easing.out(Easing.exp))})`, transformOrigin: "left" }} />
    {p.bars.map((b, i) => {
      const hasRange = b.lo != null;
      const g1 = hit(f, fps, hasRange ? b.tLo! : b.t, "data"); const g2 = hasRange ? hit(f, fps, b.t, "data") : 0;
      const vLo = hasRange ? b.lo! * g1 : 0; const vHi = hasRange ? mix(b.lo!, b.value, g2) : b.value * g1;
      const top = hasRange ? (g2 > 0 ? vHi : vLo) : vHi; const h = (top / p.max) * H;
      const x = xs[i];
      return (<React.Fragment key={i}>
        <A style={{ left: x, top: base - h, width: W, height: h, borderRadius: "14px 14px 0 0", background: b.tone === "gray" ? C.gray : "#F7F7F7", overflow: "hidden" }}>
          {hasRange && <A style={{ left: 0, right: 0, top: 0, height: Math.max(0, h - (b.lo! / p.max) * H), background: "rgba(14,17,22,.22)" }} />}
          {b.tone === "white" && <A style={{ left: 0, right: 0, top: 0, height: 10, background: C.gold }} />}
        </A>
        <A style={{ left: x - 300, width: W + 600, top: base + 22, textAlign: "center", fontSize: 60, fontWeight: 900, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap", opacity: ramp(s, (hasRange ? b.tLo! : b.t) - LEAD, 0.2) }}>
          {b.prefix ?? "$"}{hasRange ? <>{fmt(vLo)}{g2 > 0.02 && <>–{fmt(vHi)}</>}</> : fmt(vHi)}</A>
        <A style={{ left: x - 300, width: W + 600, top: base + 108, textAlign: "center", fontSize: 54, fontWeight: 500, color: C.ink2, opacity: ramp(s, (hasRange ? b.tLo! : b.t) - LEAD, 0.2) }}>{b.label}</A>
      </React.Fragment>);
    })}
    {p.diff && (() => {
      const hi = p.bars[0], lo = p.bars[1]; const y0 = base - (hi.value / p.max) * H, y1 = base - (lo.value / p.max) * H;
      const v = drawP(s, p.diff.t, 0.35); const tv = hit(f, fps, p.diff.t + 0.15, "slam");
      return (<>
        <svg width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0 }}>
          <line x1={360} y1={y0} x2={800} y2={y0} stroke={C.gold} strokeWidth={4} strokeDasharray="10 10" opacity={v} />
          <line x1={785} y1={y0 + 6} x2={785} y2={y0 + 6 + (y1 - y0 - 12) * v} stroke={C.gold} strokeWidth={6} strokeLinecap="round" />
        </svg>
        <A style={{ left: 480, width: 300, top: (y0 + y1) / 2 - 52, textAlign: "center", ...popIn(tv, 1.6) }}>
          <span style={{ display: "inline-block", padding: "6px 26px", borderRadius: 18, background: C.gold, color: GOLD_INK, fontSize: 72, fontWeight: 900, boxShadow: "0 0 40px rgba(255,210,90,.5)" }}>{p.diff.text}</span></A>
      </>);
    })()}
  </Full>);
};

// ---------- 变体 2：时间轴（一到两条泳道） ----------
const alignBox = (n: { x: number; align?: string }): React.CSSProperties => n.align === "start" ? { left: n.x - 40, width: 600, textAlign: "left" } : n.align === "end" ? { left: n.x + 40 - 600, width: 600, textAlign: "right" } : { left: n.x - 300, width: 600, textAlign: "center" };
export type TNode = { x: number; label: string; t: number; tone?: "gold" | "white" | "red"; ring?: number; up?: string; align?: "start" | "center" | "end"; upAlign?: "start" | "center" | "end" };
export type Lane = { title: string; gold?: boolean; t: number; nodes: TNode[] };
export type TimelineProps = { lanes: Lane[]; stamp?: { text: string; t: number; tone?: "red" | "gold" } };
export const Timeline: React.FC<TimelineProps> = (p) => {
  const { f, fps, s } = useS();
  return (<Full>
    {p.lanes.map((ln, li) => {
      const top = p.lanes.length === 1 ? 700 : 480 + li * 360;
      const ax = ramp(s, ln.t - LEAD, 0.5, 0, 1, Easing.out(Easing.exp));
      return (<A key={li} style={{ left: 70, top, width: 900, height: 320 }}>
        <A style={{ left: 0, top: 0, fontSize: 64, fontWeight: 900, color: ln.gold ? C.gold : C.ink, whiteSpace: "nowrap", opacity: ramp(s, ln.t - LEAD, 0.2), transform: `translateX(${(1 - ramp(s, ln.t - LEAD, 0.35, 0, 1, Easing.out(Easing.exp))) * -30}px)` }}>{ln.title}</A>
        <A style={{ left: 0, top: 150, width: 800, height: 8, borderRadius: 4, background: ln.gold ? "rgba(255,210,90,.55)" : "rgba(247,247,247,.45)", transform: `scaleX(${ax})`, transformOrigin: "left" }} />
        {ln.nodes.map((n, ni) => {
          const v = hit(f, fps, n.t, "pop"); const col = n.tone === "gold" ? C.gold : n.tone === "red" ? C.red : C.ink; const R = n.tone === "gold" ? 34 : 26;
          const ring = n.ring != null ? ramp(s, n.ring - LEAD, 0.6) : 0;
          return (<React.Fragment key={ni}>
            <A style={{ left: n.x - R, top: 154 - R, width: R * 2, height: R * 2, borderRadius: R, background: n.tone === "gold" ? C.gold : C.bg, border: n.tone === "gold" ? "none" : `8px solid ${col}`, boxSizing: "border-box",
              boxShadow: n.tone === "gold" ? "0 0 36px rgba(255,210,90,.6)" : "none", ...popIn(v, 0.2) }} />
            {ring > 0 && ring < 1 && <A style={{ left: n.x - 70, top: 84, width: 140, height: 140, borderRadius: 70, border: `6px solid ${C.red}`, opacity: 1 - ring, transform: `scale(${mix(0.4, 1.5, ring)})` }} />}
            {n.up && <A style={{ ...alignBox({ x: n.x, align: n.upAlign }), top: 56, fontSize: 54, fontWeight: 900, color: col, whiteSpace: "nowrap", opacity: ramp(s, n.t - LEAD, 0.2) }}>{n.up}</A>}
            <A style={{ ...alignBox(n), top: 206, fontSize: n.tone ? 62 : 56, fontWeight: n.tone ? 900 : 500, color: n.tone ? col : C.ink2, whiteSpace: "nowrap", opacity: ramp(s, n.t - LEAD, 0.2), transform: `translateY(${(1 - Math.min(1, v)) * 14}px)` }}>{n.label}</A>
          </React.Fragment>);
        })}
      </A>);
    })}
    {p.stamp && (() => { const v = ramp(s, p.stamp.t - 0.1, 0.22, 0, 1, Easing.in(Easing.poly(4))); return (
      <A style={{ left: 0, width: 1080, top: 1150, display: "flex", justifyContent: "center", opacity: v, transform: `scale(${mix(2.2, 1, v)}) rotate(${mix(-18, -7, v)}deg)` }}><StampBox text={p.stamp.text} tone={p.stamp.tone ?? "red"} size={84} /></A>); })()}
  </Full>);
};

// ---------- 变体 3：关系图（节点 + 连线） ----------
export type RNode = { id: string; x: number; y: number; icon: string; label: string; t: number; gold?: boolean; side?: "right" };
export type REdge = { from: string; to: string; t: number; label?: string };
export type RelationProps = { kicker?: { text: string; t: number }; nodes: RNode[]; edges: REdge[]; badge?: { text: string; x: number; y: number; t: number } };
export const Relation: React.FC<RelationProps> = (p) => {
  const { f, fps, s } = useS(); const R = 80;
  const N = Object.fromEntries(p.nodes.map((n) => [n.id, n]));
  // 两个节点之间来回两条线（如「学校挑孩子 / 孩子也挑学校」）：各自往法线方向错开，标签放在各自一侧，不压线、不叠字（2026-11-21 关键帧发现）
  const rev = (e: REdge) => p.edges.some((o) => o.from === e.to && o.to === e.from);
  const geo = (e: REdge) => { const a = N[e.from], b = N[e.to]; const dx = b.x - a.x, dy = b.y - a.y, L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L;
    const off = rev(e) ? 34 : 0; return { a, b, ux, uy, nx: -uy, ny: ux, ox: -uy * off, oy: ux * off }; };
  return (<Full>
    {p.kicker && <A style={{ left: 0, width: 1080, top: 450, textAlign: "center", fontSize: 66, fontWeight: 900, letterSpacing: ".06em", opacity: ramp(s, p.kicker.t - LEAD, 0.2) }}>{p.kicker.text}</A>}
    <svg width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0 }}>
      {p.edges.map((e, i) => { const { a, b, ux, uy, ox, oy } = geo(e); const v = drawP(s, e.t, 0.4);
        const x1 = a.x + ux * (R + 14) + ox, y1 = a.y + uy * (R + 14) + oy, x2 = b.x - ux * (R + 24) + ox, y2 = b.y - uy * (R + 24) + oy;
        const ex = mix(x1, x2, v), ey = mix(y1, y2, v);
        return (<g key={i}>
          <line x1={x1} y1={y1} x2={ex} y2={ey} stroke="rgba(247,247,247,.7)" strokeWidth={8} strokeLinecap="round" />
          {v > 0.95 && <path d={`M${x2 - ux * 26 - uy * 18} ${y2 - uy * 26 + ux * 18} L${x2} ${y2} L${x2 - ux * 26 + uy * 18} ${y2 - uy * 26 - ux * 18}`} stroke="rgba(247,247,247,.7)" strokeWidth={8} fill="none" strokeLinecap="round" strokeLinejoin="round" />}
        </g>); })}
    </svg>
    {p.edges.filter((e) => e.label).map((e, i) => { const { a, b, nx, ny } = geo(e); const r = rev(e);
      const lx = r ? (a.x + b.x) / 2 + nx * 84 - 150 : (a.x + b.x) / 2 + 70, ly = r ? (a.y + b.y) / 2 + ny * 84 - 34 : (a.y + b.y) / 2 - 34; return (
      <A key={i} style={{ left: lx, top: ly, width: r ? 300 : undefined, textAlign: r ? "center" : undefined, fontSize: 56, fontWeight: 900, color: C.gold, whiteSpace: "nowrap", opacity: ramp(s, e.t - LEAD, 0.2) }}>{e.label}</A>); })}
    {p.nodes.map((n, i) => { const v = hit(f, fps, n.t, "pop"); return (
      <A key={i} style={{ left: n.x - R, top: n.y - R, width: R * 2, ...popIn(v, 0.4) }}>
        <IconDisc name={n.icon} size={R * 2} tone={n.gold ? "gold" : "white"} />
        <div style={{ position: "absolute", ...(n.side === "right" ? { left: R * 2 + 24, top: R - 38, textAlign: "left" } : { left: -150, width: R * 2 + 300, top: R * 2 + 12, textAlign: "center" }), fontSize: 58, fontWeight: 900, color: n.gold ? C.gold : C.ink, whiteSpace: "nowrap" }}>{n.label}</div>
      </A>); })}
    {p.badge && (() => { const v = ramp(s, p.badge.t - 0.1, 0.22, 0, 1, Easing.in(Easing.poly(4))); return (
      <A style={{ left: p.badge.x, top: p.badge.y, opacity: v, transform: `scale(${mix(2, 1, v)}) rotate(${mix(-16, -6, v)}deg)` }}><StampBox text={p.badge.text} tone="gold" size={76} /></A>); })()}
  </Full>);
};
