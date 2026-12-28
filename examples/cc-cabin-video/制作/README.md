# 制作说明

成片：out/cc-cabin-竖屏-v3.mp4（1080×1920，30 帧，约 5 分 29 秒）
脚本：../脚本-v7.md（19 镜）
旧版：
- out/cc-cabin-竖屏-v2.mp4：15 镜，脚本 v6，没有系统代理、WebRTC、登录授权和「名单与小屋」四镜
- out/cc-cabin-竖屏-v1.mp4：第一版画面（已否），源码在 web-v1/，配音在 vo-v1/

## 改一处再出片的步骤

1. 改口播文字：编辑 ../脚本-v7.md 的「口播：」行，然后重新生成配音和时间轴
   ~/.hermes/profiles/claudegw/cache/scratch/tts-venv/bin/python gen_vo.py        （只重录某几镜：后面加镜号，如 gen_vo.py 9 11）
   ~/.hermes/profiles/claudegw/cache/scratch/tts-venv/bin/python build_data.py
   gen_vo.py 会打印分词结果。看到词被切错（如「走运 营商」「开视 频」）就在 SAY 表里加一条带空格的替换
2. 改画面：编辑 web/ 下的文件。预览用 Chrome 打开 web/index.html#play（可加 &t=秒数 跳到某处）。
3. 检查、导出音效时间点并混音
   cd ~/.hermes/profiles/claudegw/cache/scratch/vid-tools
   node capcheck.js                                   （任何时刻最多一条大字幕、不串镜头）
   node snap.js "" /tmp/x ~/cc-cabin-video/制作/build/cues.json
   cd ~/cc-cabin-video/制作 && /Users/shengjun/anaconda3/bin/python3 audio.py
   抽帧看画面：node snap.js "秒,秒,…" 输出前缀（半尺寸）；前面加 DSF=1 出全尺寸，看表情这类小细节要用全尺寸
4. 渲染（3 路并行，期间机器负载很高，不要同时跑别的重任务）
   cd ~/.hermes/profiles/claudegw/cache/scratch/vid-tools
   /Users/shengjun/anaconda3/bin/python3 render_all.py 3 cc-cabin-竖屏-v4.mp4

## 只改读音（片长不变时）

1. 查哪个字读错：tools/pron_gen.py 把含这个字的每一句各合成三遍（原样、换成只有一个读音的同音字、换成另一个读音的字），tools/pron_cmp.py 比较目标音节的频谱，给出引擎实际读的是哪个音。两个脚本现在只查「行」，换字要改脚本里的三个字
   cd ~/cc-cabin-video/制作 && <tts-venv>/bin/python tools/pron_gen.py <临时目录> && /Users/shengjun/anaconda3/bin/python3 tools/pron_cmp.py <临时目录> <ffmpeg 路径>
2. 在 gen_vo.py 的 SAY 表里加一条（字幕不变，只改送给引擎的字），重录那几镜，跑 build_data.py，重新混音
3. 如果总时长没变，只重渲受影响的一段再拼回去：起止点取成片里原有的关键帧，render_all.py 2 _mid.mp4 <起秒> <止秒>，前后两段从旧成片按帧数无损切出，三段拼接后配上新的 mix.wav。拼完用逐帧校验确认没动的部分和旧成片完全一致
4. 渲染一律放后台跑。前台命令最长 10 分钟，超时会被中断

目前 SAY 表里和「行」有关的三条：二十行、一行设置、这一行直接（都读 háng）。三处「行话」引擎本来就读对。

## 文件

- gen_vo.py：从脚本读口播，用 edge-tts（zh-CN-YunxiNeural，+8%）生成 vo/shotNN.mp3 和逐字时间戳 build/vo.json。SAY 表里是只改读音、不改字幕的替换（多音字、分词）
- build_data.py：算每个镜头的起止时间、字幕分句，读规则文件、测试输出、启动器输出，写 web/data.js
- web/lib.js：时间轴工具。W(镜号,'词') 返回这个词被念出的时间；sfx(时间,名字) 登记音效
- web/scene.js：角色和常驻场景。电脑、Claude、红绿两个邮筒、地址簿、砖墙、信，都由几个基础形状加一张脸拼成；face() 管表情，bubble() 是对话气泡，tag() 是专业名词的黄牌，pcShrug() 是电脑摊手
- web/s_a.js：镜 1–8
- web/s_c.js：镜 12–14（系统代理、WebRTC、登录授权）和镜 16（名单与小屋）；浏览器、终端、电话三个小角色；blCard() 是检测网站截图特写，可逐行圈出
- web/s_b.js：镜 9–11、15、17–19 和片尾。index.html 里 s_c.js 排在 s_b.js 前面，因为 s_b.js 用到 s_c.js 的角色
- web/assets/bl-*.png、bl.js：检测网站截图和每一行的位置，由 tools/blreal.js 生成
- audio.py：音效全部用 numpy 合成（没有用任何素材库），按 build/cues.json 的时间放置，叠配音和铺底，写 build/mix.wav
- styleframe/：深色插画风的三张样张（没有采用）
- tools/：渲染工具的备份。实际运行的那份在 ~/.hermes/profiles/claudegw/cache/scratch/vid-tools/，那里装了 playwright-core 和 gsap；该目录闲置 24 小时会被清理，清理后在新目录里 npm install gsap playwright-core，再把 tools/ 里的文件拷回去即可

