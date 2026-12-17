// 口播剪辑 Remotion 引擎入口：模板在 src/std（共用），分镜在 src/project（render.mjs 每次从项目复制进来，不要手改）
// 每个点两个合成：P-xx（预览：真实人像帧 + 压暗 + 标题 + 字幕，出定格用）、V-xx（只有图形层，出视频用）
import React from "react";
import { Composition } from "remotion";
import { Stage } from "./std/Stage";
import { POINTS } from "./project/index";

const FPS = 30;
const formOf = (f: string) => (f === "整屏" ? "cover" : f === "模糊底" ? "blur" : "clear") as any;

export const Root: React.FC = () => (<>
  {POINTS.map((p) => {
    const frames = Math.round(p.dur * FPS);
    const Comp = p.Comp;
    const stage = () => (<Stage bg={`project/帧/${p.no}.jpg`} form={formOf(p.form)} sub={p.sub} hideSub={p.hideSub}><Comp /></Stage>);
    return (<React.Fragment key={p.no}>
      <Composition id={`P-${p.no}`} component={stage} durationInFrames={frames} fps={FPS} width={1080} height={1920} />
      <Composition id={`V-${p.no}`} component={Comp} durationInFrames={frames} fps={FPS} width={1080} height={1920} />
    </React.Fragment>);
  })}
</>);
