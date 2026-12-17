// 形式① 模糊底（BlurStage）：动画期间 CapCut 特效轨给 A roll 蒙「模糊 30 + 压暗 35%」，主轨不动；本组件只出透明图形层。
// 版面：内容区 y 440–1270、x 70–1010（y>900 时 x<900 避开按钮列）。字号 ≥60，大字 130–200。
import React from "react";
import { AbsoluteFill, Easing } from "remotion";
import { useS } from "../lib";
import { C, SANS, SERIF, ON_IMG, Icon, IconDisc, StampBox, GOLD_INK, SHADOW } from "./ui";
import { hit, ramp, exitP, mix, LEAD } from "./motion";

const Layer: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { s, D } = useS(); const e = exitP(s, D);
  return <AbsoluteFill style={{ fontFamily: SANS, color: C.ink, opacity: 1 - e, transform: `translateY(${-24 * e}px)` }}>{children}</AbsoluteFill>;
};

const popIn = (v: number, from = 0.5) => ({ opacity: Math.min(1, v * 1.6), transform: `scale(${mix(from, 1, v)})` });

// ---------- 变体 1：大数字 ----------
export type BigNumberProps = {
  icon?: { name: string; t: number };
  kicker?: { text: string; t: number };
  chips?: { text: string; t: number }[];
  // 方式 A：数字滚动（不过冲）；方式 B：按拍点换字
  count?: { lo: number; hi?: number; tLo: number; tHi?: number; prefix?: string; suffix?: string };
  steps?: { text: string; t: number; blur?: number; dim?: number }[];
  unit?: { text: string; t: number };
  tag?: { text: string; t: number };
};
const fmt = (n: number) => Math.round(n).toLocaleString("en-US");
export const BigNumber: React.FC<BigNumberProps> = (p) => {
  const { f, fps, s } = useS();
  let big: React.ReactNode = null;
  if (p.count) {
    const c = p.count; const a = hit(f, fps, c.tLo, "data"); const b = c.hi != null ? hit(f, fps, c.tHi!, "data") : 0;
    const lo = c.lo * a, hi = c.hi != null ? mix(c.lo, c.hi, b) : 0;
    const v = hit(f, fps, c.tLo, "slam");
    big = (<div style={{ fontSize: c.hi != null ? 150 : 200, lineHeight: 1.02, textAlign: "center", fontWeight: 900, letterSpacing: "-0.01em", fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap", color: C.gold, textShadow: "0 0 40px rgba(255,210,90,.45), 0 8px 24px rgba(0,0,0,.5)", ...popIn(v, 0.7) }}>
      <div>{c.prefix}{fmt(lo)}</div>{c.hi != null && <div style={{ opacity: Math.min(1, b * 2) }}>–{fmt(hi)}{c.suffix}</div>}</div>);
  } else if (p.steps) {
    const cur = [...p.steps].reverse().find((x) => s >= x.t - LEAD) ?? null;
    if (cur) {
      const v = hit(f, fps, cur.t, "slam");
      big = (<div style={{ fontSize: 210, fontWeight: 900, whiteSpace: "nowrap", color: (cur.dim ?? 0) > 0.5 ? "#9AA0A8" : C.ink, filter: `blur(${(cur.blur ?? 0) * Math.min(1, v)}px)`, opacity: 1 - 0.35 * (cur.dim ?? 0), ...ON_IMG, WebkitTextStroke: "0px", ...popIn(v, 1.35) } as any}>{cur.text}</div>);
    }
  }
  return (<Layer>
    {p.chips && <div style={{ position: "absolute", left: 70, right: 70, top: 470, display: "flex", justifyContent: "center", gap: 24 }}>
      {p.chips.map((c, i) => { const v = hit(f, fps, c.t, "pop"); return (
        <div key={i} style={{ height: 96, padding: "0 34px", borderRadius: 48, background: "rgba(247,247,247,.14)", border: "2px solid rgba(247,247,247,.45)", fontSize: 62, fontWeight: 900, display: "flex", alignItems: "center", whiteSpace: "nowrap", boxShadow: SHADOW, ...popIn(v) }}>{c.text}</div>); })}
    </div>}
    {p.icon && (() => { const v = hit(f, fps, p.icon.t, "pop"); return <div style={{ position: "absolute", left: 465, top: 460, ...popIn(v) }}><IconDisc name={p.icon.name} size={150} /></div>; })()}
    {p.kicker && <div style={{ position: "absolute", left: 0, right: 0, top: p.icon ? 630 : 620, textAlign: "center", fontSize: 66, fontWeight: 500, color: "rgba(247,247,247,.9)", letterSpacing: ".06em", ...ON_IMG, WebkitTextStroke: "0px", opacity: ramp(s, p.kicker.t - LEAD, 0.2) } as any}>{p.kicker.text}</div>}
    <div style={{ position: "absolute", left: 0, width: 1000, top: p.icon ? 730 : 720, height: 340, display: "flex", alignItems: "center", justifyContent: "center" }}>{big}</div>
    {p.unit && <div style={{ position: "absolute", left: 0, right: 0, top: 1080, textAlign: "center", fontSize: 64, fontWeight: 500, color: "rgba(247,247,247,.9)", opacity: ramp(s, p.unit.t - LEAD, 0.2) }}>{p.unit.text}</div>}
    {p.tag && (() => { const v = hit(f, fps, p.tag.t, "pop"); return <div style={{ position: "absolute", left: 0, width: 960, top: 1165, display: "flex", justifyContent: "center", ...popIn(v) }}>
      <div style={{ height: 100, padding: "0 40px", borderRadius: 50, background: C.gold, color: GOLD_INK, fontSize: 64, fontWeight: 900, display: "flex", alignItems: "center", boxShadow: "0 0 36px rgba(255,210,90,.45)" }}>{p.tag.text}</div></div>; })()}
  </Layer>);
};

// ---------- 变体 2：图标三连 ----------
export type TrioItem = { icon: string; label: string; t: number; serif?: boolean };
export type IconTrioProps = { layout: "cols" | "rows"; items: TrioItem[]; kicker?: { text: string; t: number }; stamp?: { text: string; t: number } };
export const IconTrio: React.FC<IconTrioProps> = (p) => {
  const { f, fps, s } = useS();
  return (<Layer>
    {p.kicker && <div style={{ position: "absolute", left: 0, right: 0, top: 460, textAlign: "center", fontSize: 72, fontWeight: 900, letterSpacing: ".08em", ...ON_IMG, WebkitTextStroke: "0px", opacity: ramp(s, p.kicker.t - LEAD, 0.2) } as any}>{p.kicker.text}</div>}
    {p.layout === "cols" ? (
      <div style={{ position: "absolute", left: 70, width: 820, top: 600, display: "flex", justifyContent: "space-between" }}>
        {p.items.map((it, i) => { const v = hit(f, fps, it.t, "land"); return (
          <div key={i} style={{ width: 262, height: 400, borderRadius: 30, background: "rgba(14,17,22,.62)", border: "2px solid rgba(247,247,247,.28)", boxShadow: SHADOW, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 34,
            opacity: Math.min(1, v * 1.6), transform: `translateY(${(1 - v) * -70}px)` }}>
            <Icon name={it.icon} size={140} color={C.gold} stroke={1.8} />
            <div style={{ fontFamily: it.serif ? SERIF : SANS, fontSize: 60, fontWeight: 900, whiteSpace: "nowrap" }}>{it.label}</div>
          </div>); })}
      </div>) : (
      <div style={{ position: "absolute", left: 80, top: 600, display: "flex", flexDirection: "column", gap: 56 }}>
        {p.items.map((it, i) => { const v = hit(f, fps, it.t, "pop"); return (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 40, opacity: Math.min(1, v * 1.6), transform: `translateX(${(1 - v) * -60}px)` }}>
            <div style={{ transform: `scale(${mix(0.5, 1, v)})` }}><IconDisc name={it.icon} size={150} /></div>
            <div style={{ fontSize: 74, fontWeight: 900, whiteSpace: "nowrap", ...ON_IMG, WebkitTextStroke: "0px" } as any}>{it.label}</div>
          </div>); })}
      </div>)}
    {p.stamp && (() => { const v = ramp(s, p.stamp.t - 0.1, 0.22, 0, 1, Easing.in(Easing.poly(4))); return (
      <div style={{ position: "absolute", left: 0, width: 1080, top: 1060, display: "flex", justifyContent: "center", opacity: v, transform: `scale(${mix(2, 1, v)}) rotate(${mix(-16, -6, v)}deg)` }}>
        <StampBox text={p.stamp.text} tone="gold" size={92} /></div>); })()}
  </Layer>);
};

