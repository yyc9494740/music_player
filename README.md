# 🎵 Music Player · 在线音乐播放器

![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-online-brightgreen)
![HTML5](https://img.shields.io/badge/HTML5-%E2%9C%94-E34F26)
![JavaScript](https://img.shields.io/badge/JavaScript-%E2%9C%94-F7DF1E)
![Dependencies](https://img.shields.io/badge/dependencies-none-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

单文件在线音乐播放器：**纯 HTML + CSS + 原生 JavaScript，零依赖、零构建**，托管在 GitHub Pages，打开即用。

## 🎧 在线试听

**👉 [https://yyc9494740.github.io/music_player/](https://yyc9494740.github.io/music_player/)**

## ✨ 功能

- **14 首内置曲目**，上一曲 / 下一曲 / 播放暂停
- **随机播放** 与 **循环模式** 切换
- **可拖动进度条**，实时显示曲目名
- **Web Audio 频谱可视化**：Canvas 粒子 + 频谱动画，随音乐律动
- **彩虹流动背景**覆盖层，视觉氛围拉满
- **键盘快捷键**：`空格` 播放/暂停，`←` `→` 上一曲/下一曲
- 移动端自适应布局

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
└── music/            # 曲目目录（music1.mp3 ~ music14.mp3）
```

## 🎼 如何添加自己的歌

1. 把 mp3 放进 `music/`，按 `music15.mp3`、`music16.mp3`… 连续编号
2. 打开 `index.html`，找到这一行并把 `14` 改成新的总数：

```js
for (let i = 1; i <= 14; i++) tracks.push(`music/music${i}.mp3`);
```

3. 提交推送，Pages 自动重新部署

## ⚠️ 注意

- 曲目文件较大（共约 90 MB），首次加载请耐心等待
- 浏览器自动播放策略要求先有一次用户点击（点任意位置即可激活音频上下文）

## 📄 开源协议

[MIT](LICENSE) © 2026 yyc9494740 · 页面署名：杨杰制作