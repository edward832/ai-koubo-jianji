// 标准动效参数：以 v1 Remotion 弹簧手感为基础，弹簧调硬。
// 规则：元素在卡点词前 LEAD 秒起跳，到位（≥98%）不晚于卡点词 +0.15 秒；数据类元素不过冲（overshootClamping）。
import { Easing, interpolate, spring } from "remotion";

export const LEAD = 0.06; // 线条、淡入类的通用提前量

// 档位参数的唯一来源：10-地基/B-roll标准.json（渲染前由 render.mjs 复制成 src/地基.json）
import 地基 from "../地基.json";
export const SPRING = (地基 as any).动效.弹簧 as Record<"pop" | "slam" | "land" | "data", any>;
export type SpringName = keyof typeof SPRING;
export const LEADS: Record<SpringName, number> = (地基 as any).动效.起跳提前秒;

/** 卡点弹簧：beat 为卡点词相对片段开头的秒数，自动提前 LEAD 起跳 */
export const hit = (f: number, fps: number, beat: number, kind: SpringName = "pop") =>
  spring({ frame: f - Math.round((beat - LEADS[kind]) * fps), fps, config: SPRING[kind] as any });

export const ramp = (s: number, at: number, dur: number, from = 0, to = 1, ease: (t: number) => number = Easing.out(Easing.cubic)) =>
  interpolate(s, [at, at + dur], [from, to], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });

/** 线条画出（手绘圈注、箭头、连线）：画 dur 秒，在卡点词后 0.12 秒画完 */
export const drawP = (s: number, beat: number, dur = 0.45) => ramp(s, beat + 0.12 - dur, dur, 0, 1, Easing.inOut(Easing.quad));

/** 统一出场：片尾 0.3 秒淡出 + 上移 */
export const exitP = (s: number, D: number) => ramp(s, D - 0.32, 0.28, 0, 1, Easing.in(Easing.quad));

export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
