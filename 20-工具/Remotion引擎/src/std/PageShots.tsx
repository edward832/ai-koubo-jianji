// 形式补充：截图 / 网页类镜头（学校官网、通知、录屏截图）。2026-11-21 试验路线 2.x 加入。
// 来源与许可：
//   - 页面相机的数学（以焦点为轴的平移/缩放/倾斜，CSS zoom 保清晰）改写自 video-shotcraft
//     assets/lib/PageCam.tsx（https://github.com/Vincentwei1021/video-shotcraft ，commit 075b548，Apache-2.0）。
//     改动：画幅改成竖屏窗口（窗口大小由形式决定）、坐标改用 1800 宽纹理像素、关键帧改成「卡点词时间」、去掉景深带。
//   - 「网页不许静态贴屏、要滚/巡/放大」「放大镜看细节」「截图歪叠入场」的做法参考 video-talkcraft 的规则和
//     evidence-scroll-tour / magnifier-detail / media-pop-in 卡（PolyForm Noncommercial，只借思路，没有复制代码）。
// 规矩（写在 10-地基/B-roll标准.json「截图类」）：只用于 整屏、模糊底；窗口在内容区里，模糊底时避开按钮列；
// 标注只用框和荧光，不画箭头、手势；纹理 1800 宽，缩放 ≤2 保证清晰；页面全程在动（慢滚或推拉），不静态贴屏。
import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, staticFile } from "remotion";
import { Full, useS } from "../lib";
import { C, SANS, SERIF, StickerBox, SHADOW } from "./ui";
import { hit, ramp, drawP, exitP, mix } from "./motion";

const TEX_W = 1800;
type Form = "整屏" | "模糊底" | "全透明";
// 窗口：整屏用满内容区；模糊底时 y>900 要让开按钮列，所以窗口右边收到 890
const WIN = (form: Form) => (form === "整屏" ? { x: 70, y: 470, w: 940, h: 760 } : { x: 70, y: 450, w: 820, h: 780 });

export type CamKey = { t: number; y: number; x?: number; zoom?: number; rotX?: number; rotY?: number; rotZ?: number };
const ease = Easing.bezier(0.33, 0, 0.15, 1);
// 关键帧之间缓动；关键帧前后各留 0.9 秒过渡（在卡点词处到位）
const camAt = (s: number, keys: CamKey[]) => {
  const k = keys.map((x) => ({ x: TEX_W / 2, zoom: 1, rotX: 0, rotY: 0, rotZ: 0, ...x }));
  let cur = k[0];
  for (let i = 1; i < k.length; i++) {
    const a = cur, b = k[i]; const dur = Math.min(0.9, Math.max(0.3, b.t - k[i - 1].t));
    const v = interpolate(s, [b.t - dur, b.t], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
    cur = { t: b.t, x: mix(a.x, b.x, v), y: mix(a.y, b.y, v), zoom: mix(a.zoom, b.zoom, v), rotX: mix(a.rotX, b.rotX, v), rotY: mix(a.rotY, b.rotY, v), rotZ: mix(a.rotZ, b.rotZ, v) };
  }
  return cur;
};

/** 页面视图：窗口里放一张长截图，相机看 (x,y)（纹理像素）居中 */
const PageView: React.FC<{ src: string; texH: number; w: number; h: number; cam: ReturnType<typeof camAt>; drift?: number; children?: React.ReactNode }> = ({ src, texH, w, h, cam, drift = 0, children }) => {
  const base = w / TEX_W; const zoom = cam.zoom * base;
  const cx = cam.x, cy = cam.y + drift;
  const has3D = cam.rotX !== 0 || cam.rotY !== 0 || cam.rotZ !== 0;
  return (
    <div style={{ position: "absolute", inset: 0, overflow: "hidden", perspective: has3D ? `${1600}px` : undefined, perspectiveOrigin: `${w / 2}px ${h / 2}px`, background: "#fff" }}>
      <div style={{ position: "absolute", width: TEX_W, height: texH, zoom,
        transform: `translate(${w / 2 / zoom - cx}px, ${h / 2 / zoom - cy}px)` + (has3D ? ` rotateY(${cam.rotY}deg) rotateX(${cam.rotX}deg) rotateZ(${cam.rotZ}deg)` : ""),
        transformOrigin: `${cx}px ${cy}px`, transformStyle: has3D ? "preserve-3d" : undefined } as any}>
        <Img src={staticFile(`截图/${src}`)} style={{ position: "absolute", width: TEX_W, height: texH }} />
        {children}
      </div>
    </div>);
};

/** 浏览器窗口外框：圆角、顶栏三个点（不写网址小字，学校名用下面的标签） */
const Browser: React.FC<{ box: { x: number; y: number; w: number; h: number }; v: number; children: React.ReactNode; tilt?: number }> = ({ box, v, children, tilt = 0 }) => (
  <div style={{ position: "absolute", left: box.x, top: box.y, width: box.w, height: box.h, borderRadius: 26, overflow: "hidden", background: "#1d232c",
    boxShadow: "0 30px 80px rgba(0,0,0,.55), 0 0 0 2px rgba(255,255,255,.08)", opacity: Math.min(1, v * 1.4),
    transform: `translateY(${mix(60, 0, v)}px) scale(${mix(0.94, 1, v)}) rotate(${tilt}deg)` }}>
    <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: 54, background: "#1d232c", display: "flex", alignItems: "center", gap: 14, paddingLeft: 26 }}>
      {["#E5644E", "#FFD25A", "#59606B"].map((c) => <div key={c} style={{ width: 16, height: 16, borderRadius: 8, background: c }} />)}
      <div style={{ marginLeft: 18, height: 26, width: box.w * 0.5, borderRadius: 13, background: "rgba(255,255,255,.08)" }} />
    </div>
    <div style={{ position: "absolute", left: 0, top: 54, width: box.w, height: box.h - 54 }}>{children}</div>
  </div>);

