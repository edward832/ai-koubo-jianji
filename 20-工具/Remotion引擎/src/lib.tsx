import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, continueRender, delayRender } from "remotion";

// ---------- 字体（思源黑体 / 思源宋体，本地文件） ----------
const fonts: [string, string, string][] = [
  ["SHS", "fonts/SourceHanSansCN-Heavy.otf", "900"],
  ["SHS", "fonts/SourceHanSansCN-Medium.otf", "500"],
  ["SHS", "fonts/SourceHanSansCN-Light.otf", "300"],
  ["SHSerif", "fonts/SourceHanSerifCN-Heavy.otf", "900"],
];
if (typeof document !== "undefined") {
  const h = delayRender("fonts");
  Promise.all(fonts.map(([fam, p, w]) => {
    const ff = new FontFace(fam, `url(${staticFile(p)})`, { weight: w });
    return ff.load().then((x) => (document as any).fonts.add(x));
  })).then(() => continueRender(h)).catch((e) => { console.error(e); continueRender(h); });
}

export const C = { bg: "#0E1116", bg2: "#161B23", ink: "#F7F7F7", ink2: "rgba(247,247,247,0.72)", ink3: "rgba(247,247,247,0.42)", gold: "#FFD25A", gray: "#59606B", red: "#E5644E" };
export const SANS = "SHS, sans-serif";
export const SERIF = "SHSerif, serif";

// ---------- 时间工具：一切都是当前帧的纯函数 ----------
export const useS = () => { const f = useCurrentFrame(); const { fps, durationInFrames } = useVideoConfig(); return { f, fps, s: f / fps, D: durationInFrames / fps }; };
// beats()/segDur() 按项目的点位表取卡点，放在项目自己的 legacyLib 里（引擎不认识具体项目）
export const ramp = (s: number, at: number, dur: number, from = 0, to = 1, ease: (t: number) => number = Easing.out(Easing.cubic)) =>
  interpolate(s, [at, at + dur], [from, to], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
// 弹簧：从 at 秒开始，0→1（可过冲）
export const sp = (f: number, fps: number, at: number, cfg: any = { damping: 12, stiffness: 140, mass: 0.7 }) =>
  spring({ frame: f - Math.round(at * fps), fps, config: cfg });
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const lerpColor = (a: string, b: string, t: number) => interpolateColorsSafe(a, b, t);
import { interpolateColors } from "remotion";
const interpolateColorsSafe = (a: string, b: string, t: number) => interpolateColors(Math.max(0, Math.min(1, t)), [0, 1], [a, b]);

// ---------- 整屏底：深色 + 暖金辉光 + 细网格；结尾内容收掉 ----------
export const Full: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { s, D } = useS();
  const glow = 0.4 + 0.6 * ramp(s, 0, 0.5) ;
  const breathe = 1 + 0.04 * Math.sin((s / D) * Math.PI * 2);
  const out = ramp(s, D - 0.3, 0.28, 1, 0, Easing.in(Easing.quad));
  return (
    <AbsoluteFill style={{ background: C.bg, fontFamily: SANS, color: C.ink, overflow: "hidden" }}>
      <AbsoluteFill style={{ opacity: glow, transform: `scale(${breathe})`, background: "radial-gradient(ellipse 64% 34% at 50% 45%, rgba(255,210,90,0.07) 0%, rgba(255,210,90,0.02) 55%, rgba(255,210,90,0) 100%)" }} />
      <div style={{ position: "absolute", left: 0, top: 420, width: 1080, height: 900, opacity: ramp(s, 0, 0.6),
        transform: `translateY(${-30 * (s / D)}px)`,
        backgroundImage: "linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px)",
        backgroundSize: "90px 90px", WebkitMaskImage: "radial-gradient(ellipse 70% 60% at 50% 50%, #000 30%, transparent 80%)" }} />
      <AbsoluteFill style={{ opacity: out }}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};

export const Abs: React.FC<{ style?: React.CSSProperties; children?: React.ReactNode }> = ({ style, children }) => (
  <div style={{ position: "absolute", ...style }}>{children}</div>
);
export const Chip: React.FC<{ gold?: boolean; style?: React.CSSProperties; children: React.ReactNode }> = ({ gold, style, children }) => (
  <div style={{ display: "inline-flex", alignItems: "center", height: 74, padding: "0 30px", borderRadius: 37, fontSize: 38, fontWeight: 500, whiteSpace: "nowrap",
    background: gold ? "rgba(255,210,90,0.14)" : "rgba(247,247,247,0.08)", border: `1.5px solid ${gold ? "rgba(255,210,90,0.7)" : "rgba(247,247,247,0.18)"}`,
    color: gold ? C.gold : C.ink, ...style }}>{children}</div>
);
export const School: React.FC<{ color?: string; style?: React.CSSProperties }> = ({ color = C.gold, style }) => (
  <svg viewBox="0 0 120 100" style={{ display: "block", color, ...style }}><path d="M60 6 L112 30 L8 30 Z" fill="currentColor" /><rect x="12" y="34" width="96" height="6" fill="currentColor" /><rect x="20" y="44" width="10" height="38" fill="currentColor" /><rect x="42" y="44" width="10" height="38" fill="currentColor" /><rect x="68" y="44" width="10" height="38" fill="currentColor" /><rect x="90" y="44" width="10" height="38" fill="currentColor" /><rect x="8" y="86" width="104" height="8" fill="currentColor" /></svg>
);
export const House: React.FC<{ style?: React.CSSProperties }> = ({ style }) => (
  <svg viewBox="0 0 120 110" style={{ display: "block", color: C.ink, ...style }}><path d="M60 8 L114 54 L100 54 L100 104 L20 104 L20 54 L6 54 Z" fill="currentColor" /><rect x="50" y="70" width="20" height="34" fill={C.bg} /></svg>
);
export const Kid: React.FC<{ style?: React.CSSProperties }> = ({ style }) => (
  <svg viewBox="0 0 120 110" style={{ display: "block", ...style }}><circle cx="60" cy="30" r="24" fill="currentColor" /><path d="M14 108 C14 70 36 60 60 60 C84 60 106 70 106 108 Z" fill="currentColor" /></svg>
);
// 入场小组合：透明度+位移
export const rise = (s: number, at: number, dy = 24, dur = 0.45) => ({ opacity: ramp(s, at, dur * 0.7), transform: `translateY(${(1 - ramp(s, at, dur, 0, 1, Easing.out(Easing.exp))) * dy}px)` });
export const popStyle = (f: number, fps: number, at: number, cfg?: any) => { const v = sp(f, fps, at, cfg); return { opacity: Math.min(1, v * 1.5), transform: `scale(${0.4 + 0.6 * v})` }; };
