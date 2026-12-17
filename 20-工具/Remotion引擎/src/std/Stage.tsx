// 预览舞台：把 B-roll 图形层放进「真实人像 + 压暗 + 标题 + 字幕」里看效果。
// 正式出片时只渲染图形层（模糊底、全透明为透明底 mov；整屏为 mp4），人像模糊由 CapCut 特效轨实现，主轨不动。
import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { C, SANS } from "../lib";

export const SAFE = {
  title: { y0: 190, y1: 420 },
  sub: { y0: 1290 },
  buttons: { x0: 900, y0: 900, y1: 1860 },
  face: { x0: 440, x1: 820, y0: 560, y1: 1060 },
  content: { x0: 70, x1: 1010, y0: 440, y1: 1270 },
};

export type StageProps = {
  bg?: string;            // public 下的人像帧路径
  form: "blur" | "cover" | "clear";
  sub?: string;           // 该时刻字幕原文
  hideSub?: boolean;
  guides?: boolean;       // 叠加安全区示意（标准页用）
  children?: React.ReactNode;
};

import 标题 from "../project/标题.json"; // render.mjs 从项目.json 的「标题」写进来（预览用；正式标题在 CapCut 文字轨里）
const Title: React.FC = () => (
  <div style={{ position: "absolute", left: 77, top: 190, fontFamily: SANS, color: "#fff", textShadow: "3px 3px 3px rgba(0,0,0,.55)", lineHeight: 1 }}>
    <div style={{ fontWeight: 900, fontSize: 81, letterSpacing: "0.155em" }}>{(标题 as any).一级}</div>
    <div style={{ fontWeight: 300, fontSize: 76, letterSpacing: "0.144em", marginTop: 22 }}>{(标题 as any).二级}</div>
  </div>
);

const Sub: React.FC<{ text: string }> = ({ text }) => (
  <div style={{ position: "absolute", left: 0, right: 0, top: 1356 - 46, textAlign: "center", fontFamily: SANS, fontWeight: 900, fontSize: 69, color: C.ink,
    WebkitTextStroke: "3px rgba(0,0,0,.9)", paintOrder: "stroke fill", textShadow: "3px 3px 3px rgba(0,0,0,.55)" } as any}>{text}</div>
);

const Guides: React.FC<{ face: boolean }> = ({ face }) => {
  const band = (st: React.CSSProperties, label: string, color: string) => (
    <div style={{ position: "absolute", ...st, background: color, outline: `3px dashed ${color.replace(/0\.\d+\)/, "0.9)")}`, outlineOffset: -3 }}>
      <div style={{ position: "absolute", left: 14, top: 8, fontFamily: SANS, fontWeight: 500, fontSize: 30, color: "#fff", background: "rgba(0,0,0,.55)", padding: "2px 10px", borderRadius: 6 }}>{label}</div>
    </div>);
  return (<>
    {band({ left: 0, top: SAFE.title.y0, width: 1080, height: SAFE.title.y1 - SAFE.title.y0 }, "标题区 190–420 不放图形", "rgba(229,100,78,0.16)")}
    {band({ left: 0, top: SAFE.sub.y0, width: 1080, height: 1920 - SAFE.sub.y0 }, "字幕区 1290 以下不放图形", "rgba(90,150,255,0.16)")}
    {band({ left: SAFE.buttons.x0, top: SAFE.buttons.y0, width: 180, height: SAFE.buttons.y1 - SAFE.buttons.y0 }, "按钮列", "rgba(160,110,255,0.18)")}
    {face && <div style={{ position: "absolute", left: SAFE.face.x0, top: SAFE.face.y0, width: SAFE.face.x1 - SAFE.face.x0, height: SAFE.face.y1 - SAFE.face.y0, border: "4px dashed rgba(255,255,255,.75)", borderRadius: 40 }}>
      <div style={{ position: "absolute", left: 10, bottom: 8, fontFamily: SANS, fontWeight: 500, fontSize: 30, color: "#fff", background: "rgba(0,0,0,.55)", padding: "2px 10px", borderRadius: 6 }}>脸（默认露出）</div>
    </div>}
  </>);
};

export const Stage: React.FC<StageProps> = ({ bg, form, sub, hideSub, guides, children }) => (
  <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
    {bg && form !== "cover" && (
      <AbsoluteFill style={form === "blur" ? { filter: "blur(30px) brightness(0.62) saturate(0.9)", transform: "scale(1.08)" } : {}}>
        <Img src={staticFile(bg)} style={{ width: 1080, height: 1920 }} />
      </AbsoluteFill>
    )}
    <AbsoluteFill>{children}</AbsoluteFill>
    <AbsoluteFill><Img src={staticFile("project/压暗.png")} style={{ width: 1080, height: 1920 }} /></AbsoluteFill>
    <Title />
    {sub && !hideSub && <Sub text={sub} />}
    {guides && <Guides face={form === "clear"} />}
  </AbsoluteFill>
);