/** 页面上的标注框（纹理坐标），画出 + 荧光底；不画箭头 */
export type Mark = { t: number; x: number; y: number; w: number; h: number; tone?: "gold" | "white" };
const MarkBox: React.FC<{ m: Mark; s: number }> = ({ m, s }) => {
  const v = drawP(s, m.t, 0.4); const col = m.tone === "white" ? "#F7F7F7" : C.gold;
  const per = 2 * (m.w + m.h);
  return (<>
    <div style={{ position: "absolute", left: m.x, top: m.y, width: m.w, height: m.h, background: "rgba(255,210,90,.22)", opacity: v, mixBlendMode: "multiply" }} />
    <svg style={{ position: "absolute", left: m.x - 12, top: m.y - 12, overflow: "visible" }} width={m.w + 24} height={m.h + 24}>
      <rect x={6} y={6} width={m.w + 12} height={m.h + 12} rx={18} fill="none" stroke={col} strokeWidth={14} strokeDasharray={per + 200} strokeDashoffset={(per + 200) * (1 - v)} strokeLinecap="round" />
    </svg>
  </>);
};

/** 标签：窗口下方左对齐的学校名 / 要点（字号 ≥60） */
export type Label = { text: string; t: number; tone?: "gold" | "white" | "dark"; serif?: boolean; icon?: string };
const Labels: React.FC<{ items?: Label[]; y: number; x: number }> = ({ items, y, x }) => {
  const { f, fps } = useS();
  if (!items) return null;
  // 底边对齐在 y：标签多了往上折行（盖住窗口下沿），不往字幕区掉
  return (<div style={{ position: "absolute", left: x, bottom: 1920 - y, display: "flex", gap: 18, flexWrap: "wrap", alignContent: "flex-end", width: 820 }}>
    {items.map((l, i) => { const v = hit(f, fps, l.t, "pop"); return (
      <div key={i} style={{ opacity: Math.min(1, v * 1.6), transform: `scale(${mix(0.6, 1, v)})`, transformOrigin: "left center" }}>
        <StickerBox text={l.text} tone={l.tone ?? (i === 0 ? "gold" : "dark")} size={60} serif={l.serif} icon={l.icon} />
      </div>); })}
  </div>);
};

const Wrap: React.FC<{ form: Form; children: React.ReactNode }> = ({ form, children }) => {
  const { s, D } = useS(); const e = exitP(s, D);
  if (form === "整屏") return <Full>{children}</Full>;
  return <AbsoluteFill style={{ fontFamily: SANS, color: C.ink, opacity: 1 - e, transform: `translateY(${-24 * e}px)` }}>{children}</AbsoluteFill>;
};

