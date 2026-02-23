#!/bin/bash

# 获取脚本所在目录的绝对路径
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "=================================================="
echo "      正在启动增强版公众号爬虫服务..."
echo "=================================================="
echo "工作目录: $DIR"

# 检查并清理端口占用 (5002)
PID=$(lsof -ti:5002)
if [ ! -z "$PID" ]; then
    echo "⚠️  检测到端口 5002 被占用 (PID: $PID)，正在清理..."
    kill -9 $PID
    echo "✓ 端口已释放"
fi

# 检查 Python 环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 python3"
    exit 1
fi

# 启动服务
echo "🚀 正在启动服务..."
echo "访问地址: http://localhost:5002"
echo "--------------------------------------------------"

python3 wechat_crawler_enhanced.py

# 如果服务退出，保持窗口打开以便查看错误日志
echo ""
echo "服务已停止。"
read -p "按回车键关闭窗口..."
