#!/usr/bin/env python3
"""
The Register 新闻爬虫程序
爬取 The Register 网站的当日以及前一天的新闻内容，输出为 Markdown 格式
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

class TheRegisterCrawler:
    def __init__(self):
        self.base_url = "https://www.theregister.com"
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
        if not date_text or not isinstance(date_text, str):
            return None
        
        # 清理文本
        date_text = date_text.strip()
        if not date_text:
            return None
        
        # 尝试匹配各种日期格式
        date_patterns = [
            r'(\d{1,2})\s+(\w+)\s+(\d{4})',   # 14 Aug 2025
            r'(\w+)\s+(\d{1,2}),?\s+(\d{4})', # August 14, 2025 或 August 14 2025
            r'(\d{4})-(\d{2})-(\d{2})',       # 2025-08-14
            r'(\d{1,2})/(\d{1,2})/(\d{4})',   # 8/14/2025
            r'(\d{1,2})-(\d{1,2})-(\d{4})',   # 8-14-2025
        ]
        
        months = {
            'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3,
            'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6,
            'jul': 7, 'july': 7, 'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
            'oct': 10, 'october': 10, 'nov': 11, 'november': 11, 'dec': 12, 'december': 12
        }
        
        for pattern in date_patterns:
            try:
                match = re.search(pattern, date_text, re.IGNORECASE)
                if match:
                    if pattern == date_patterns[0]:  # 14 Aug 2025
                        day, month_name, year = match.groups()
                        month = months.get(month_name.lower())
                        if month and 1 <= int(day) <= 31 and int(year) > 1900:
                            return f"{year}-{month:02d}-{int(day):02d}"
                    elif pattern == date_patterns[1]:  # August 14, 2025
                        month_name, day, year = match.groups()
                        month = months.get(month_name.lower())
                        if month and 1 <= int(day) <= 31 and int(year) > 1900:
                            return f"{year}-{month:02d}-{int(day):02d}"
                    elif pattern == date_patterns[2]:  # YYYY-MM-DD
                        year, month, day = match.groups()
                        if 1 <= int(month) <= 12 and 1 <= int(day) <= 31 and int(year) > 1900:
                            return f"{year}-{month}-{day}"
                    else:  # MM/DD/YYYY or MM-DD-YYYY
                        month, day, year = match.groups()
                        if 1 <= int(month) <= 12 and 1 <= int(day) <= 31 and int(year) > 1900:
                            return f"{year}-{int(month):02d}-{int(day):02d}"
            except (ValueError, TypeError, AttributeError) as e:
                logger.debug(f"日期解析错误: {e}, 文本: {date_text}")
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

    def get_news_from_homepage(self) -> List[Dict]:
        """从主页获取新闻列表"""
        soup = self.get_page_content(self.base_url)
        if not soup:
            logger.error("无法获取主页")
            return []
        
        news_items = []
        
        # The Register 网站的新闻项目选择器
        selectors = [
            'article',
            '.story',
            '.post',
            '.entry',
            '.news-item',
            'h1 a, h2 a, h3 a, h4 a',  # 标题链接
        ]
        
        news_elements = []
        
        # 尝试不同的选择器
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                news_elements = elements
                logger.info(f"从主页找到 {len(elements)} 个新闻项目 (使用选择器: {selector})")
                break
        
        # 如果没找到，尝试查找包含新闻的容器
        if not news_elements:
            # 查找可能包含新闻的div
            content_divs = soup.find_all('div', class_=re.compile(r'story|news|article|content|entry|post', re.I))
            for div in content_divs:
                links = div.find_all('a', href=True)
                if len(links) > 3:  # 如果包含多个链接，可能是新闻列表
                    news_elements.extend(links)
            
            if news_elements:
                logger.info(f"从内容区域找到 {len(news_elements)} 个链接")
        
        return self.extract_news_from_elements(news_elements)

    def get_news_from_sections(self) -> List[Dict]:
        """从分类页面获取新闻"""
        section_urls = [
            f"{self.base_url}/security/",
            f"{self.base_url}/offprem/",
            f"{self.base_url}/onprem/",
            f"{self.base_url}/software/",
            f"{self.base_url}/offbeat/",
        ]
        
        all_news = []
        
        for section_url in section_urls:
            logger.info(f"正在获取分类页面: {section_url}")
            soup = self.get_page_content(section_url)
            if soup:
                elements = soup.select('article, .story, .post, .entry, h1 a, h2 a, h3 a')
                news_items = self.extract_news_from_elements(elements)
                all_news.extend(news_items)
                time.sleep(1)  # 避免请求过于频繁
        
        return all_news

    def extract_news_from_elements(self, elements) -> List[Dict]:
        """从HTML元素中提取新闻信息"""
        news_items = []
        
        for element in elements:
            try:
                # 提取标题和链接
                if element.name == 'a':
                    # 如果元素本身就是链接
                    title = element.get_text(strip=True)
                    href = element.get('href')
                    link = urljoin(self.base_url, href) if href else ""
                    
                    # 查找父元素中的日期和摘要信息
                    parent = element.find_parent()
                    date_text = ""
                    summary = ""
                    author = ""
                    category = ""
                    
                    if parent:
                        # 查找时间元素
                        time_elem = parent.find(['time', '.date', '.publish-time', '.post-date'])
                        if time_elem:
                            date_text = time_elem.get('datetime') or time_elem.get_text(strip=True)
                        
                        # 查找作者
                        author_elem = parent.find(['.author', '.byline', '[rel="author"]', '.writer'])
                        if author_elem:
                            author = author_elem.get_text(strip=True)
                            # 清理作者名称中的多余字符
                            author = re.sub(r'^By\s+|\s+-\s+.*$', '', author, flags=re.IGNORECASE)
                        
                        # 查找摘要
                        summary_elem = parent.find(['p', '.excerpt', '.summary', '.description'])
                        if summary_elem:
                            summary = summary_elem.get_text(strip=True)
                        
                        # 查找分类
                        category_elem = parent.find(['.category', '.tag', '.label', '.section'])
                        if category_elem:
                            category = category_elem.get_text(strip=True)
                else:
                    # 如果是其他元素，查找其中的链接
                    link_elem = element.find('a', href=True)
                    if not link_elem:
                        continue
                    
                    title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']) or link_elem
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    href = link_elem.get('href')
                    link = urljoin(self.base_url, href) if href else ""
                    
                    # 查找日期
                    date_text = ""
                    time_elem = element.find(['time', '.date', '.publish-time', '.post-date'])
                    if time_elem:
                        date_text = time_elem.get('datetime') or time_elem.get_text(strip=True)
                    
                    # 如果没有找到时间元素，查找包含日期的文本
                    if not date_text:
                        text_content = element.get_text()
                        date_match = re.search(r'(\d{1,2})\s+(\w+)\s+(\d{4})', text_content)
                        if date_match:
                            date_text = date_match.group()
                    
                    # 查找作者
                    author = ""
                    author_elem = element.find(['.author', '.byline', '[rel="author"]', '.writer'])
                    if author_elem:
                        author = author_elem.get_text(strip=True)
                        # 清理作者名称中的多余字符
                        author = re.sub(r'^By\s+|\s+-\s+.*$', '', author, flags=re.IGNORECASE)
                    
                    # 查找摘要
                    summary = ""
                    summary_elem = element.find(['p', '.excerpt', '.summary', '.description'])
                    if summary_elem:
                        summary = summary_elem.get_text(strip=True)
                    
                    # 查找分类
                    category = ""
                    category_elem = element.find(['.category', '.tag', '.label', '.section'])
                    if category_elem:
                        category = category_elem.get_text(strip=True)
                
                # 过滤无效的标题和链接
                if not title or len(title) < 10:
                    continue
                    
                if not link or not link.startswith('http'):
                    continue
                
                # 过滤非新闻链接
                skip_patterns = [
                    r'/whitepapers/', r'/webinars/', r'/events/', r'/newsletters/',
                    r'/about/', r'/contact/', r'/privacy/', r'/terms/',
                    r'/advertise/', r'/jobs/', r'/vendor-voice/',
                    r'#', r'javascript:', r'mailto:'
                ]
                
                if any(re.search(pattern, link, re.I) for pattern in skip_patterns):
                    continue
                
                # 如果没有找到日期，尝试从URL或其他地方推断
                parsed_date = self.parse_date_from_text(date_text) if date_text else None
                if not parsed_date and link:
                    # 尝试从URL中提取日期
                    url_date_match = re.search(r'/(\d{4})/(\d{2})/(\d{2})/', link)
                    if url_date_match:
                        year, month, day = url_date_match.groups()
                        parsed_date = f"{year}-{month}-{day}"
                
                news_item = {
                    'title': title,
                    'link': link,
                    'date': parsed_date,
                    'date_text': date_text,
                    'summary': summary,
                    'author': author,
                    'category': category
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
            '.body',
            '.article-body',
            '.story-body',
            '.content',
            '.post-content',
            'main article',
            '.single-content',
            '[data-module="ArticleBody"]'
        ]
        
        content = ""
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # 移除脚本、样式和广告
                for unwanted in content_elem(["script", "style", "aside", ".ad", ".advertisement", ".related", ".social-share", ".comment"]):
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
        if not news_item.get('author'):
            author_selectors = ['.author', '.byline', '[rel="author"]', '.post-author', '.writer']
            for selector in author_selectors:
                author_elem = soup.select_one(selector)
                if author_elem:
                    author = author_elem.get_text(strip=True)
                    # 清理作者名称中的多余字符
                    news_item['author'] = re.sub(r'^By\s+|\s+-\s+.*$', '', author, flags=re.IGNORECASE)
                    break
        
        # 提取发布时间
        if not news_item.get('date'):
            time_selectors = ['time', '.date', '.publish-time', '.post-date']
            for selector in time_selectors:
                time_elem = soup.select_one(selector)
                if time_elem:
                    datetime_attr = time_elem.get('datetime')
                    if datetime_attr:
                        try:
                            # 解析ISO格式的日期
                            dt = datetime.fromisoformat(datetime_attr.replace('Z', '+00:00'))
                            news_item['date'] = dt.strftime("%Y-%m-%d")
                            break
                        except:
                            pass
                    
                    # 尝试从文本中解析日期
                    date_text = time_elem.get_text(strip=True)
                    parsed_date = self.parse_date_from_text(date_text)
                    if parsed_date:
                        news_item['date'] = parsed_date
                        break
        
        # 提取分类/标签
        if not news_item.get('category'):
            category_selectors = ['.category', '.tag', '.label', '.section', '.post-category', '.entry-category']
            for selector in category_selectors:
                category_elem = soup.select_one(selector)
                if category_elem:
                    news_item['category'] = category_elem.get_text(strip=True)
                    break
        
        news_item['content'] = content
        return news_item

    def filter_news_by_date(self, news_items: List[Dict]) -> List[Dict]:
        """按日期过滤新闻"""
        filtered_news = []
        
        for item in news_items:
            item_date = item.get('date')
            if item_date and item_date in self.target_dates:
                filtered_news.append(item)
                logger.info(f"匹配日期的新闻: {item['title'][:50]}... - {item_date}")
        
        # 如果没有找到匹配日期的新闻，返回最近的几条
        if not filtered_news:
            logger.warning("没有找到匹配日期的新闻，返回最近的新闻")
            # 按日期排序，取最新的（过滤掉没有日期的项目）
            items_with_date = [item for item in news_items if item.get('date')]
            if items_with_date:
                sorted_news = sorted(items_with_date, key=lambda x: x.get('date', ''), reverse=True)
                filtered_news = sorted_news[:20]  # 返回前20条
            else:
                # 如果都没有日期，返回前20条
                filtered_news = news_items[:20]
        
        return filtered_news

    def generate_markdown(self, news_items: List[Dict]) -> str:
        """生成Markdown格式的输出"""
        if not news_items:
            return "# The Register 新闻\n\n没有找到相关新闻。\n"
        
        markdown = f"# The Register 新闻爬取结果\n\n"
        markdown += f"**爬取时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        markdown += f"**目标日期**: {', '.join(self.target_dates)}\n\n"
        markdown += f"**找到新闻数量**: {len(news_items)} (已去重)\n\n"
        markdown += f"**网站**: [The Register](https://www.theregister.com/)\n\n"
        markdown += "---\n\n"
        
        # 按日期分组
        date_groups = {}
        for item in news_items:
            date_key = item.get('date') or '未知日期'
            if date_key not in date_groups:
                date_groups[date_key] = []
            date_groups[date_key].append(item)
        
        # 按日期排序（最新的在前）- 处理None值
        def date_sort_key(date_str):
            if date_str == '未知日期' or not date_str:
                return '0000-00-00'  # 将未知日期排到最后
            return date_str
        
        sorted_dates = sorted(date_groups.keys(), key=date_sort_key, reverse=True)
        
        for date in sorted_dates:
            items = date_groups[date]
            markdown += f"## {date} ({len(items)} 条新闻)\n\n"
            
            for i, item in enumerate(items, 1):
                markdown += f"### {i}. {item['title']}\n\n"
                
                if item.get('category'):
                    markdown += f"**分类**: {item['category']}\n\n"
                
                if item.get('author'):
                    markdown += f"**作者**: {item['author']}\n\n"
                
                if item.get('date_text'):
                    markdown += f"**发布时间**: {item['date_text']}\n\n"
                
                if item.get('link'):
                    markdown += f"**链接**: [{item['link']}]({item['link']})\n\n"
                
                if item.get('summary'):
                    markdown += f"**摘要**: {item['summary']}\n\n"
                
                if item.get('content'):
                    content = item['content'][:1500]  # 限制内容长度
                    if len(item['content']) > 1500:
                        content += "..."
                    markdown += f"**内容**:\n\n{content}\n\n"
                
                markdown += "---\n\n"
        
        return markdown

    def crawl(self) -> str:
        """主爬取方法"""
        logger.info("开始爬取The Register新闻...")
        
        all_news = []
        
        # 从主页获取新闻
        homepage_news = self.get_news_from_homepage()
        all_news.extend(homepage_news)
        logger.info(f"从主页获取到 {len(homepage_news)} 条新闻")
        
        # 从分类页面获取新闻
        section_news = self.get_news_from_sections()
        all_news.extend(section_news)
        logger.info(f"从分类页面获取到 {len(section_news)} 条新闻")
        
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
        crawler = TheRegisterCrawler()
        markdown_content = crawler.crawl()
        
        # 保存到文件
        output_file = f"theregister_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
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
