# Magic Box - 多功能AI智能助手

![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![GUI](https://img.shields.io/badge/GUI-Tkinter-orange.svg)

## 项目简介

Magic Box 是一款集成多种实用功能的AI智能助手桌面应用，基于Python开发，采用Tkinter构建用户界面。该应用整合了AI聊天、视频搜索播放、音乐播放、文件管理、计算器、天气查询等多种日常实用工具，旨在为用户提供一站式的便捷操作体验。

## 核心功能

- **AI聊天助手**：支持与AI进行自然语言交互，可切换主题风格，支持联网搜索功能
- **视频搜索播放**：搜索并在线播放视频内容
- **音乐播放器**：集成网页音乐播放功能
- **文件管理器**：浏览、打开、管理本地文件和文件夹
- **计算器**：基本计算功能
- **天气查询**：获取天气信息
- **便签笔记**：记录和管理个人笔记
- **系统信息**：查看电脑系统资源使用情况
- **番茄时钟**：时间管理工具
- **二维码生成**：快速生成二维码
- **创意绘图**：简单的绘图功能
- **小游戏**：包含五子棋等休闲游戏

## 安装指南

### 前提条件
- Python 3.8 或更高版本

### 安装步骤

1. 克隆本仓库
```bash
git clone https://github.com/ttq7/Magic-box/magic-box.git
cd magic-box
```

2. 安装依赖包
```bash
pip install -r requirements.txt
```

3. 运行应用
```bash
python Magic_box.py
```

## 使用说明

1. **AI聊天助手**：在输入框中输入问题，点击"发送"按钮或按Enter键发送消息。可通过主题选择器切换界面风格，可开启/关闭联网搜索功能。

2. **视频搜索播放**：输入关键词搜索视频，双击搜索结果即可播放。

3. **音乐播放器**：点击"打开音乐播放器"按钮启动网页音乐播放器，可搜索和播放音乐。

4. **文件管理器**：浏览本地文件系统，双击文件可打开，双击文件夹可进入。

5. **其他功能**：通过顶部标签页切换到相应功能模块，按照界面提示操作即可。

## 项目结构

```
magic-box/
├── Magic_box.py       # 主程序文件
└── README.md          # 项目说明文档
```

## 依赖包

项目依赖以下Python库：
- tkinter
- pygame
- requests
- beautifulsoup4
- webview
- pillow
- matplotlib
- numpy
- qrcode
- openai

## 贡献指南

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 打开Pull Request

## 许可证

本项目采用MIT许可证 - 详情参见 [LICENSE](LICENSE) 文件


---

感谢使用Magic Box！希望这款多功能助手能为您的日常使用带来便利。