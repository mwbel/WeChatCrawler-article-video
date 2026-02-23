"""
增强版Web爬虫 - HTML格式保存 + 自动转换Word
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
import time
import logging
from datetime import datetime
from pathlib import Path
import requests
from bs4 import BeautifulSoup
import subprocess
import shutil
import json

app = Flask(__name__, template_folder='templates_enhanced')
app.config['SECRET_KEY'] = 'your-secret-key-here'

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建必要的目录
Path('articles_html').mkdir(exist_ok=True)
Path('articles_word_from_html').mkdir(exist_ok=True)
Path('logs').mkdir(exist_ok=True)
Path('templates_enhanced').mkdir(exist_ok=True)

# 已爬取URL记录文件
CRAWLED_URLS_FILE = 'crawled_urls.json'


class EnhancedWebCrawler:
    """增强版Web爬虫 - 支持HTML和Word格式"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.crawled_urls = self.load_crawled_urls()
        self.articles = []

    def load_crawled_urls(self):
        """从文件加载已爬取的URL"""
        try:
            if Path(CRAWLED_URLS_FILE).exists():
                with open(CRAWLED_URLS_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    urls = [item['url'] for item in data]
                    logger.info(f"✓ 加载了 {len(urls)} 个已爬取的URL记录")
                    return set(urls)
            return set()
        except Exception as e:
            logger.warning(f"加载已爬取URL记录失败: {e}")
            return set()

    def save_crawled_url(self, url, title):
        """保存已爬取的URL到文件"""
        try:
            # 读取现有数据
            existing_data = []
            if Path(CRAWLED_URLS_FILE).exists():
                with open(CRAWLED_URLS_FILE, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)

            # 添加新记录
            record = {
                'url': url,
                'title': title,
                'crawled_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            # 检查是否已存在
            url_exists = any(item['url'] == url for item in existing_data)
            if not url_exists:
                existing_data.append(record)

                # 保存到文件
                with open(CRAWLED_URLS_FILE, 'w', encoding='utf-8') as f:
                    json.dump(existing_data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.warning(f"保存已爬取URL记录失败: {e}")

    def fetch_article(self, url):
        """获取文章内容"""
        try:
            # 检查是否已爬取过
            if url in self.crawled_urls:
                logger.info(f"⊘ 已存在，跳过: {url[:60]}...")
                return None

            logger.info(f"正在获取: {url[:60]}...")

            response = self.session.get(url, timeout=30)
            response.encoding = 'utf-8'

            if response.status_code != 200:
                logger.warning(f"HTTP {response.status_code}: {url}")
                return None

            soup = BeautifulSoup(response.text, 'lxml')

            # 提取元数据
            title_elem = soup.select_one('meta[property="og:title"]')
            title = title_elem.get('content', '').strip() if title_elem else '未知标题'

            author_elem = soup.select_one('meta[property="og:article:author"]')
            author = author_elem.get('content', '').strip() if author_elem else '未知作者'

            time_elem = soup.select_one('meta[property="article:published_time"]')
            publish_time = time_elem.get('content', '') if time_elem else ''

            # 提取正文HTML（保留格式）
            content_elem = soup.select_one('#js_content')
            content_html = str(content_elem) if content_elem else ''

            if not content_html or len(content_html) < 100:
                return None

            self.crawled_urls.add(url)

            article = {
                'title': title,
                'author': author,
                'publish_time': publish_time[:10] if publish_time else '未知日期',
                'url': url,
                'html_content': content_html,
                'soup': soup  # 保存soup用于提取子链接
            }

            logger.info(f"✓ 成功: {title}")

            return article

        except Exception as e:
            logger.error(f"获取文章失败 {url}: {e}")
            return None

    def extract_sub_links(self, soup):
        """提取子链接"""
        links = set()

        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            if 'mp.weixin.qq.com' in href and '?' in href:
                clean_url = href.split('#')[0].strip()
                links.add(clean_url)

        return list(links)

    def save_as_html(self, article):
        """保存为HTML文件"""
        try:
            # 清理标题作为文件名
            safe_title = "".join(c for c in article['title'] if c.isalnum() or c in (' ', '-', '_')).strip()
            if not safe_title:
                safe_title = 'untitled'

            filename = f"{safe_title}.html"
            filepath = Path('articles_html') / filename

            # 处理重名
            counter = 1
            while filepath.exists():
                filename = f"{safe_title}_{counter}.html"
                filepath = Path('articles_html') / filename
                counter += 1

            # 创建完整的HTML文档
            html_template = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{article['title']}</title>
    <style>
        body {{
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            line-height: 1.8;
            color: #333;
        }}
        .article-meta {{
            background: #f5f5f5;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 20px;
        }}
        .article-meta p {{
            margin: 5px 0;
        }}
        .article-meta strong {{
            color: #666;
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        #js_content {{
            font-size: 16px;
        }}
        img {{
            max-width: 100%;
            height: auto;
            display: block;
            margin: 20px 0;
        }}
    </style>
</head>
<body>
    <h1>{article['title']}</h1>

    <div class="article-meta">
        <p><strong>作者：</strong>{article['author']}</p>
        <p><strong>发布时间：</strong>{article['publish_time']}</p>
        <p><strong>原文链接：</strong><a href="{article['url']}" target="_blank">{article['url']}</a></p>
    </div>

    <div id="js_content">
        {article['html_content']}
    </div>

    <hr>
    <p style="text-align: center; color: #999; font-size: 12px;">
        下载时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    </p>
</body>
</html>"""

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_template)

            logger.info(f"💾 HTML已保存: {filename}")

            # 保存已爬取URL记录
            self.save_crawled_url(article['url'], article['title'])

            return str(filepath)

        except Exception as e:
            logger.error(f"保存HTML失败: {e}")
            return None

    def convert_html_to_word(self, html_filepath):
        """使用pandoc将HTML转换为Word"""
        try:
            # 检查pandoc是否安装
            if not shutil.which('pandoc'):
                logger.warning("未安装pandoc，跳过Word转换")
                return None

            html_path = Path(html_filepath)
            word_filename = html_path.stem + '.docx'
            word_filepath = Path('articles_word_from_html') / word_filename

            # 使用pandoc转换
            subprocess.run([
                'pandoc',
                '-f', 'html',
                '-t', 'docx',
                '-o', str(word_filepath),
                str(html_path)
            ], check=True, capture_output=True)

            logger.info(f"💾 Word已生成: {word_filename}")
            return str(word_filepath)

        except subprocess.CalledProcessError as e:
            logger.error(f"pandoc转换失败: {e}")
            return None
        except Exception as e:
            logger.error(f"转换出错: {e}")
            return None

    def crawl_and_save(self, seed_urls, save_format='both'):
        """爬取并保存文章

        Args:
            seed_urls: 起始链接列表
            save_format: 'html', 'word', 或 'both'
        """
        to_crawl = list(seed_urls)
        total_saved = 0
        skipped = 0

        logger.info(f"开始爬取，起始链接: {len(seed_urls)} 个")
        logger.info(f"保存格式: {save_format}")
        logger.info(f"已加载 {len(self.crawled_urls)} 个历史记录")
        logger.info('')

        while to_crawl and total_saved < 200:
            url = to_crawl.pop(0)

            article = self.fetch_article(url)

            if article:
                # 保存为HTML
                if save_format in ['html', 'both']:
                    html_path = self.save_as_html(article)

                    # 转换为Word
                    if save_format == 'both' and html_path:
                        self.convert_html_to_word(html_path)

                    total_saved += 1
                    self.articles.append(article)

                # 提取子链接
                sub_links = self.extract_sub_links(article['soup'])
                new_links = 0

                for sub_link in sub_links:
                    if sub_link not in self.crawled_urls and sub_link not in to_crawl:
                        to_crawl.append(sub_link)
                        new_links += 1

                if new_links > 0:
                    logger.info(f"  → 发现 {new_links} 个新链接")
            else:
                # URL已存在或获取失败
                if url in self.crawled_urls:
                    skipped += 1

            time.sleep(1)  # 延迟

        logger.info('')
        logger.info('%c═══════════════════════════════════════════════════════', 'color: #27ae60')
        logger.info('%c                        爬取完成！                        ', 'color: #27ae60; font-weight: bold;')
        logger.info('%c═══════════════════════════════════════════════════════', 'color: #27ae60')
        logger.info(f'✓ 新下载: {total_saved} 篇文章')
        logger.info(f'⊘ 跳过已存在: {skipped} 个链接')
        logger.info(f'📊 总处理: {total_saved + skipped} 个')
        logger.info('')

        return self.articles


# 全局爬虫实例
web_crawler = EnhancedWebCrawler()


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/health')
def health():
    """健康检查"""
    return jsonify({'status': 'ok', 'service': 'enhanced-wechat-crawler'})


@app.route('/api/crawl_and_save', methods=['POST'])
def crawl_and_save():
    """爬取并保存所有文章（HTML + Word）"""
    try:
        data = request.get_json()
        urls = data.get('urls', [])

        if not urls:
            return jsonify({
                'success': False,
                'error': '请输入至少一个URL'
            })

        # 开始爬取
        articles = web_crawler.crawl_and_save(urls, save_format='both')

        return jsonify({
            'success': True,
            'data': {
                'total': len(articles),
                'html_dir': 'articles_html/',
                'word_dir': 'articles_word_from_html/',
                'articles': [{'title': a['title'], 'url': a['url']} for a in articles]
            }
        })

    except Exception as e:
        logger.error(f"爬取失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/check_pandoc')
def check_pandoc():
    """检查pandoc是否安装"""
    has_pandoc = shutil.which('pandoc') is not None
    return jsonify({
        'has_pandoc': has_pandoc,
        'install_command': 'brew install pandoc' if has_pandoc else '请先安装pandoc: brew install pandoc'
    })


if __name__ == '__main__':
    port = 5002
    print(f"""
╔═══════════════════════════════════════════════════════╗
║                                                       ║
║       增强版公众号爬虫 - HTML+Word格式                ║
║                                                       ║
║       HTML格式：完美保留原文格式                      ║
║       Word格式：使用pandoc自动转换                    ║
║                                                       ║
║       访问地址: http://localhost:{port}                ║
║                                                       ║
╚═══════════════════════════════════════════════════════╝
    """)

    # 检查pandoc
    if not shutil.which('pandoc'):
        print("\n⚠️  未安装pandoc，将只保存HTML格式")
        print("💡 安装pandoc以支持Word转换: brew install pandoc\n")
    else:
        print("✓ pandoc已安装，支持HTML→Word转换\n")

    app.run(debug=True, host='0.0.0.0', port=port)
