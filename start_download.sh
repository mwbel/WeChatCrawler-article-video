#!/bin/bash

# 微信视频号下载工具启动脚本
# 工具来源: https://github.com/ltaoo/wx_channels_download

echo "=== 正在启动微信视频号下载工具 ==="
echo "请在提示时输入您的 macOS 登录密码 (输入时不显示)"

# 切换到工具目录 (请根据实际情况修改路径)
TOOL_DIR="/Users/Min369/Downloads/wx_video_download_v260208_darwin_arm64"
cd "$TOOL_DIR" || { echo "找不到工具目录: $TOOL_DIR"; exit 1; }

# 清理可能残留的进程
sudo pkill -9 wx_video_download 2>/dev/null

# 启动工具
echo "启动服务中..."
sudo ./wx_video_download

# 如果服务意外退出
echo "服务已退出。"
