---
name: 口播剪辑-B-roll制作
description: 口播剪辑第 8 步：按拍板的分镜用 Remotion 渲染 B-roll，做模糊底，插进成片单，整屏期间去字幕，跑自检。由总控调用。
---

# B-roll 制作

`<成片单>` = `<项目>/04-成片单/<成片单名>`。

1. 渲染：`cd 20-工具/Remotion引擎 && node render.mjs <项目> videos`。产物在 `03-B_roll/B-roll成品/S<编号>_<标题>/`：整屏 mp4，全透明 mov（带透明），模糊底先出 `图形层_S<编号>.mov`。已存在的文件跳过不覆盖。第一次渲染会自动下载无头浏览器（约 100 MB）。
2. 模糊底：`python3 20-工具/B-roll/做模糊底.py <项目> <原片>`（原片同一时刻模糊 + 压暗垫在图形下）。
3. 点位表：`python3 20-工具/B-roll/写点位表.py <项目>`。
4. 插进成片单（先快照）：`python3 20-工具/成片单/add_broll_batch.py <成片单> <项目>/03-B_roll/B-roll成品/点位表.json <项目>/03-B_roll/B-roll成品 <项目>/05-草稿记录 broll`。
5. 整屏期间去字幕：`python3 20-工具/成片单/remove_subs_during.py <成片单> <项目>/03-B_roll/B-roll成品/整屏时段.json <项目>/03-B_roll/B-roll成品/整屏期间移除的字幕.json <项目>/05-草稿记录 broll`。
6. 自检：`python3 20-工具/检查/草稿自检.py <成片单> --整屏时段 <项目>/03-B_roll/B-roll成品/整屏时段.json`。
7. 接着走 口播剪辑-出片与审片。

已插入成片单的素材不改名、不挪、不删；要重做就换新目录名（环境变量 `BROLL_DIR=B-roll成品_v2`）。
