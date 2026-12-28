# CC Cabin 视频制作项目

本项目配套介绍 Claude Code 虚拟机与网络防护的内容。当前版本为 v7 脚本、19 镜竖屏视频。

- [脚本](脚本-v7.md)
- [观看 v3 成片](制作/out/cc-cabin-竖屏-v3.mp4)
- [制作记录](制作/README.md)
- `制作/web/` 保存动画页面及素材，`制作/vo/` 保存当前配音。
- `制作/build/` 保存时间轴、音效提示和演示用预检输出。

## 预览与重建

在 `制作/` 内运行 `npm install`，安装 GSAP 和 Playwright Core。GSAP 由安装脚本复制到 `web/`，无需提交第三方库。可用浏览器打开 `web/index.html#play` 预览。

渲染需 Node.js、Python 3、FFmpeg 和 Chromium。安装 Python 的 `numpy`、`scipy`，重新生成配音时还需 `edge-tts` 和网络访问。设置 `CHROME_PATH` 为 Chromium 可执行文件路径，可用 `FFMPEG` 指定 FFmpeg 路径。

在 `制作/` 内运行 `python3 audio.py` 生成混音，再运行 `python3 tools/render_all.py 3 cc-cabin-竖屏-v4.mp4` 渲染。渲染资源消耗较高，可减少并行数。修改口播时先运行 `python3 gen_vo.py`，再运行 `python3 build_data.py`。后者默认读取仓库中的防火墙规则，也可用 `CLAUDE_SAFETY_GUIDE` 指定仓库目录。

`制作/README.md` 保留原制作过程和画面来源记录，其中旧机器路径仅供历史参考。浏览器截图工具可能访问外部网站，运行前请自行确认授权和隐私设置。参考频道原片、未打码候选截图和旧版成片未随项目发布。
