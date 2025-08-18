#!/usr/bin/env python3
"""
Rigetti 投资者新闻爬虫程序
爬取 Rigetti 投资者新闻页面的当日以及前一天的新闻内容，输出为 Markdown 格式
具有去重功能，确保不会重复抓取相同的新闻
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import re
import time
import sys
import hashlib
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Optional, Set
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RigettiNewsCrawler:
    def __init__(self):
        self.base_url = "https://investors.rigetti.com"
        self.news_url = "https://investors.rigetti.com/news-events/news-releases"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # 目标日期：今天和昨天
        today = datetime.now()
        self.target_dates = [
            today.strftime("%Y-%m-%d"),
            (today - timedelta(days=1)).strftime("%Y-%m-%d")
        ]
        
        # 用于去重的集合
        self.seen_urls: Set[str] = set()
        self.seen_titles: Set[str] = set()
        self.seen_content_hashes: Set[str] = set()
        
        logger.info(f"目标日期: {self.target_dates}")

    def get_page_content(self, url: str, max_retries: int = 3) -> Optional[BeautifulSoup]:
        """获取页面内容"""
        for attempt in range(max_retries):
            try:
                logger.info(f"正在获取页面: {url} (尝试 {attempt + 1}/{max_retries})")
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                return soup
                
            except requests.RequestException as e:
                logger.warning(f"获取页面失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                else:
                    logger.error(f"获取页面最终失败: {url}")
                    return None
    
    def parse_date_from_text(self, date_text: str) -> Optional[str]:
        """从文本中解析日期"""
        if not date_text:
            return None
        
        # 清理文本
        date_text = date_text.strip()
        
        # 尝试匹配各种日期格式
        date_patterns = [
            r'(\w+)\s+(\d{1,2}),?\s+(\d{4})',  # Aug 12, 2025 或 August 12 2025
            r'(\d{4})-(\d{2})-(\d{2})',       # 2025-08-12
            r'(\d{1,2})/(\d{1,2})/(\d{4})',   # 8/12/2025
            r'(\d{1,2})-(\d{1,2})-(\d{4})',   # 8-12-2025
        ]
        
        months = {
            'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3,
            'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6,
            'jul': 7, 'july': 7, 'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
            'oct': 10, 'october': 10, 'nov': 11, 'november': 11, 'dec': 12, 'december': 12
        }
        
        for pattern in date_patterns:
            match = re.search(pattern, date_text, re.IGNORECASE)
            if match:
                try:
                    if pattern == date_patterns[0]:  # Month Day, Year
                        month_name, day, year = match.groups()
                        month = months.get(month_name.lower())
                        if month:
                            return f"{year}-{month:02d}-{int(day):02d}"
                    elif pattern == date_patterns[1]:  # YYYY-MM-DD
                        year, month, day = match.groups()
                        return f"{year}-{month}-{day}"
                    else:  # MM/DD/YYYY or MM-DD-YYYY
                        month, day, year = match.groups()
                        return f"{year}-{int(month):02d}-{int(day):02d}"
                except (ValueError, TypeError):
                    continue
        
        return None

    def generate_content_hash(self, title: str, content: str = "") -> str:
        """生成内容哈希用于去重"""
        combined = f"{title.lower().strip()}{content[:200].lower().strip()}"
        return hashlib.md5(combined.encode('utf-8')).hexdigest()

    def is_duplicate(self, news_item: Dict) -> bool:
        """检查是否重复"""
        url = news_item.get('link', '')
        title = news_item.get('title', '').lower().strip()
        content = news_item.get('summary', '')
        
        # 检查URL重复
        if url and url in self.seen_urls:
            return True
        
        # 检查标题重复
        if title and title in self.seen_titles:
            return True
        
        # 检查内容哈希重复
        content_hash = self.generate_content_hash(title, content)
        if content_hash in self.seen_content_hashes:
            return True
        
        return False

    def mark_as_seen(self, news_item: Dict):
        """标记为已见过"""
        url = news_item.get('link', '')
        title = news_item.get('title', '').lower().strip()
        content = news_item.get('summary', '')
        
        if url:
            self.seen_urls.add(url)
        if title:
            self.seen_titles.add(title)
        
        content_hash = self.generate_content_hash(title, content)
        self.seen_content_hashes.add(content_hash)

    def get_news_from_releases_page(self, page: int = 1) -> List[Dict]:
        """从新闻发布页面获取新闻列表"""
        if page > 1:
            url = f"{self.news_url}?page={page}"
        else:
            url = self.news_url
            
        soup = self.get_page_content(url)
        if not soup:
            logger.error(f"无法获取新闻发布页面: {url}")
            return []
        
        news_items = []
        
        # Rigetti 投资者新闻页面的新闻项目选择器
        selectors = [
            '.news-item',
            '.press-release',
            '.release-item',
            'article',
            '.post',
            '.entry',
        ]
        
        news_elements = []
        
        # 尝试不同的选择器
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                news_elements = elements
                logger.info(f"从页面找到 {len(elements)} 个新闻项目 (使用选择器: {selector})")
                break
        
        # 如果没找到，尝试查找包含新闻的容器
        if not news_elements:
            # 查找可能包含新闻的div或其他容器
            content_divs = soup.find_all(['div', 'section'], class_=re.compile(r'news|press|release|content|entry|item', re.I))
            for div in content_divs:
                # 查找日期和标题的组合
                date_elems = div.find_all(string=re.compile(r'\w+\s+\d{1,2},\s+\d{4}'))
                if date_elems:
                    news_elements.append(div)
            
            if news_elements:
                logger.info(f"从内容区域找到 {len(news_elements)} 个可能的新闻项目")
        
        # 如果仍然没找到，尝试直接从页面文本中提取
        if not news_elements:
            # 查找所有包含日期的文本块
            all_text_elements = soup.find_all(string=re.compile(r'\w+\s+\d{1,2},\s+\d{4}'))
            for text_elem in all_text_elements:
                parent = text_elem.parent
                if parent and parent.name:
                    news_elements.append(parent)
            
            # 去重
            seen_parents = set()
            unique_elements = []
            for elem in news_elements:
                if elem not in seen_parents:
                    seen_parents.add(elem)
                    unique_elements.append(elem)
            news_elements = unique_elements
            
            if news_elements:
                logger.info(f"从文本中找到 {len(news_elements)} 个包含日期的元素")
        
        return self.extract_news_from_elements(news_elements)

    def extract_news_from_elements(self, elements) -> List[Dict]:
        """从HTML元素中提取新闻信息"""
        news_items = []
        
        for element in elements:
            try:
                # 查找日期
                date_text = ""
                date_patterns = [
                    r'(\w+)\s+(\d{1,2}),\s+(\d{4})',  # Aug 12, 2025
                ]
                
                # 从元素文本中查找日期
                element_text = element.get_text()
                for pattern in date_patterns:
                    match = re.search(pattern, element_text)
                    if match:
                        date_text = match.group()
                        break
                
                if not date_text:
                    continue  # 如果没有日期，跳过这个元素
                
                # 查找标题 - 通常是最长的文本或链接文本
                title = ""
                title_candidates = []
                
                # 查找链接文本
                links = element.find_all('a', href=True)
                for link in links:
                    link_text = link.get_text(strip=True)
                    if len(link_text) > 20:  # 标题通常比较长
                        title_candidates.append((link_text, link.get('href')))
                
                # 如果没有找到合适的链接，查找其他文本
                if not title_candidates:
                    text_parts = element_text.split('\n')
                    for part in text_parts:
                        part = part.strip()
                        if len(part) > 20 and date_text not in part:
                            title_candidates.append((part, ""))
                
                if not title_candidates:
                    continue
                
                # 选择最长的文本作为标题
                title_candidates.sort(key=lambda x: len(x[0]), reverse=True)
                title, href = title_candidates[0]
                
                # 构建完整链接
                link = urljoin(self.base_url, href) if href else ""
                
                # 查找摘要 - 通常是标题之后的文本
                summary = ""
                remaining_text = element_text.replace(title, "").replace(date_text, "").strip()
                if remaining_text and len(remaining_text) > 50:
                    # 取前200个字符作为摘要
                    summary = remaining_text[:200].strip()
                    if len(remaining_text) > 200:
                        summary += "..."
                
                parsed_date = self.parse_date_from_text(date_text)
                
                news_item = {
                    'title': title,
                    'link': link,
                    'date': parsed_date,
                    'date_text': date_text,
                    'summary': summary,
                    'author': "",  # 投资者新闻通常没有作者
                    'category': "Investor News"
                }
                
                # 检查是否重复
                if not self.is_duplicate(news_item):
                    news_items.append(news_item)
                    self.mark_as_seen(news_item)
                    logger.info(f"找到新闻: {title[:50]}... - {parsed_date or date_text}")
                else:
                    logger.info(f"跳过重复新闻: {title[:50]}...")
                
            except Exception as e:
                logger.warning(f"解析新闻项目时出错: {e}")
                continue
        
        return news_items

    def get_news_detail(self, news_item: Dict) -> Dict:
        """获取新闻详细内容"""
        if not news_item.get('link'):
            return news_item
        
        soup = self.get_page_content(news_item['link'])
        if not soup:
            return news_item
        
        # 提取正文内容
        content_selectors = [
            '.press-release-content',
            '.news-content',
            '.content',
            '.article-content',
            '.post-content',
            'main',
            '.single-content',
        ]
        
        content = ""
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # 移除脚本、样式和广告
                for unwanted in content_elem(["script", "style", "aside", ".ad", ".advertisement", ".social-share"]):
                    unwanted.decompose()
                
                content = content_elem.get_text(separator='\n', strip=True)
                if len(content) > 100:  # 确保内容有意义
                    break
        
        # 如果没找到主要内容，尝试获取段落
        if not content or len(content) < 100:
            paragraphs = soup.find_all('p')
            content_parts = []
            for p in paragraphs:
                text = p.get_text(strip=True)
                if len(text) > 20:  # 过滤短段落
                    content_parts.append(text)
            content = '\n\n'.join(content_parts)
        
        # 提取更多元信息
        # 查找PDF链接
        pdf_link = ""
        pdf_elem = soup.find('a', string=re.compile(r'PDF', re.I))
        if pdf_elem and pdf_elem.get('href'):
            pdf_link = urljoin(self.base_url, pdf_elem.get('href'))
        
        news_item['content'] = content
        news_item['pdf_link'] = pdf_link
        return news_item

    def filter_news_by_date(self, news_items: List[Dict]) -> List[Dict]:
        """按日期过滤新闻"""
        filtered_news = []
        
        for item in news_items:
            if item.get('date') in self.target_dates:
                filtered_news.append(item)
                logger.info(f"匹配日期的新闻: {item['title'][:50]}... - {item['date']}")
        
        # 如果没有找到匹配日期的新闻，返回最近的几条
        if not filtered_news:
            logger.warning("没有找到匹配日期的新闻，返回最近的新闻")
            # 按日期排序，取最新的
            sorted_news = sorted(news_items, key=lambda x: x.get('date', ''), reverse=True)
            filtered_news = sorted_news[:10]  # 返回前10条
        
        return filtered_news

    def generate_markdown(self, news_items: List[Dict]) -> str:
        """生成Markdown格式的输出"""
        if not news_items:
            return "# Rigetti 投资者新闻\n\n没有找到相关新闻。\n"
        
        markdown = f"# Rigetti 投资者新闻爬取结果\n\n"
        markdown += f"**爬取时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        markdown += f"**目标日期**: {', '.join(self.target_dates)}\n\n"
        markdown += f"**找到新闻数量**: {len(news_items)} (已去重)\n\n"
        markdown += f"**网站**: [Rigetti 投资者新闻](https://investors.rigetti.com/news-events/news-releases)\n\n"
        markdown += "---\n\n"
        
        # 按日期分组
        date_groups = {}
        for item in news_items:
            date_key = item.get('date', '未知日期')
            if date_key not in date_groups:
                date_groups[date_key] = []
            date_groups[date_key].append(item)
        
        # 按日期排序（最新的在前）
        sorted_dates = sorted(date_groups.keys(), reverse=True)
        
        for date in sorted_dates:
            items = date_groups[date]
            markdown += f"## {date} ({len(items)} 条新闻)\n\n"
            
            for i, item in enumerate(items, 1):
                markdown += f"### {i}. {item['title']}\n\n"
                
                if item.get('category'):
                    markdown += f"**分类**: {item['category']}\n\n"
                
                if item.get('date_text'):
                    markdown += f"**发布时间**: {item['date_text']}\n\n"
                
                if item.get('link'):
                    markdown += f"**链接**: [{item['link']}]({item['link']})\n\n"
                
                if item.get('pdf_link'):
                    markdown += f"**PDF版本**: [{item['pdf_link']}]({item['pdf_link']})\n\n"
                
                if item.get('summary'):
                    markdown += f"**摘要**: {item['summary']}\n\n"
                
                if item.get('content'):
                    content = item['content'][:2000]  # 限制内容长度
                    if len(item['content']) > 2000:
                        content += "..."
                    markdown += f"**内容**:\n\n{content}\n\n"
                
                markdown += "---\n\n"
        
        return markdown

    def crawl(self) -> str:
        """主爬取方法"""
        logger.info("开始爬取Rigetti投资者新闻...")
        
        all_news = []
        
        # 从新闻发布页面获取新闻（多页）
        for page in range(1, 3):  # 爬取前2页
            page_news = self.get_news_from_releases_page(page)
            all_news.extend(page_news)
            logger.info(f"从第{page}页获取到 {len(page_news)} 条新闻")
            if not page_news:  # 如果没有更多新闻，停止翻页
                break
            time.sleep(1)  # 避免请求过于频繁
        
        logger.info(f"总共获取到 {len(all_news)} 条新闻（已去重）")
        
        # 按日期过滤
        filtered_news = self.filter_news_by_date(all_news)
        logger.info(f"过滤后剩余 {len(filtered_news)} 条新闻")
        
        # 获取详细内容
        detailed_news = []
        for i, item in enumerate(filtered_news):
            logger.info(f"获取详细内容 ({i+1}/{len(filtered_news)}): {item['title'][:50]}...")
            detailed_item = self.get_news_detail(item)
            detailed_news.append(detailed_item)
            time.sleep(1)  # 避免请求过于频繁
        
        # 生成Markdown
        markdown_output = self.generate_markdown(detailed_news)
        
        return markdown_output


def main():
    """主函数"""
    try:
        crawler = RigettiNewsCrawler()
        markdown_content = crawler.crawl()
        
        # 保存到文件
        output_file = f"rigetti_news_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        logger.info(f"结果已保存到: {output_file}")
        print(f"\n结果已保存到: {output_file}")
        print("\n" + "="*50)
        print(markdown_content)
        
    except KeyboardInterrupt:
        logger.info("用户中断程序")
        sys.exit(0)
    except Exception as e:
        logger.error(f"程序执行出错: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
