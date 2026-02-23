import requests
from bs4 import BeautifulSoup
import re
import os
import time
from datetime import datetime
try:
    from docx import Document
    from docx.shared import Pt
except ImportError:
    Document = None

class WeChatCrawler:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }

    def fetch_article(self, url):
        """
        抓取微信文章内容
        """
        try:
            print(f"正在抓取: {url}")
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.text
        except Exception as e:
            print(f"抓取失败: {e}")
            return None

    def parse_article(self, html):
        """
        解析微信文章HTML
        """
        if not html:
            return None

        soup = BeautifulSoup(html, 'html.parser')
        
        # 提取标题
        title = soup.select_one('h1.rich_media_title')
        title = title.get_text(strip=True) if title else "未命名文章"
        
        # 提取作者
        author = soup.select_one('.rich_media_meta_text') # 通常第一个是作者
        author = author.get_text(strip=True) if author else "未知作者"
        
        # 提取发布时间 (尝试从JS中提取)
        date_match = re.search(r'var publish_time = "(\d+)"|var ct = "(\d+)"', html)
        if date_match:
            timestamp = int(date_match.group(1) or date_match.group(2))
            publish_date = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
        else:
            publish_date = datetime.now().strftime('%Y-%m-%d')

        # 提取正文
        content_div = soup.select_one('#js_content')
        if content_div:
            # 处理图片懒加载
            for img in content_div.find_all('img'):
                if 'data-src' in img.attrs:
                    img['src'] = img['data-src']
                # 微信图片防盗链，Markdown直接引用可能无法显示，但在浏览器中打开或许可以
            
            # 提取纯文本用于简单保存
            content_text = content_div.get_text('\n', strip=True)
            
            # 保留HTML用于高级保存
            content_html = str(content_div)
        else:
            content_text = ""
            content_html = ""

        return {
            'title': title,
            'author': author,
            'date': publish_date,
            'content_text': content_text,
            'content_html': content_html,
            'soup': soup  # 保留soup对象以便后续处理
        }

    def save_to_markdown(self, data, output_dir):
        """
        保存为Markdown文件
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        filename = re.sub(r'[\\/:*?"<>|]', '_', data['title']) + '.md'
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# {data['title']}\n\n")
            f.write(f"**作者**: {data['author']}  \n")
            f.write(f"**时间**: {data['date']}  \n\n")
            f.write("---\n\n")
            f.write(data['content_text'])
            
        print(f"已保存Markdown: {filepath}")
        return filepath

    def save_to_word(self, data, output_dir):
        """
        保存为Word文档 (简单版，仅文本)
        """
        if Document is None:
            print("未安装 python-docx 库，无法保存为 Word 文档")
            return None

        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        filename = re.sub(r'[\\/:*?"<>|]', '_', data['title']) + '.docx'
        filepath = os.path.join(output_dir, filename)
        
        doc = Document()
        doc.add_heading(data['title'], 0)
        
        p = doc.add_paragraph()
        p.add_run(f"作者: {data['author']}    ").bold = True
        p.add_run(f"时间: {data['date']}")
        
        # 简单处理正文：按段落添加
        # 这是一个简化处理，复杂的格式（图片、表格）需要更复杂的解析
        content = data['content_text']
        for paragraph in content.split('\n'):
            if paragraph.strip():
                doc.add_paragraph(paragraph.strip())
                
        doc.save(filepath)
        print(f"已保存Word: {filepath}")
        return filepath

def main():
    crawler = WeChatCrawler()
    
    # 示例URL (这里可以替换为您想爬取的文章链接)
    # 或者从命令行参数读取
    print("请输入微信文章链接 (输入 q 退出):")
    while True:
        url = input("> ").strip()
        if url.lower() == 'q':
            break
        if not url:
            continue
            
        if not url.startswith('http'):
            print("请输入有效的URL")
            continue
            
        html = crawler.fetch_article(url)
        if html:
            data = crawler.parse_article(html)
            if data:
                print(f"解析成功: {data['title']}")
                
                # 保存目录
                output_dir = "downloads"
                
                # 保存
                crawler.save_to_markdown(data, output_dir)
                crawler.save_to_word(data, output_dir)
                print("-" * 30)

if __name__ == "__main__":
    main()
