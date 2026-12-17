// 形式③ 全透明（Callouts）：人像不处理，透明底 mov 叠在人身上/旁边。
// 版位：左侧书架列 x 70–430（y 440–1270）、头顶空带 y 440–560、胸前 y 1080–1270（x<900）。脸框 x 440–820、y 560–1060 不放东西。
// 字号 ≥60；贴纸实心不透明，靠颜色和投影在杂乱背景上站得住。
import React from "react";
import { AbsoluteFill, Easing } from "remotion";
import { useS } from "../lib";
import { C, SANS, SERIF, ON_IMG, Icon, IconDisc, StickerBox, StampBox, Tone, toneStyle, wobble, handEllipse, SHADOW, GOLD_INK } from "./ui";
import { hit, ramp, drawP, exitP, mix, LEAD } from "./motion";

export type CItem =
  | { k: "sticker"; x: number; y: number; t: number; text: string; tone?: Tone; size?: number; icon?: string; serif?: boolean; rot?: number; center?: boolean }
  | { k: "mark"; x: number; y: number; t: number; text: string; size?: number; gold?: boolean; serif?: boolean; center?: boolean }
  | { k: "disc"; x: number; y: number; t: number; icon: string; size?: number; tone?: Tone }
  | { k: "circle"; cx: number; cy: number; rx: number; ry: number; t: number; red?: boolean }
  | { k: "arrow"; pts: [number, number][]; t: number; red?: boolean; head?: boolean }
  | { k: "strike"; x: number; y: number; w: number; t: number }
  | { k: "avatar"; x: number; y: number; t: number; size?: number; tone?: Tone; icon?: string }
  | { k: "bubble"; x: number; y: number; t: number; lines: string[]; tone?: Tone; size?: number; tail?: "up" | "left" | "down"; center?: boolean }
  | { k: "stamp"; x: number; y: number; t: number; text: string; tone?: "red" | "gold"; size?: number; center?: boolean };

const GOLD = C.gold;

