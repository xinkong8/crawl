#!/usr/bin/env python3
"""
Defense News 新闻爬虫程序
爬取 Defense News 网站的当日以及前一天的新闻内容，输出为 Markdown 格式
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import re
import time
import sys
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Optional
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DefenseNewsCrawler:
    def __init__(self):
        self.base_url = "https://www.defensenews.com"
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
            r'(\w+)\s+(\d{1,2}),?\s+(\d{4})',  # Aug 13, 2025 或 Aug 13 2025
            r'(\d{4})-(\d{2})-(\d{2})',       # 2025-08-13
            r'(\d{1,2})/(\d{1,2})/(\d{4})',   # 8/13/2025
            r'(\d{1,2})-(\d{1,2})-(\d{4})',   # 8-13-2025
            r'(\d{1,2})\s+hours?\s+ago',      # 6 hours ago
            r'(\d{1,2})\s+days?\s+ago',       # 2 days ago
        ]
        
        months = {
            'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3,
            'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6,
            'jul': 7, 'july': 7, 'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
            'oct': 10, 'october': 10, 'nov': 11, 'november': 11, 'dec': 12, 'december': 12
        }
        
        # 处理相对时间
        if 'hours ago' in date_text.lower():
            return datetime.now().strftime("%Y-%m-%d")
        elif 'day ago' in date_text.lower() or '1 days ago' in date_text.lower():
            return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        elif 'days ago' in date_text.lower():
            match = re.search(r'(\d+)\s+days?\s+ago', date_text.lower())
            if match:
                days = int(match.group(1))
                return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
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

    def get_news_list(self) -> List[Dict]:
        """获取新闻列表"""
        soup = self.get_page_content(self.base_url)
        if not soup:
            logger.error("无法获取主页")
            return []
        
        news_items = []
        
        # Defense News 网站的新闻项目选择器
        selectors = [
            'article',
            '.story-item',
            '.headline',
            '.story',
            '.post',
            '.news-item',
            'h2 a, h3 a, h4 a, h5 a, h6 a',  # 标题链接
        ]
        
        news_elements = []
        
        # 尝试不同的选择器
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                news_elements = elements
                logger.info(f"找到 {len(elements)} 个新闻项目 (使用选择器: {selector})")
                break
        
        # 如果没找到，尝试查找包含新闻的容器
        if not news_elements:
            # 查找可能包含新闻的div
            content_divs = soup.find_all('div', class_=re.compile(r'story|news|article|content|main', re.I))
            for div in content_divs:
                links = div.find_all('a', href=True)
                if len(links) > 5:  # 如果包含多个链接，可能是新闻列表
                    news_elements = links
                    logger.info(f"从内容区域找到 {len(links)} 个链接")
                    break
        
        # 如果还是没找到，获取所有链接
        if not news_elements:
            all_links = soup.find_all('a', href=True)
            news_elements = [link for link in all_links if link.get_text(strip=True)]
            logger.info(f"获取所有链接: {len(news_elements)} 个")
        
        for element in news_elements:
            try:
                # 提取标题和链接
                if element.name == 'a':
                    # 如果元素本身就是链接
                    title = element.get_text(strip=True)
                    href = element.get('href')
                    link = urljoin(self.base_url, href) if href else ""
                    
                    # 查找父元素中的日期信息
                    parent = element.find_parent()
                    date_text = ""
                    if parent:
                        # 查找时间元素
                        time_elem = parent.find('time')
                        if time_elem:
                            date_text = time_elem.get('datetime') or time_elem.get_text(strip=True)
                        
                        # 查找包含日期的文本
                        if not date_text:
                            text_content = parent.get_text()
                            date_match = re.search(r'(\d+)\s+(hours?|days?)\s+ago', text_content, re.IGNORECASE)
                            if date_match:
                                date_text = date_match.group()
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
                    time_elem = element.find('time')
                    if time_elem:
                        date_text = time_elem.get('datetime') or time_elem.get_text(strip=True)
                    
                    # 如果没找到时间元素，从文本中提取
                    if not date_text:
                        text_content = element.get_text()
                        date_match = re.search(r'(\d+)\s+(hours?|days?)\s+ago', text_content, re.IGNORECASE)
                        if date_match:
                            date_text = date_match.group()
                
                # 过滤无效的标题和链接
                if not title or len(title) < 10:
                    continue
                    
                if not link or not link.startswith('http'):
                    continue
                
                # 过滤非新闻链接
                skip_patterns = [
                    r'/subscribe', r'/newsletter', r'/event', r'/video', r'/podcast',
                    r'/about', r'/contact', r'/privacy', r'/terms', r'/careers',
                    r'/advertise', r'#', r'javascript:', r'mailto:'
                ]
                
                if any(re.search(pattern, link, re.I) for pattern in skip_patterns):
                    continue
                
                parsed_date = self.parse_date_from_text(date_text)
                
                # 提取摘要（如果有）
                summary = ""
                if element.name != 'a':
                    summary_elem = element.find(['p', '.summary', '.excerpt', '.description'])
                    if summary_elem:
                        summary = summary_elem.get_text(strip=True)
                
                # 提取分类
                category = ""
                category_elem = element.find(['.category', '.section', '.tag'])
                if category_elem:
                    category = category_elem.get_text(strip=True)
                
                news_item = {
                    'title': title,
                    'link': link,
                    'date': parsed_date,
                    'date_text': date_text,
                    'summary': summary,
                    'category': category
                }
                
                news_items.append(news_item)
                logger.info(f"找到新闻: {title[:50]}... - {parsed_date or date_text}")
                
            except Exception as e:
                logger.warning(f"解析新闻项目时出错: {e}")
                continue
        
        # 去重
        seen_links = set()
        unique_news = []
        for item in news_items:
            if item['link'] not in seen_links:
                seen_links.add(item['link'])
                unique_news.append(item)
        
        logger.info(f"去重后剩余 {len(unique_news)} 条新闻")
        return unique_news

    def get_news_detail(self, news_item: Dict) -> Dict:
        """获取新闻详细内容"""
        if not news_item.get('link'):
            return news_item
        
        soup = self.get_page_content(news_item['link'])
        if not soup:
            return news_item
        
        # 提取正文内容
        content_selectors = [
            '.article-body',
            '.story-body',
            '.content',
            '.post-content',
            'main article',
            '.entry-content',
            '[data-module="ArticleBody"]'
        ]
        
        content = ""
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # 移除脚本、样式和广告
                for unwanted in content_elem(["script", "style", "aside", ".ad", ".advertisement"]):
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
        
        # 提取作者信息
        author = ""
        author_selectors = ['.author', '.byline', '[rel="author"]', '.writer']
        for selector in author_selectors:
            author_elem = soup.select_one(selector)
            if author_elem:
                author = author_elem.get_text(strip=True)
                break
        
        # 提取发布时间
        if not news_item.get('date'):
            time_elem = soup.find('time')
            if time_elem:
                datetime_attr = time_elem.get('datetime')
                if datetime_attr:
                    try:
                        # 解析ISO格式的日期
                        dt = datetime.fromisoformat(datetime_attr.replace('Z', '+00:00'))
                        news_item['date'] = dt.strftime("%Y-%m-%d")
                    except:
                        pass
        
        news_item['content'] = content
        news_item['author'] = author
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
            filtered_news = sorted_news[:15]  # 返回前15条
        
        return filtered_news

    def generate_markdown(self, news_items: List[Dict]) -> str:
        """生成Markdown格式的输出"""
        if not news_items:
            return "# Defense News 新闻\n\n没有找到相关新闻。\n"
        
        markdown = f"# Defense News 新闻爬取结果\n\n"
        markdown += f"**爬取时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        markdown += f"**目标日期**: {', '.join(self.target_dates)}\n\n"
        markdown += f"**找到新闻数量**: {len(news_items)}\n\n"
        markdown += f"**网站**: [Defense News](https://www.defensenews.com/)\n\n"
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
            markdown += f"## {date}\n\n"
            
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
        logger.info("开始爬取Defense News新闻...")
        
        # 获取新闻列表
        news_items = self.get_news_list()
        logger.info(f"获取到 {len(news_items)} 条新闻")
        
        # 按日期过滤
        filtered_news = self.filter_news_by_date(news_items)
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
        crawler = DefenseNewsCrawler()
        markdown_content = crawler.crawl()
        
        # 保存到文件
        output_file = f"defensenews_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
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
