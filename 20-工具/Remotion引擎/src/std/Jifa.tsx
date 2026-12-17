// 技法库吸纳的 6 个模板
// 共同规矩：字随话出——每行在卡点词前 0.06 秒起，从模糊变清楚 0.3 秒；压暗类（聚光灯/底部引号/侧边编号）期间隐藏底部字幕（分镜 hideSub:true）。
// 都是「全透明」形式：只出图形层（ProRes 4444 带透明），人像主轨不动。
import React from "react";
import { AbsoluteFill, Easing, Img, staticFile, interpolate } from "remotion";
import { useS } from "../lib";
import { C, SANS, SERIF, GOLD_INK, SHADOW } from "./ui";
import { hit, ramp, exitP, mix, LEAD } from "./motion";

/** 字随话出：从模糊 14px、下移 18px 变清楚 */
const reveal = (s: number, t: number, dur = 0.3) => {
  const v = ramp(s, t - LEAD, dur);
  return { opacity: v, filter: `blur(${(1 - v) * 14}px)`, transform: `translateY(${(1 - v) * 18}px)` };
};
const Out: React.FC<{ cut?: boolean; children: React.ReactNode }> = ({ cut, children }) => {
  const { s, D } = useS(); const e = cut ? 0 : exitP(s, D);
  return <AbsoluteFill style={{ fontFamily: SANS, color: C.ink, opacity: 1 - e }}>{children}</AbsoluteFill>;
};
type Line = { text: string; t: number; gold?: boolean };

// ---------- J04 聚光灯：四周压暗只亮脸，左下大字逐句出（可累加） ----------
export type SpotlightProps = { cx?: number; cy?: number; r?: number; label?: { text: string; t: number }; lines: Line[]; y?: number; size?: number };
export const Spotlight: React.FC<SpotlightProps> = ({ cx = 610, cy = 760, r = 330, label, lines, y = 960, size = 88 }) => {
  const { s } = useS();
  const dark = ramp(s, 0, 0.2);
  return (<Out>
    <AbsoluteFill style={{ opacity: dark, background: `radial-gradient(circle ${r * 2.1}px at ${cx}px ${cy}px, rgba(0,0,0,0) 0, rgba(0,0,0,0) ${r * 0.55}px, rgba(0,0,0,.8) ${r * 1.15}px, rgba(0,0,0,.86) 100%)` }} />
    <div style={{ position: "absolute", left: 80, top: y, width: 860 }}>
      {label && <div style={{ fontSize: 60, fontWeight: 900, color: C.gold, marginBottom: 14, ...reveal(s, label.t) }}>{label.text}</div>}
      {lines.map((l, i) => <div key={i} style={{ fontSize: size, fontWeight: 900, lineHeight: 1.22, color: l.gold ? C.gold : C.ink, whiteSpace: "nowrap", ...reveal(s, l.t) }}>{l.text}</div>)}
    </div>
  </Out>);
};

// ---------- J05 底部引号逐行：引用别人的话；开引号先出、说完才出右引号；结尾硬切（接反驳推近） ----------
export type QuoteLowerProps = { lines: Line[]; tOpen?: number; tEnd: number; y?: number; size?: number; source?: { text: string; t: number } };
export const QuoteLower: React.FC<QuoteLowerProps> = ({ lines, tOpen, tEnd, y = 1060, size = 84, source }) => {
  const { s } = useS();
  const g = ramp(s, 0, 0.25);
  const qo = reveal(s, tOpen ?? (lines[0]?.t ?? 0) - 0.12, 0.2);
  const qc = reveal(s, tEnd, 0.2);
  const q: React.CSSProperties = { fontFamily: SERIF, color: C.gold, fontSize: size * 1.6, lineHeight: 0, position: "relative", top: size * 0.42 };
  return (<Out cut>
    <AbsoluteFill style={{ opacity: g, background: "linear-gradient(180deg, rgba(0,0,0,0) 48%, rgba(0,0,0,.55) 60%, rgba(0,0,0,.88) 76%)" }} />
    <div style={{ position: "absolute", left: 80, top: y, width: 820, fontFamily: SERIF, fontWeight: 900, fontSize: size, lineHeight: 1.36, color: C.ink, textShadow: "0 4px 16px rgba(0,0,0,.6)" }}>
      <span style={{ ...q, ...qo, display: "inline-block", marginRight: 12 }}>“</span>
      {lines.map((l, i) => <span key={i} style={{ display: i ? "block" : "inline", color: l.gold ? C.gold : C.ink, ...reveal(s, l.t) }}>{l.text}</span>)}
      <span style={{ ...q, ...qc, display: "inline-block", marginLeft: 10 }}>”</span>
      {source && <div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 44, color: "rgba(247,247,247,.72)", marginTop: 18, ...reveal(s, source.t) }}>—— {source.text}</div>}
    </div>
  </Out>);
};

// ---------- J02 招式名浮字：给一个概念起名，「」金字弹出，停 2–3 秒 ----------
export type NameFloatProps = { text: string; t: number; x?: number; y?: number; size?: number; sub?: { text: string; t: number } };
export const NameFloat: React.FC<NameFloatProps> = ({ text, t, x = 80, y = 470, size = 120, sub }) => {
  const { f, fps, s } = useS(); const v = hit(f, fps, t, "pop");
  return (<Out>
    <div style={{ position: "absolute", left: x, top: y, transformOrigin: "0% 50%", opacity: Math.min(1, v * 1.8), transform: `scale(${mix(0.55, 1, v)}) rotate(-3deg)` }}>
      <div style={{ fontWeight: 900, fontSize: size, lineHeight: 1, whiteSpace: "nowrap", color: C.gold, WebkitTextStroke: `${Math.round(size / 12)}px rgba(14,17,22,.92)`, paintOrder: "stroke fill", textShadow: "0 10px 28px rgba(0,0,0,.5)" } as any}>「{text}」</div>
      {sub && <div style={{ marginTop: 18, marginLeft: size * 0.45, fontWeight: 500, fontSize: 52, color: C.ink, WebkitTextStroke: "6px rgba(14,17,22,.85)", paintOrder: "stroke fill", ...reveal(s, sub.t) } as any}>{sub.text}</div>}
    </div>
  </Out>);
};