// ---------- 镜头 1：长页慢滚（evidence-scroll-tour 思路）：窗口里页面一路往下滚，说到要点时框出来 ----------
export type PageScrollProps = { form: Form; src: string; texH: number; t0: number; keys: CamKey[]; marks?: Mark[]; labels?: Label[] };
export const PageScroll: React.FC<PageScrollProps> = (p) => {
  const { s, D, f, fps } = useS(); const box = WIN(p.form);
  const v = hit(f, fps, p.t0, "land");
  const cam = camAt(s, p.keys);
  const drift = 60 * (s / D);                      // 全程慢慢往下漂，不静态贴屏
  return (<Wrap form={p.form}>
    <Browser box={{ ...box, h: box.h - 110 }} v={v}>
      <PageView src={p.src} texH={p.texH} w={box.w} h={box.h - 110 - 54} cam={cam} drift={drift}>
        {p.marks?.map((m, i) => <MarkBox key={i} m={m} s={s} />)}
      </PageView>
    </Browser>
    <Labels items={p.labels} x={box.x} y={box.y + box.h} />
  </Wrap>);
};

// ---------- 镜头 2：2.5D 倾斜入场（PageCam 思路）：页面斜躺着滑进来，卡点词处摆正并推近 ----------
export type PageTiltProps = { form: Form; src: string; texH: number; t0: number; tFlat: number; from: { y: number; x?: number }; to: { y: number; x?: number; zoom?: number }; marks?: Mark[]; labels?: Label[] };
export const PageTilt: React.FC<PageTiltProps> = (p) => {
  const { s, D, f, fps } = useS(); const box = WIN(p.form);
  const v = hit(f, fps, p.t0, "land");
  const keys: CamKey[] = [
    { t: 0, y: p.from.y, x: p.from.x, zoom: 0.92, rotX: 32, rotZ: -9 },
    { t: p.tFlat, y: p.to.y, x: p.to.x, zoom: p.to.zoom ?? 1.25, rotX: 0, rotZ: 0 },
  ];
  const cam = camAt(s, keys);
  const drift = 40 * (s / D);
  return (<Wrap form={p.form}>
    <Browser box={{ ...box, h: box.h - 110 }} v={v}>
      <div style={{ position: "absolute", inset: 0, background: "#0E1116" }} />
      <PageView src={p.src} texH={p.texH} w={box.w} h={box.h - 110 - 54} cam={cam} drift={drift}>
        {p.marks?.map((m, i) => <MarkBox key={i} m={m} s={s} />)}
      </PageView>
    </Browser>
    <Labels items={p.labels} x={box.x} y={box.y + box.h} />
  </Wrap>);
};

