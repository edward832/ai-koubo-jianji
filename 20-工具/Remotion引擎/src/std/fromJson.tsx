// 分镜只写数据（JSON）就能出画面：按「模板」名挑组件，参数里的时间可以写卡点词（"二手"、"二手+0.3"），自动换成段内秒数。
import React from "react";
import { BigNumber, IconTrio, Compare } from "./BlurStage";
import { Chart, Timeline, Relation } from "./FullCover";
import { Callouts } from "./Callouts";
import { PageScroll, PageTilt, PageLens, PageStack } from "./PageShots";
import { JIFA } from "./Jifa"; // 技法库吸纳的 6 个模板（2026-12-14）

const TEMPLATES: Record<string, React.FC<any>> = { BigNumber, IconTrio, Compare, Chart, Timeline, Relation, Callouts, PageScroll, PageTilt, PageLens, PageStack, ...JIFA };
const TIME_KEYS = new Set(["t", "tLo", "tHi", "ring", "t0", "tFlat", "tOpen", "tEnd"]);
const beatTime = (expr: string, beats: { word: string; rel: number }[]) => {
  const m = expr.match(/^(.*?)([+-]\d+(?:\.\d+)?)?$/)!; const w = m[1]; const off = m[2] ? parseFloat(m[2]) : 0;
  const b = beats.find((x) => x.word === w); if (!b) throw new Error("分镜参数里的卡点词找不到：" + w);
  return +(b.rel + off).toFixed(3);
};
const resolve = (v: any, beats: any[]): any => {
  if (Array.isArray(v)) return v.map((x) => resolve(x, beats));
  if (v && typeof v === "object") { const o: any = {}; for (const k of Object.keys(v)) o[k] = TIME_KEYS.has(k) && typeof v[k] === "string" ? beatTime(v[k], beats) : resolve(v[k], beats); return o; }
  return v;
};
// extra：项目自己的模板（03-B_roll/分镜工程/src/自定义.tsx 导出 TEMPLATES，），同名时项目优先
export const buildPoints = (data: any[], extra: Record<string, React.FC<any>> = {}) => data.map((p) => {
  const C = extra[p.模板] ?? TEMPLATES[p.模板]; if (!C) throw new Error("没有这个模板：" + p.模板);
  const props = resolve(p.参数, p.beats);
  return { ...p, Comp: () => <C form={p.form} {...props} /> };   // form 传给截图类镜头决定窗口大小
});
