# 🎵 Music Player · 在线音乐播放器

![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-online-brightgreen)
![HTML5](https://img.shields.io/badge/HTML5-%E2%9C%94-E34F26)
![JavaScript](https://img.shields.io/badge/JavaScript-%E2%9C%94-F7DF1E)
![Python](https://img.shields.io/badge/Python-%E2%9C%94-3776AB)
![Dependencies](https://img.shields.io/badge/dependencies-none-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

在线音乐播放器：**前端纯 HTML + CSS + 原生 JavaScript，零依赖、零构建**；创空间版附带一个 **Python 标准库后端**（`server.py`），支持**在线上传歌曲（后端校验、永久保存）**与**歌曲下载**。托管在 GitHub Pages 与魔搭创空间，打开即用。

## 🎧 在线试听

- **GitHub Pages**（纯静态，无上传入口）：[https://yyc9494740.github.io/music_player/](https://yyc9494740.github.io/music_player/)
- **魔搭创空间**（完整功能，可上传/下载）：[https://modelscope.cn/studios/yyc9494740/music](https://modelscope.cn/studios/yyc9494740/music)

## ✨ 功能

- **16 首内置曲目** + **曲目列表面板**：点任意曲目直接播放，当前曲目高亮并带均衡器动画
- **📤 上传歌曲**（创空间版）：点「上传歌曲」选择音频文件 → 后端校验 → **永久保存**到持久卷，重新部署不丢失；上传成功的歌曲带「上传」徽章进入曲库，自动出现在列表
  - 后端检查：单首 ≤ 80MB、曲库总量 ≤ 500MB、格式白名单（mp3/m4a/aac/wav/flac/ogg）、**文件头魔数校验**（拒绝伪装/损坏文件）、同名同大小去重、配额检查
  - 歌名自动提取：ID3v2 TIT2 → ID3v1 TAG → 文件名兜底
- **⬇ 下载歌曲**：列表行悬停点 ⬇（触屏设备常显），下载文件名自动为「歌名.扩展名」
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

```bash
# 方式一：完整功能（含上传后端，单端口承担静态+API）
python3 server.py          # 打开 http://localhost:7860

# 方式二：纯静态（仅播放，无上传入口）
python3 -m http.server 8000
```

（直接双击 `index.html` 可能因浏览器 CORS 策略无法加载音频，建议走本地服务器。）

## 📁 项目结构

```
├── index.html        # 播放器前端（样式 + 脚本单文件）
├── server.py         # 上传/曲目清单后端（纯 Python 标准库）
├── background.jpg    # 背景图
├── image.jpg         # 封面头像（旋转唱片 + 锁屏 artwork）
├── music/            # 内置曲目（music1.mp3 ~ music16.mp3，共约 99 MB）
└── music_uploads/    # 本地运行时的上传目录（已 gitignore；创空间内用持久卷 /mnt/workspace/music_uploads）
```

## ☁️ 创空间架构与同步

创空间（[yyc9494740/music](https://modelscope.cn/studios/yyc9494740/music)）为 Docker 站，**nginx 监听 7860**：静态资源与 `/uploads/`（持久卷直出，原生支持 Range 断点续播）由 nginx 服务，`/api/` 反代到本机回环的 Python 后端（8765）。上传的歌曲保存在持久卷 `/mnt/workspace/music_uploads`，**重新部署 / 容器重建均不丢失**。

```bash
git clone https://www.modelscope.cn/studios/yyc9494740/music.git /tmp/music_studio
# 同步改动文件：html/index.html、server.py、Dockerfile、default.conf、entrypoint.sh
cd /tmp/music_studio && git add -A && git commit -m "更新" && git push
# 触发部署（或到创空间页面点「部署上线」）：
curl -X POST "https://www.modelscope.cn/openapi/v1/studios/yyc9494740/music/deploy" -H "Authorization: Bearer <token>"
```

### 后端 API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/tracks` | 上传曲目清单 + 配置（大小上限/格式白名单） |
| POST | `/api/upload` | 原始字节流上传，文件名走 `X-Filename` 头；校验通过返回曲目信息 |
| GET | `/uploads/<file>` | 已上传音频（支持 Range） |

## 🎼 如何添加内置曲目（仓库方式）

1. 把音频放进 `music/`，按 `music17.mp3`… 连续编号
2. 打开 `index.html`，找到 `BASE_TRACKS` 数组，加一行：

```js
{ name: "歌名", path: "music/music17.mp3" },
```

3. 曲目数、列表、快捷键提示全部自动适配；提交推送后 Pages 自动重新部署，创空间需再触发一次部署

> 注：`music15.mp3` 实际是 MP4/AAC 容器（现代浏览器均可播放）；遇到无法播放的曲目，播放器会自动跳过并提示。日常加歌推荐直接用页面「上传歌曲」，无需部署。

## ⚠️ 注意

- 曲目文件较大（共约 99 MB），首次加载请耐心等待
- 浏览器自动播放策略要求先有一次用户点击（点任意位置即可激活音频上下文）
- 上传接口有魔数校验与大小/配额限制，但仍建议只上传自己拥有版权的歌曲

## 📄 开源协议

[MIT](LICENSE) © 2026 yyc9494740 · 页面署名：杨杰制作