// ---------- 镜头 3：放大镜看细节（magnifier-detail 思路）：页面全貌慢推，圆形放大镜依次停在要点上 ----------
export type Lens = { t: number; x: number; y: number; zoom?: number; text?: string };
export type PageLensProps = { form: Form; src: string; texH: number; t0: number; view: { y: number; zoom?: number }; lenses: Lens[]; labels?: Label[] };
export const PageLens: React.FC<PageLensProps> = (p) => {
  const { s, D, f, fps } = useS(); const box = WIN(p.form); const winH = box.h - 110 - 54;
  const v = hit(f, fps, p.t0, "land");
  const z0 = p.view.zoom ?? 1;
  const cam = { x: TEX_W / 2, y: p.view.y, zoom: z0 * mix(1, 1.06, s / D), rotX: 0, rotY: 0, rotZ: 0 };
  const scale = (box.w / TEX_W) * cam.zoom;
  const toWin = (x: number, y: number) => ({ X: box.w / 2 + (x - cam.x) * scale, Y: winH / 2 + (y - cam.y) * scale });
  // 当前放大镜位置：在两个要点之间滑过去
  const ls = p.lenses; let i = 0; while (i + 1 < ls.length && s >= ls[i + 1].t - 0.45) i++;
  const a = ls[Math.max(0, i - 1)], b = ls[i];
  const mv = i === 0 ? 1 : interpolate(s, [b.t - 0.45, b.t], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const lx = mix(a.x, b.x, mv), ly = mix(a.y, b.y, mv), lz = mix(a.zoom ?? 2, b.zoom ?? 2, mv);
  const lv = hit(f, fps, ls[0].t, "pop");
  const R = 170; const P = toWin(lx, ly);
  // 放大镜中心限制在窗口里
  const cxW = Math.max(R + 10, Math.min(box.w - R - 10, P.X)), cyW = Math.max(R + 10, Math.min(winH - R - 10, P.Y));
  const lensScale = (box.w / TEX_W) * lz;
  return (<Wrap form={p.form}>
    <Browser box={{ ...box, h: box.h - 110 }} v={v}>
      <PageView src={p.src} texH={p.texH} w={box.w} h={winH} cam={cam} />
      <div style={{ position: "absolute", inset: 0, background: "rgba(14,17,22,.35)", opacity: Math.min(1, lv) }} />
      <div style={{ position: "absolute", left: cxW - R, top: cyW - R, width: 2 * R, height: 2 * R, borderRadius: R, overflow: "hidden",
        boxShadow: `0 0 0 10px ${C.gold}, 0 0 50px rgba(255,210,90,.55), ${SHADOW}`, opacity: Math.min(1, lv * 1.5), transform: `scale(${mix(0.4, 1, lv)})`, background: "#fff" }}>
        <div style={{ position: "absolute", width: TEX_W, height: p.texH, zoom: lensScale, transform: `translate(${R / lensScale - lx}px, ${R / lensScale - ly}px)` } as any}>
          <Img src={staticFile(`截图/${p.src}`)} style={{ position: "absolute", width: TEX_W, height: p.texH }} />
        </div>
      </div>
    </Browser>
    <Labels items={p.labels ?? ls.filter((l) => l.text).map((l, k) => ({ text: l.text!, t: l.t, tone: k === 0 ? "gold" : "dark" }))} x={box.x} y={box.y + box.h} />
  </Wrap>);
};

// ---------- 镜头 4：多页叠卡（media-pop-in / card-stack 思路）：几所学校的首页歪着依次落进来 ----------
export type StackCard = { t: number; src?: string; texH?: number; y?: number; name: string };
export type PageStackProps = { form: Form; cards: StackCard[]; kicker?: { text: string; t: number } };
export const PageStack: React.FC<PageStackProps> = (p) => {
  const { f, fps, s } = useS(); const box = WIN(p.form);
  const n = p.cards.length; const cw = 480, ch = 320;   // 三张时最下面一张的标签底边 ≈ 内容区下沿 1270
  const spots = n === 2 ? [[box.x, box.y + 110, -5], [box.x + box.w - cw, box.y + 330, 4]] : [[box.x, box.y + 90, -6], [box.x + box.w - cw, box.y + 230, 5], [box.x + 70, box.y + 370, -2]];
  return (<Wrap form={p.form}>
    {p.kicker && <div style={{ position: "absolute", left: box.x, top: box.y - 6, fontSize: 64, fontWeight: 900, opacity: ramp(s, p.kicker.t - 0.06, 0.25) }}>{p.kicker.text}</div>}
    {p.cards.map((c, i) => {
      const [x, y, r] = spots[i % spots.length]; const v = hit(f, fps, c.t, "slam");
      return (<div key={i} style={{ position: "absolute", left: x, top: y, width: cw, height: ch, opacity: Math.min(1, v * 1.8),
        transform: `translateY(${mix(-180, 0, v)}px) rotate(${mix(r * 3, r, v)}deg) scale(${mix(1.15, 1, v)})`, zIndex: i }}>
        <div style={{ position: "absolute", left: 0, top: 0, width: cw, height: ch, borderRadius: 22, overflow: "hidden", background: c.src ? "#fff" : C.bg2,
          boxShadow: "0 26px 70px rgba(0,0,0,.6), 0 0 0 3px rgba(255,255,255,.9)" }}>
          {c.src ? <PageView src={c.src} texH={c.texH ?? 1500} w={cw} h={ch} cam={{ x: TEX_W / 2, y: (c.y ?? 0) + (ch / (cw / TEX_W)) / 2, zoom: 1, rotX: 0, rotY: 0, rotZ: 0 }} drift={30 * Math.max(0, s - c.t)} />
            : <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SERIF, fontWeight: 900, fontSize: 120, color: C.gold }}>{c.name}</div>}
        </div>
        {c.src && <div style={{ position: "absolute", left: 18, top: 16 }}><StickerBox text={c.name} tone="gold" size={60} serif /></div>}
      </div>);
    })}
  </Wrap>);
};
