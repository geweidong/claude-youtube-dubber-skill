# Claude YouTube Dubber Skill

一个可独立发布到 GitHub 的本地 Claude skill + Python CLI 工具。

目标：让用户在本地安装后，通过 Claude 输入类似下面的命令，直接产出中文配音视频：

```text
/claude-youtube-dubber-skill https://www.youtube.com/watch?v=nxwkn9Dt9-I 东北口音
```

## 特性

- 本地运行，不依赖当前项目仓库
- Claude skill 作为入口，Python CLI 负责实际执行
- 支持 YouTube 下载、ASR、翻译、TTS、混音、字幕生成
- 支持常用中文/方言/英语/日语音色别名
- 支持 `--task-id` 复用任务目录
- TTS 缓存会按音色自动失效，避免复用错音色

## 安装

### 一键安装

```bash
bash install.sh
```

### 配置环境变量

```bash
cp .env.example .env
```

然后填写 `.env` 文件：

- `ARK_API_KEY` - 火山引擎 TTS API Key
- `ASR_APP_KEY` - 火山引擎 ASR App Key
- `ASR_ACCESS_KEY` - 火山引擎 ASR Access Key
- 如果音频较大需要 URL 上传：
  - `TOS_ACCESS_KEY` - TOS Access Key
  - `TOS_SECRET_KEY` - TOS Secret Key
  - `TOS_BUCKET` - TOS Bucket

### 可选配置

- 将有效的 YouTube cookies 放置在 `cookies.txt` 以应对风控限制

## 使用

### Claude 命令

```text
/claude-youtube-dubber-skill https://www.youtube.com/watch?v=nxwkn9Dt9-I 东北口音
```

### 直接命令行

```bash
.venv/bin/python -m claude_youtube_dubber.cli \
  --url "https://www.youtube.com/watch?v=nxwkn9Dt9-I" \
  --voice "东北口音"
```

### 查看支持的音色

```bash
.venv/bin/python -m claude_youtube_dubber.cli --list-voices
```

## 执行流程

完整配音流程按以下步骤执行：

1. **下载视频**：使用 yt-dlp 下载 YouTube 视频（支持从任务目录复用已有视频）
2. **提取音频**：从视频中提取音轨
3. **语音识别**：使用 ASR 服务识别原声内容并分段（支持缓存）
4. **翻译**：将识别内容翻译为中文（支持断点续传）
5. **语音合成**：使用 TTS 服务生成中文配音（按音色自动失效缓存）
6. **混音与字幕**：将配音与原视频混音，生成中文字幕
7. **输出结果**：生成最终配音视频到 `output/` 目录

## 工作方式

1. Claude skill 识别 `/claude-youtube-dubber-skill <url> <音色别名>`
2. 执行本地命令：

```bash
$HOME/.claude/skills/claude-youtube-dubber-skill/.venv/bin/python -m claude_youtube_dubber.cli --command "/claude-youtube-dubber-skill https://www.youtube.com/watch?v=nxwkn9Dt9-I 东北口音"
```

3. Python CLI 在本地完成完整视频配音流程
4. 最终视频输出到 `output/`

## 当前支持的常用音色别名

- 女声 -> BV001_streaming
- 男声 -> BV002_streaming
- 活泼女声 -> BV005_streaming
- 亲切女声 -> BV007_streaming
- 阳光男声 -> BV056_streaming
- 温柔小哥 -> BV033_streaming
- 知性姐姐 -> BV034_streaming
- 奶气萌娃 -> BV051_streaming
- 灿灿 -> BV700_streaming
- 擎苍 -> BV701_streaming
- 儒雅青年 -> BV102_streaming
- 甜宠少（御）-> BV113_streaming
- 古风少（御）-> BV115_streaming
- 通用赘婿 -> BV119_streaming
- 东北口音 -> BV021_streaming
- 重庆口音 -> BV019_streaming
- 广西口音 -> BV213_streaming
- 英语女声 -> BV503_streaming
- 英语男声 -> BV504_streaming
- 日语女声 -> BV522_streaming
- 日语男声 -> BV524_streaming

## cookies 与 YouTube 下载说明

- 该工具优先在本地使用 `yt-dlp` 下载 YouTube
- 若本机被 YouTube 风控，需要在仓库根目录放置 `cookies.txt`
- 文件路径固定为：`./cookies.txt`
- 本地浏览器环境通常比云服务器稳定，但仍不能保证 100% 成功

## 输出目录

- `temp/<task_id>/`：中间文件与缓存
- `output/<task_id>_dubbed.mp4`：最终视频

## 已知限制

- YouTube 下载仍受本地网络环境、浏览器 cookies、风控策略影响
- 当前只支持 YouTube 单视频链接
- 当前主要面向本地单用户使用，不是服务端多用户架构

## 发布建议

当你把这个仓库发布到 GitHub 时，建议：

1. 在 README 写清楚系统依赖和 cookies 风险
2. 不要提交 `.env`、`cookies.txt`、`temp/`、`output/`
3. 后续可再补：
   - `/youtube-file <本地视频路径> <音色>`
   - 音色试听
   - 音色分组
   - Windows 安装说明