## 角色的表情

基调是贱兮兮、拿他没办法，不是萌。
- 默认脸（happy）：半睁的眼、一边挑起的眉、歪嘴笑。电脑、运营商邮筒、终端、电话用这张
- 更欠的脸（sly）：挤一只眼、咧嘴笑，配电脑摊手，用在「我挑，你别管」「又没人问我～」「稳得很～」「啥告示？没看见～」这几处
- 老实脸（calm）：两个点加一个小弧。Claude、出口邮筒、浏览器、地址簿、信用这张，和上面几位形成对比
- 没有腮红。闲着的时候电脑、运营商邮筒、终端、电话会左右慢慢晃

## 踩点方式

动画和音效都不写死秒数，而是挂在口播的词上，例如 W(10,'断') 是镜 10 里「断」字出口的时刻。改了口播或换了音色，重新跑 gen_vo.py 后画面和音效会自动跟着走。

## 画面里哪些是真实内容

- 镜 1、镜 2 截图：别人公开在 GitHub 议题里的截图，已打码，画面标了出处
- 镜 9 帮助页：support.claude.com 的网页截图（手机宽度），2026-12-27 截
- 镜 13 检测网站截图（bl-webrtc.png）：实测。2026-12-27 在这台 Mac 上，测试版 Chrome 只加一个代理参数（代理通到虚拟机），打开真实的 browserleaks.com/webrtc。每一行都是页面自己算出来的，包括标红的「WebRTC IP doesn't match your Remote IP」。实测中 WebRTC 一栏的地址等于本机不走代理时的地址。
  处理过的地方：两个真实地址换成了文档保留地址（网页看到的 → 198.51.100.7，WebRTC 报的 → 203.0.113.5），国旗隐藏，位置和主机名几行隐藏，截图只取到 Public IP Address 一行。画面角标写了「实测画面：浏览器只设了代理 · 地址已换成示例地址」
  局限：只测了一次、一种浏览器（无界面的测试版 Chrome）、一种代理方式
- 镜 11 检测网站截图（bl-ip6.png）：构造的示例。版式是真实的 browserleaks.com/ip 页面，IPv4 那行同上，IPv6 那行是手工填的示例地址，因为这台电脑没有 IPv6，测不出来。画面角标写了「示例画面：真实页面的版式，地址是示例地址」
- bl-ip.png：同一次实测的 /ip 页面，片中没有用
- 重新生成截图：先开一条到虚拟机的 SOCKS 转发，再运行 tools/blreal.js，用完撤掉转发
  ssh -F <实例目录>/ssh.config -O forward -D 127.0.0.1:18931 lima-ultra-my
  DIRECT_ADDR=$(curl -s https://api.ipify.org) node blreal.js ~/cc-cabin-video/制作/web/assets 18931
  ssh -F <实例目录>/ssh.config -O cancel -D 127.0.0.1:18931 lima-ultra-my
  脚本只打印比较结果，不打印真实地址。不要用 pkill 关转发：Lima 的 SSH 是共用一条主连接的，要用 -O cancel
- 镜 18 终端：启动器在模拟环境下的实际输出（build/passed.txt、build/blocked.txt，用仓库测试里的假环境跑出来的，出口不符是模拟的），画面有角标
- 镜 19 规则：仓库 host/ubuntu/egress-guard.nft 全文 20 行
- 镜 19 测试：python3 -m unittest 的实际输出，56 项（build/unittest.txt）
- 片尾标志：按 ~/Downloads/2026-12-27___4.57.57.png 用矢量重画的，颜色取自原图
- 画面里的 IP 都是文档保留地址
- 角色的对话气泡是演绎，不是任何程序的真实输出
- 镜 16 两张卡（「前面讲过的口子」「代理规则 = 一张名单」）是讲解用的示意，不是任何软件的界面

## 这一版没有放进去的

- 「隧道断了信发不出去」：没有做过真实断线实测，口播和画面都不出现
- 仓库首页「已做到与待验收」那张表
- DNS 泄漏、时区和指纹、IP 类型：见 ../脚本-v7.md 第五节