// ---------- 变体 3：前后对比 / 二选一 ----------
export type Side = { kicker?: string; icon?: string; big?: string; label: string; t: number };
export type CompareProps = { left: Side; right: Side; mid?: { text: string; t: number }; win?: { side: "left" | "right"; t: number } };
export const Compare: React.FC<CompareProps> = (p) => {
  const { f, fps, s } = useS();
  const col = (sd: Side, x: number, side: "left" | "right") => {
    const v = hit(f, fps, sd.t, "land");
    const w = p.win ? ramp(s, p.win.t - LEAD, 0.2) : 0;
    const isWin = p.win?.side === side; const lit = isWin ? w : 0; const dim = p.win && !isWin ? w : 0;
    const accent = isWin && w > 0.5 ? C.gold : C.ink;
    return (
      <div style={{ position: "absolute", left: x - 200, top: 470, width: 400, height: 640, borderRadius: 34, background: `rgba(14,17,22,${0.55 + 0.1 * lit})`,
        border: `${2 + 3 * lit}px solid ${lit > 0.5 ? "rgba(255,210,90,.9)" : "rgba(247,247,247,.28)"}`, boxShadow: lit > 0.5 ? "0 0 50px rgba(255,210,90,.35), " + SHADOW : SHADOW,
        display: "flex", flexDirection: "column", alignItems: "center", paddingTop: 44, gap: 30, opacity: Math.min(1, v * 1.6) * (1 - 0.45 * dim), transform: `translateY(${(1 - v) * 60}px) scale(${1 + 0.03 * lit})` }}>
        {sd.kicker && <div style={{ fontSize: 62, fontWeight: 500, color: "rgba(247,247,247,.85)", whiteSpace: "nowrap" }}>{sd.kicker}</div>}
        <div style={{ height: 300, display: "flex", alignItems: "center" }}>
          {sd.big ? <div style={{ fontSize: sd.big.length > 2 ? 130 : 200, fontWeight: 900, color: accent === C.gold ? C.gold : C.ink, whiteSpace: "nowrap", fontVariantNumeric: "tabular-nums" }}>{sd.big}</div>
            : <Icon name={sd.icon!} size={220} color={accent} stroke={1.7} />}
        </div>
        <div style={{ fontSize: 66, fontWeight: 900, whiteSpace: "nowrap", color: accent }}>{sd.label}</div>
      </div>);
  };
  return (<Layer>
    {col(p.left, 280, "left")}
    {col(p.right, 690, "right")}
    {p.mid && (() => { const v = hit(f, fps, p.mid.t, "slam"); return (
      <div style={{ position: "absolute", left: 485 - 150, width: 300, top: 1140, display: "flex", justifyContent: "center", ...popIn(v, 0.3) }}>
        <div style={{ height: 110, padding: "0 34px", borderRadius: 55, background: C.gold, color: GOLD_INK, fontSize: 66, fontWeight: 900, display: "flex", alignItems: "center", whiteSpace: "nowrap", boxShadow: "0 0 40px rgba(255,210,90,.55)" }}>{p.mid.text}</div></div>); })()}
  </Layer>);
};
