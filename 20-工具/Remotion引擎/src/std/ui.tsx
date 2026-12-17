// 三种形式共用的视觉零件：图标、贴纸、气泡、印章、手绘线
import React from "react";
import * as L from "lucide-react";
import { C, SANS, SERIF } from "../lib";

export { C, SANS, SERIF };
export const GOLD_INK = "#1b1606";
// 叠在人像上的字：白字 + 深描边 + 投影，保证在书架、衣服上都看得清
export const ON_IMG: React.CSSProperties = { color: C.ink, WebkitTextStroke: "4px rgba(10,12,16,.85)", paintOrder: "stroke fill", textShadow: "0 6px 18px rgba(0,0,0,.55)" } as any;
export const SHADOW = "0 14px 36px rgba(0,0,0,.45)";

export type IconName = keyof typeof L;
export const Icon: React.FC<{ name: string; size: number; color?: string; stroke?: number; style?: React.CSSProperties }> = ({ name, size, color = C.ink, stroke = 2, style }) => {
  const Cmp = (L as any)[name];
  return Cmp ? <Cmp size={size} color={color} strokeWidth={stroke} absoluteStrokeWidth={false} style={{ display: "block", ...style }} /> : null;
};

export type Tone = "gold" | "white" | "dark" | "gray" | "red";
export const toneStyle = (t: Tone): { bg: string; fg: string; border?: string } => ({
  gold: { bg: C.gold, fg: GOLD_INK },
  white: { bg: "#F7F7F7", fg: C.bg },
  dark: { bg: "rgba(14,17,22,.9)", fg: C.ink, border: "2px solid rgba(255,210,90,.75)" },
  gray: { bg: "#59606B", fg: C.ink },
  red: { bg: C.red, fg: "#fff" },
}[t]);

/** 贴纸：实心胶囊，字号 ≥60 */
export const StickerBox: React.FC<{ text: React.ReactNode; tone?: Tone; size?: number; icon?: string; serif?: boolean; style?: React.CSSProperties }> = ({ text, tone = "white", size = 64, icon, serif, style }) => {
  const t = toneStyle(tone);
  return (
    <div style={{ display: "inline-flex", alignItems: "center", gap: size * 0.22, height: size * 1.55, padding: `0 ${size * 0.5}px`, borderRadius: size * 0.78, background: t.bg, color: t.fg, border: t.border,
      fontFamily: serif ? SERIF : SANS, fontWeight: 900, fontSize: size, whiteSpace: "nowrap", boxShadow: SHADOW, lineHeight: 1, ...style }}>
      {icon && <Icon name={icon} size={size * 0.95} color={t.fg} stroke={2.6} />}
      <span style={{ transform: "translateY(-0.04em)" }}>{text}</span>
    </div>);
};

/** 圆形图标章 */
export const IconDisc: React.FC<{ name: string; size: number; tone?: Tone; style?: React.CSSProperties }> = ({ name, size, tone = "gold", style }) => {
  const t = toneStyle(tone);
  return (<div style={{ width: size, height: size, borderRadius: size / 2, background: t.bg, border: t.border, display: "flex", alignItems: "center", justifyContent: "center", boxShadow: tone === "gold" ? "0 0 40px rgba(255,210,90,.5), " + SHADOW : SHADOW, ...style }}>
    <Icon name={name} size={size * 0.56} color={t.fg} stroke={2.2} />
  </div>);
};

/** 印章 */
export const StampBox: React.FC<{ text: string; tone?: "red" | "gold"; size?: number; style?: React.CSSProperties }> = ({ text, tone = "red", size = 80, style }) => {
  const col = tone === "red" ? C.red : C.gold;
  return (<div style={{ display: "inline-block", padding: `${size * 0.12}px ${size * 0.4}px`, border: `${Math.round(size * 0.09)}px solid ${col}`, borderRadius: size * 0.2, color: col, fontFamily: SANS, fontWeight: 900, fontSize: size, whiteSpace: "nowrap", lineHeight: 1.1,
    background: "rgba(14,17,22,.55)", boxShadow: tone === "gold" ? "0 0 36px rgba(255,210,90,.45)" : "0 0 30px rgba(229,100,78,.35)", ...style }}>{text}</div>);
};

/** 手绘线：轻微抖动的路径（确定性，不随机） */
export const wobble = (pts: [number, number][], amp = 6) => {
  let d = `M${pts[0][0]} ${pts[0][1]}`;
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    const mx = (x0 + x1) / 2 + Math.sin(i * 2.3) * amp, my = (y0 + y1) / 2 + Math.cos(i * 1.7) * amp;
    d += ` Q${mx.toFixed(1)} ${my.toFixed(1)} ${x1} ${y1}`;
  }
  return d;
};
/** 手绘椭圆圈注：多画 1.15 圈，首尾不闭合 */
export const handEllipse = (cx: number, cy: number, rx: number, ry: number) => {
  const pts: [number, number][] = [];
  for (let i = 0; i <= 26; i++) {
    const a = -2.4 + (i / 26) * Math.PI * 2 * 1.12;
    const k = 1 + 0.05 * Math.sin(i * 1.9);
    pts.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]);
  }
  return wobble(pts, 3);
};
