# 重庆雨夜 · 赛博朋克透视错觉

一个以重庆地标与雨夜街道为主题的程序化 3D 插画。画面先通过超长焦镜头被压成近乎平面的城市剪影，再在推拉、环绕与变焦中释放纵深，最后回到平面，形成 20 秒循环。

场景、建筑、车辆、人物、招牌和雨效均由 Three.js 与 Canvas 程序化生成，运行时不依赖外部图片。

## 成片

- [观看 / 下载最终视频](cq/out/final.mp4)（约 62 MiB）
- 1920 × 1080，60 fps，20 秒
- H.264 视频 + 44.1 kHz 立体声 AAC 音频

## 效果与实现

- **透视错觉镜头**：长焦平面构图、Dolly Zoom、视角环绕与高位俯瞰。
- **插画质感**：Toon 色阶、轮廓线、阴影排线、霓虹辉光、湿地面反射和雨滴涟漪。
- **循环时间线**：镜头由 `SHOTS`、`KEYS` 和 `LOOP` 控制，总时长为 20 秒。
- **渲染优化**：静态网格按材质合并；多子帧动态模糊与抖动抗锯齿在页面内通过 GPU 累积。
- **程序化音轨**：雨声、列车、索道铃声、游轮汽笛和转场音效与镜头时间线同步。

## 目录结构

```text
.
├── cq/
│   ├── scene.html                 # 三维场景、镜头时间线与后期效果
│   ├── render.mjs                 # 静帧 / 基础视频渲染辅助脚本
│   ├── render_fast.mjs            # 预览与正式视频渲染脚本
│   ├── package.json
│   ├── package-lock.json
│   ├── audio/
│   │   ├── build_audio.py         # 音轨生成脚本
│   │   ├── bgm_src.wav            # 背景音乐源
│   │   └── soundtrack_20s.wav     # 已生成的 20 秒音轨
│   └── out/
│       └── final.mp4              # 最终成片
├── LICENSE
└── README.md
```

## 本地预览

### 环境要求

- Node.js 18 或更高版本
- 支持 WebGL 2 的浏览器与显卡

安装依赖：

```bash
cd cq
npm ci
```

由于使用 ES Module 和 import map，请通过 HTTP 访问，而不是直接双击 HTML：

```bash
# 在 cq 目录中运行
python -m http.server 8000
```

打开 <http://localhost:8000/scene.html>。

页面默认停在第 0 秒的画面，不自动播放。可在浏览器开发者工具 Console 中跳到指定时间，例如：

```js
window.render(8200)  // 单位：毫秒
```

也可以使用低分辨率内部缓冲进行预览：

```text
http://localhost:8000/scene.html?scale=.5
```

## 重新渲染

额外需要：

- [FFmpeg](https://ffmpeg.org/)，并确保 `ffmpeg` 在 `PATH` 中
- Playwright Chromium：`npx playwright install chromium`

以下命令均在 `cq/` 目录执行。

### 1. 快速预览

```bash
node render_fast.mjs scene.html out/preview_silent.mp4 --preview
```

预览模式为 960 × 540、30 fps，并降低采样质量。

### 2. 正式无声视频

```bash
node render_fast.mjs scene.html out/final_silent.mp4
```

默认读取场景中的 `LOOP`，输出 1920 × 1080、60 fps 的完整 20 秒视频。全质量渲染需要较多时间和 GPU 资源。

常用参数：

```bash
# 自定义帧率、渲染区间和采样强度
node render_fast.mjs scene.html out/test.mp4 --fps=30 --from=0 --to=5 --step=4 --mink=4
```

### 3. 合成音轨

```bash
ffmpeg -i out/final_silent.mp4 -i audio/soundtrack_20s.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 44100 \
  -shortest -movflags +faststart out/final.mp4
```

如需重新生成音轨，另需 Python 3、NumPy 和 SciPy：

```bash
python -m pip install numpy scipy
python audio/build_audio.py
```

该脚本从 `audio/bgm_src.wav` 读取背景音乐，并覆盖写入 `audio/soundtrack_20s.wav`。如果大幅修改镜头时间线，也需要同步调整脚本中的音效时间点。

> 渲染脚本目前使用 `--use-angle=d3d11`，主要面向 Windows。其他平台运行时需要相应调整 `render.mjs` 和 `render_fast.mjs` 中的浏览器启动参数。

## 修改场景

- 地标、街道和材质：在 `scene.html` 的 `layout`、`kit` 等代码段中调整。
- 镜头构图：修改 `SHOTS`。
- 镜头顺序与时间：修改 `KEYS`。
- 循环时长：同时修改 `LOOP`、末尾关键帧以及音频时长。
- 画面颜色、描边、反射与辉光：修改插画后期 Shader。

## 许可证

代码许可证见 [LICENSE](LICENSE)。Three.js、Playwright 等第三方依赖遵循各自的许可证；音频等素材的权利归各自权利人，MIT 许可证不额外授予素材使用权。