const Item: React.FC<{ it: CItem }> = ({ it }) => {
  const { f, fps, s } = useS();
  switch (it.k) {
    case "sticker": {
      const v = hit(f, fps, it.t, "pop");
      return <div style={{ position: "absolute", left: it.center ? it.x - 600 : it.x, width: it.center ? 1200 : undefined, top: it.y, display: "flex", justifyContent: it.center ? "center" : "flex-start",
        opacity: Math.min(1, v * 1.6), transform: `translateY(${(1 - v) * 26}px) scale(${mix(0.55, 1, v)}) rotate(${it.rot ?? -2}deg)`, transformOrigin: it.center ? "50% 50%" : "0% 50%" }}>
        <StickerBox text={it.text} tone={it.tone} size={it.size ?? 64} icon={it.icon} serif={it.serif} /></div>;
    }
    case "mark": {
      const v = hit(f, fps, it.t, "slam"); const sz = it.size ?? 140;
      return <div style={{ position: "absolute", left: it.center ? it.x - 600 : it.x, width: it.center ? 1200 : undefined, textAlign: it.center ? "center" : "left", top: it.y, fontFamily: it.serif ? SERIF : SANS, fontWeight: 900, fontSize: sz, lineHeight: 1, whiteSpace: "nowrap",
        ...ON_IMG, color: it.gold ? GOLD : C.ink, WebkitTextStroke: `${Math.round(sz / 22)}px rgba(10,12,16,.9)`, opacity: Math.min(1, v * 1.8), transform: `scale(${mix(1.5, 1, v)})`, transformOrigin: it.center ? "50% 50%" : "0% 50%" } as any}>{it.text}</div>;
    }
    case "disc": {
      const v = hit(f, fps, it.t, "pop");
      return <div style={{ position: "absolute", left: it.x, top: it.y, opacity: Math.min(1, v * 1.6), transform: `scale(${mix(0.4, 1, v)}) rotate(${(1 - v) * -20}deg)` }}><IconDisc name={it.icon} size={it.size ?? 130} tone={it.tone ?? "gold"} /></div>;
    }
    case "circle": {
      const v = drawP(s, it.t, 0.5);
      return <svg width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
        <path d={handEllipse(it.cx, it.cy, it.rx, it.ry)} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - v} stroke="rgba(10,12,16,.55)" strokeWidth={18} fill="none" strokeLinecap="round" transform="translate(3 5)" />
        <path d={handEllipse(it.cx, it.cy, it.rx, it.ry)} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - v} stroke={it.red ? C.red : GOLD} strokeWidth={11} fill="none" strokeLinecap="round" />
      </svg>;
    }
    case "arrow": {
      const v = drawP(s, it.t, 0.4); const d = wobble(it.pts, 8); const n = it.pts.length; const [x2, y2] = it.pts[n - 1], [x1, y1] = it.pts[n - 2];
      const a = Math.atan2(y2 - y1, x2 - x1); const hl = 40; const col = it.red ? C.red : GOLD;
      const head = `M${x2 - hl * Math.cos(a - 0.5)} ${y2 - hl * Math.sin(a - 0.5)} L${x2} ${y2} L${x2 - hl * Math.cos(a + 0.5)} ${y2 - hl * Math.sin(a + 0.5)}`;
      const hv = ramp(s, it.t + 0.02, 0.1);
      return <svg width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
        <g transform="translate(3 5)" opacity={0.55}><path d={d} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - v} stroke="#0a0c10" strokeWidth={17} fill="none" strokeLinecap="round" />{it.head !== false && <path d={head} stroke="#0a0c10" strokeWidth={17} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={hv} />}</g>
        <path d={d} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - v} stroke={col} strokeWidth={10} fill="none" strokeLinecap="round" />
        {it.head !== false && <path d={head} stroke={col} strokeWidth={10} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={hv} />}
      </svg>;
    }
    case "strike": {
      const v = drawP(s, it.t, 0.25);
      return <svg width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0 }}>
        <path d={wobble([[it.x, it.y + 14], [it.x + it.w * 0.5, it.y - 4], [it.x + it.w, it.y - 16]], 4)} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - v} stroke={C.red} strokeWidth={16} fill="none" strokeLinecap="round" />
      </svg>;
    }
    case "avatar": {
      const v = hit(f, fps, it.t, "pop"); const sz = it.size ?? 150; const t = toneStyle(it.tone ?? "white");
      return <div style={{ position: "absolute", left: it.x, top: it.y, width: sz, height: sz, borderRadius: sz / 2, background: t.bg, border: `6px solid ${it.tone === "gold" ? "#fff" : GOLD}`, overflow: "hidden", boxShadow: SHADOW,
        opacity: Math.min(1, v * 1.6), transform: `scale(${mix(0.4, 1, v)})` }}>
        <svg viewBox="0 0 100 100" width={sz - 12} height={sz - 12}><circle cx="50" cy="40" r="19" fill={t.fg} /><path d="M12 100 C14 70 30 62 50 62 C70 62 86 70 88 100 Z" fill={t.fg} /></svg>
      </div>;
    }
    case "bubble": {
      const v = hit(f, fps, it.t, "pop"); const sz = it.size ?? 64; const t = toneStyle(it.tone ?? "white");
      const tail = it.tail ?? "up";
      return <div style={{ position: "absolute", left: it.center ? it.x - 600 : it.x, width: it.center ? 1200 : undefined, top: it.y, display: "flex", justifyContent: it.center ? "center" : "flex-start",
        opacity: Math.min(1, v * 1.6), transform: `scale(${mix(0.4, 1, v)})`, transformOrigin: tail === "up" ? "20% 0%" : tail === "left" ? "0% 50%" : "50% 100%" }}>
        <div style={{ position: "relative", padding: `${sz * 0.32}px ${sz * 0.5}px`, borderRadius: sz * 0.55, background: t.bg, color: t.fg, fontFamily: SANS, fontWeight: 900, fontSize: sz, lineHeight: 1.18, whiteSpace: "nowrap", boxShadow: SHADOW, textAlign: "center" }}>
          {it.lines.map((l, i) => <div key={i}>{l}</div>)}
          <div style={{ position: "absolute", width: 0, height: 0, ...(tail === "up" ? { left: sz * 0.9, top: -sz * 0.42, borderLeft: `${sz * 0.3}px solid transparent`, borderRight: `${sz * 0.3}px solid transparent`, borderBottom: `${sz * 0.5}px solid ${t.bg}` }
            : tail === "left" ? { left: -sz * 0.42, top: "50%", marginTop: -sz * 0.3, borderTop: `${sz * 0.3}px solid transparent`, borderBottom: `${sz * 0.3}px solid transparent`, borderRight: `${sz * 0.5}px solid ${t.bg}` }
            : { left: "50%", marginLeft: -sz * 0.3, bottom: -sz * 0.42, borderLeft: `${sz * 0.3}px solid transparent`, borderRight: `${sz * 0.3}px solid transparent`, borderTop: `${sz * 0.5}px solid ${t.bg}` }) }} />
        </div></div>;
    }
    case "stamp": {
      const v = ramp(s, it.t - 0.1, 0.22, 0, 1, Easing.in(Easing.poly(4)));
      return <div style={{ position: "absolute", left: it.center ? it.x - 600 : it.x, width: it.center ? 1200 : undefined, top: it.y, display: "flex", justifyContent: it.center ? "center" : "flex-start",
        opacity: v, transform: `scale(${mix(2.2, 1, v)}) rotate(${mix(-18, -7, v)}deg)` }}><StampBox text={it.text} tone={it.tone ?? "red"} size={it.size ?? 84} /></div>;
    }
  }
};

export const Callouts: React.FC<{ items: CItem[] }> = ({ items }) => {
  const { s, D } = useS(); const e = exitP(s, D);
  return <AbsoluteFill style={{ fontFamily: SANS, opacity: 1 - e, transform: `translateY(${-24 * e}px)` }}>{items.map((it, i) => <Item key={i} it={it} />)}</AbsoluteFill>;
};