// ---------- J06 侧边编号（改造版）：我们机位人在正中，渐变从左边推入盖住书架，要点放左列；讲到下一点整块替换 ----------
export type SideItem = { no: string; head: string; body?: string; t: number };
export type SidePointsProps = { items: SideItem[]; kicker?: { text: string; t: number } };
export const SidePoints: React.FC<SidePointsProps> = ({ items, kicker }) => {
  const { s } = useS();
  const g = ramp(s, 0, 0.3);
  const cur = [...items].reverse().find((x) => s >= x.t - LEAD);
  return (<Out>
    <AbsoluteFill style={{ opacity: g, transform: `translateX(${(1 - g) * -80}px)`, background: "linear-gradient(90deg, rgba(6,8,11,.94) 0, rgba(6,8,11,.88) 30%, rgba(6,8,11,.55) 44%, rgba(6,8,11,0) 58%)" }} />
    {kicker && <div style={{ position: "absolute", left: 80, top: 470, fontSize: 60, fontWeight: 900, color: "rgba(247,247,247,.85)", ...reveal(s, kicker.t) }}>{kicker.text}</div>}
    {cur && (() => { const k = cur.t; return (
      <div key={cur.no} style={{ position: "absolute", left: 80, top: 600, width: 380 }}>
        <div style={{ fontSize: 200, fontWeight: 900, lineHeight: 1, color: C.gold, ...reveal(s, k, 0.25) }}>{cur.no}.</div>
        <div style={{ fontSize: 96, fontWeight: 900, lineHeight: 1.15, marginTop: 20, ...reveal(s, k + 0.15) }}>{cur.head}</div>
        {cur.body && <div style={{ fontSize: 62, fontWeight: 500, lineHeight: 1.35, marginTop: 18, whiteSpace: "pre-line", color: "rgba(247,247,247,.9)", ...reveal(s, k + 0.3) }}>{cur.body}</div>}
      </div>); })()}
  </Out>);
};

// ---------- J07 截图小卡：真实截图做成竖卡，3D 翻转进来，放左列不挡脸；下沿写出处 ----------
export type ShotCardProps = { img: string; t: number; source: string; x?: number; y?: number; w?: number; h?: number; focusY?: number };
export const ShotCard: React.FC<ShotCardProps> = ({ img, t, source, x = 70, y = 470, w = 350, h = 500, focusY = 0 }) => {
  const { f, fps, s, D } = useS(); const v = hit(f, fps, t, "land");
  const drift = interpolate(s, [t, D], [0, -14], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (<Out>
    <div style={{ position: "absolute", left: x, top: y, width: w, perspective: 1400 }}>
      <div style={{ transformOrigin: "0% 50%", transform: `rotateY(${mix(-88, 0, v)}deg) translateY(${drift}px)`, opacity: Math.min(1, v * 3), borderRadius: 22, overflow: "hidden", background: "#fff", boxShadow: SHADOW + ", 0 0 0 3px rgba(255,210,90,.85)" }}>
        <div style={{ width: w, height: h, overflow: "hidden" }}><Img src={staticFile(img)} style={{ width: w, display: "block", transform: `translateY(${-focusY * w}px)` }} /></div>
        <div style={{ background: C.gold, color: GOLD_INK, fontWeight: 900, fontSize: 34, padding: "12px 18px", whiteSpace: "nowrap" }}>{source}</div>
      </div>
    </div>
  </Out>);
};

// ---------- J09 章节常驻标签：5 分钟以上的片子用；整章挂着，色条从左擦入；遇到压暗类镜头（gaps）让开 ----------
export type ChapterTagProps = { text: string; t?: number; gaps?: [number, number][]; x?: number; y?: number };
export const ChapterTag: React.FC<ChapterTagProps> = ({ text, t = 0, gaps = [], x = 70, y = 1176 }) => {
  const { s, D } = useS();
  const wipe = ramp(s, t, 0.32, 0, 1, Easing.out(Easing.cubic));
  const txt = ramp(s, t + 0.18, 0.2);
  const end = ramp(s, D - 0.3, 0.28, 1, 0, Easing.in(Easing.cubic));
  const hide = gaps.reduce((m, [a, b]) => Math.max(m, Math.min(ramp(s, a - 0.15, 0.15), 1 - ramp(s, b, 0.2))), 0);
  return (<AbsoluteFill style={{ fontFamily: SANS, opacity: 1 - hide }}>
    <div style={{ position: "absolute", left: x, top: y, height: 92, display: "flex", alignItems: "center", padding: "0 30px", background: C.gold, borderRadius: 12, boxShadow: SHADOW,
      clipPath: `inset(0 ${(1 - wipe * end) * 100}% 0 0 round 12px)` }}>
      <span style={{ fontWeight: 900, fontSize: 56, color: GOLD_INK, whiteSpace: "nowrap", opacity: txt * end, lineHeight: 1 }}>{text}</span>
    </div>
  </AbsoluteFill>);
};

export const JIFA: Record<string, React.FC<any>> = { Spotlight, QuoteLower, NameFloat, SidePoints, ShotCard, ChapterTag };
