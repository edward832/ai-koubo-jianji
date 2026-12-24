// 口播剪辑 Remotion 引擎渲染入口（共用，项目路径作参数）
// 用法：node render.mjs <项目目录> stills [编号...]   → <项目>/03-B_roll/分镜工程/定格/分镜_<编号>_<形式>_<标题>.jpg
//       node render.mjs <项目目录> videos [编号...]   → <项目>/03-B_roll/B-roll成品/S<编号>_<标题>/
//          整屏：S<编号>_<标题>.mp4（H.264）；模糊底：图形层_S<编号>.mov；全透明：S<编号>_<标题>.mov（ProRes 4444 带透明）
// 项目需要：03-B_roll/分镜工程/src/index.tsx（导出 POINTS）、分镜工程/帧/<编号>.jpg；压暗图用项目 04-包装/ 的，没有就用 10-地基/包装/
// 档位参数从 10-地基/B-roll标准.json 读。一次只渲一个项目（src/project 是共用的）。
// 换一版重渲：设环境变量 BROLL_DIR=B-roll成品_v2（新目录，旧文件不动）
// 规矩：已经插进草稿的文件不覆盖——目标文件已存在就跳过并提示，要重渲请换版本目录。
import os from "node:os";
import { bundle } from "@remotion/bundler";
import { renderStill, renderMedia, selectComposition } from "@remotion/renderer";
import { spawnSync } from "node:child_process"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const HERE = path.dirname(fileURLToPath(import.meta.url));
let [proj, mode, ...only] = process.argv.slice(2);
if (!proj || !["stills", "videos"].includes(mode)) { console.error("用法：node render.mjs <项目目录> stills|videos [编号...]"); process.exit(1); }
// 项目可以写绝对路径、相对当前目录或相对仓库根目录的路径，也可以只写编号（P001）
const ROOT = path.join(HERE, "../.."), hit = [path.resolve(proj), path.resolve(ROOT, proj)].find((p) => fs.existsSync(path.join(p, "项目.json")));
const found = hit ? null : spawnSync("python3", ["-c", "import sys; sys.path.insert(0, sys.argv[1]); import 步骤; print(步骤.find(sys.argv[2]))", path.join(HERE, "../项目"), proj], { encoding: "utf8" });
if (found?.status) { console.error(found.stderr.trim()); process.exit(1); }
proj = hit || found.stdout.trim();
const CH = process.env.CHROME || undefined;   // 不设就用 Remotion 自带的无头浏览器（第一次渲染会自动下载）
const g = spawnSync("python3", [path.join(HERE, "../项目/步骤.py"), proj, "--关", mode === "videos" ? "8" : "6"], { stdio: "inherit" }); if (g.status) process.exit(1);   // 总纲关卡：前面漏步就不渲染
const pj = JSON.parse(fs.readFileSync(path.join(proj, "项目.json"), "utf8"));
const SB = path.dirname(path.resolve(proj, pj.本场分镜?.当前分镜 || "03-B_roll/分镜工程/分镜草案.json"));
const outputDir = process.env.BROLL_DIR ? path.resolve(proj, "03-B_roll", process.env.BROLL_DIR)
    : path.dirname(path.resolve(proj, pj.本场分镜?.时间表 || "03-B_roll/B-roll成品/点位表.json"));
if (!fs.existsSync(path.join(SB, "src/index.tsx"))) throw Error("现行分镜没有标准入口，检查本轮自定义动效源文件，不可回退到旧版。");
const rm = (p) => fs.rmSync(p, { recursive: true, force: true });
rm(path.join(HERE, "src/project")); fs.cpSync(path.join(SB, "src"), path.join(HERE, "src/project"), { recursive: true });
rm(path.join(HERE, "public/project")); fs.mkdirSync(path.join(HERE, "public/project"), { recursive: true });
if (fs.existsSync(path.join(SB, "帧"))) fs.cpSync(path.join(SB, "帧"), path.join(HERE, "public/project/帧"), { recursive: true });   // 人像帧只有出定格（关键帧）时用；不画关键帧的路线没有
const dark = fs.existsSync(path.join(proj, "04-包装/压暗.png")) ? path.join(proj, "04-包装/压暗.png") : path.join(HERE, "../../10-地基/包装/压暗.png"); // 项目没有自己的就用地基里的
fs.copyFileSync(dark, path.join(HERE, "public/project/压暗.png"));
// 截图类镜头的纹理：10-地基/素材库/5-真实页面（只取这一层的图，原图/ 不拷）→ public/截图/；项目自己的截图（03-B_roll/截图/）同名覆盖
rm(path.join(HERE, "public/截图")); fs.mkdirSync(path.join(HERE, "public/截图"), { recursive: true });
for (const d of [path.join(HERE, "../../10-地基/素材库/5-真实页面"), path.join(proj, "03-B_roll/截图")]) if (fs.existsSync(d)) fs.cpSync(d, path.join(HERE, "public/截图"), { recursive: true, filter: (f) => path.basename(f) !== "原图" });
fs.copyFileSync(path.join(HERE, "../../10-地基/B-roll标准.json"), path.join(HERE, "src/地基.json"));
fs.writeFileSync(path.join(HERE, "src/project/标题.json"), JSON.stringify(pj.标题 || { 一级: "", 二级: "" }));
const plan = JSON.parse(fs.readFileSync(path.join(SB, "src/分镜数据.json"), "utf8"));
// 只回收这次调用自己创建的打包目录。画板、素材和成片都输出到项目原路径。
const outDir = fs.mkdtempSync(path.join(os.tmpdir(), "koubo-bundle-"));
try {
  const serveUrl = await bundle({ entryPoint: path.join(HERE, "src/index.ts"), outDir, enableCaching: false });
  const clean = (t) => t.replace(/[\\/:*?"<>| ·：=]+/g, "");
  for (const p of plan) {
    if (only.length && !only.includes(p.no)) continue;
    if (mode === "stills") {
      const dir = path.join(SB, "定格"); fs.mkdirSync(dir, { recursive: true });
      const composition = await selectComposition({ serveUrl, id: `P-${p.no}`, browserExecutable: CH });
      const file = path.join(dir, `分镜_${p.no}_${p.form}_${clean(p.title)}.jpg`);
      await renderStill({ composition, serveUrl, output: file, frame: Math.min(Math.round((p.key - p.start) * 30), composition.durationInFrames - 1), imageFormat: "jpeg", jpegQuality: 85, browserExecutable: CH });
      console.log("ok", file);
    } else {
      const name = `S${p.no}_${clean(p.title)}`;
      const dir = path.join(outputDir, name); fs.mkdirSync(dir, { recursive: true });
      const file = p.form === "整屏" ? path.join(dir, `${name}.mp4`) : p.form === "模糊底" ? path.join(dir, `图形层_S${p.no}.mov`) : path.join(dir, `${name}.mov`);
      if (fs.existsSync(file)) { console.log("已存在，跳过（不覆盖已用素材）", file); continue; }
      const composition = await selectComposition({ serveUrl, id: `V-${p.no}`, browserExecutable: CH });
      await renderMedia({ composition, serveUrl, outputLocation: file, browserExecutable: CH,
        ...(p.form === "整屏" ? { codec: "h264", crf: 16 } : { codec: "prores", proResProfile: "4444", pixelFormat: "yuva444p10le", imageFormat: "png" }) });
      console.log("ok", file);
    }
  }
} finally {
  rm(outDir);
}
