# 🎵 Music Player · 在线音乐播放器

![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-online-brightgreen)
![HTML5](https://img.shields.io/badge/HTML5-%E2%9C%94-E34F26)
![JavaScript](https://img.shields.io/badge/JavaScript-%E2%9C%94-F7DF1E)
![Dependencies](https://img.shields.io/badge/dependencies-none-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

单文件在线音乐播放器：**纯 HTML + CSS + 原生 JavaScript，零依赖、零构建**，托管在 GitHub Pages 与魔搭创空间，打开即用。

## 🎧 在线试听

- **GitHub Pages**：[https://yyc9494740.github.io/music_player/](https://yyc9494740.github.io/music_player/)
- **魔搭创空间**：[https://modelscope.cn/studios/yyc9494740/music](https://modelscope.cn/studios/yyc9494740/music)

## ✨ 功能

- **16 首内置曲目** + **曲目列表面板**：点任意曲目直接播放，当前曲目高亮并带均衡器动画
- 播放 / 暂停、上一曲 / 下一曲、**智能随机**（洗牌袋算法不重复，随机模式下上一首可回退历史）
- **单曲循环**切换
- 可拖动进度条 + **实时时间显示**（当前 / 总时长）
- **音量滑块 + 一键静音**（🔊/🔉/🔇 图标随音量变化）
- **播放记忆**：刷新后自动恢复曲目、进度、音量与播放模式（localStorage）
- **Media Session API**：锁屏 / 耳机线控（播放、暂停、切歌、显示封面）
- **Web Audio 频谱可视化**：Canvas 粒子 + 频谱 + 波形，随音乐律动
- 彩虹流动背景覆盖层、旋转封面、四角状态灯
- **键盘快捷键**：`空格` 播放/暂停 · `←` `→` 切歌 · `↑` `↓` 音量 · `M` 静音 · `S` 随机 · `L` 循环
- 曲目加载失败自动跳过并提示；移动端自适应布局

## 🚀 本地运行

无需安装任何东西，起个静态服务器即可：

```bash
# 方式一：Python
python3 -m http.server 8000

# 方式二：Node
npx serve .
```

打开 `http://localhost:8000`。
（直接双击 `index.html` 可能因浏览器 CORS 策略无法加载音频，建议走本地服务器。）

## 📁 项目结构

```
├── index.html        # 播放器全部逻辑（样式 + 脚本单文件）
├── background.jpg    # 背景图
├── image.jpg         # 封面头像（旋转唱片 + 锁屏 artwork）
└── music/            # 曲目目录（music1.mp3 ~ music16.mp3，共约 99 MB）
```

## 🎼 如何添加自己的歌

1. 把音频放进 `music/`，按 `music17.mp3`… 连续编号
2. 打开 `index.html`，找到 `TRACKS` 数组，加一行：

```js
{ name: "歌名", path: "music/music17.mp3" },
```

3. 曲目数、列表、快捷键提示全部自动适配；提交推送后 Pages 自动重新部署

> 注：`music15.mp3` 实际是 MP4/AAC 容器（现代浏览器均可播放）；遇到无法播放的曲目，播放器会自动跳过并提示。

## ☁️ 同步到魔搭创空间

创空间（[yyc9494740/music](https://modelscope.cn/studios/yyc9494740/music)）是 Docker 静态站（nginx，端口 7860），页面文件在仓库 `html/` 目录。改动 `index.html` 后同步上线：

```bash
git clone https://www.modelscope.cn/studios/yyc9494740/music.git /tmp/music_studio
cp index.html /tmp/music_studio/html/index.html
cd /tmp/music_studio && git add -A && git commit -m "更新播放器" && git push
# 然后到创空间页面点「部署上线」，或调 deploy API
```

## ⚠️ 注意

- 曲目文件较大（共约 99 MB），首次加载请耐心等待
- 浏览器自动播放策略要求先有一次用户点击（点任意位置即可激活音频上下文）

## 📄 开源协议

[MIT](LICENSE) © 2026 yyc9494740 · 页面署名：杨杰制作