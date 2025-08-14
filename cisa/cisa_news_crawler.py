#!/usr/bin/env python3
"""
CISA 新闻爬虫程序
爬取 CISA 网站的当日以及前一天的新闻内容，输出为 Markdown 格式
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

class CISANewsCrawler:
    def __init__(self):
        self.base_url = "https://www.cisa.gov"
        self.news_url = "https://www.cisa.gov/news-events/news"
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
            r'(\w+)\s+(\d{1,2}),\s+(\d{4})',  # Aug 13, 2025
            r'(\d{4})-(\d{2})-(\d{2})',       # 2025-08-13
            r'(\d{1,2})/(\d{1,2})/(\d{4})',   # 8/13/2025
            r'(\d{1,2})-(\d{1,2})-(\d{4})',   # 8-13-2025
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

    def get_news_list(self) -> List[Dict]:
        """获取新闻列表"""
        soup = self.get_page_content(self.news_url)
        if not soup:
            logger.error("无法获取新闻页面")
            return []
        
        news_items = []
        
        # 查找新闻项目的多种可能选择器
        selectors = [
            '.view-content .views-row',
            '.news-item',
            '.field-content',
            'article',
            '.teaser'
        ]
        
        news_elements = []
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                news_elements = elements
                logger.info(f"找到 {len(elements)} 个新闻项目 (使用选择器: {selector})")
                break
        
        if not news_elements:
            # 尝试从主页获取新闻
            logger.info("尝试从主页获取新闻...")
            main_soup = self.get_page_content(self.base_url)
            if main_soup:
                # 查找新闻更新部分
                news_section = main_soup.find('h2', string=re.compile(r'News Updates', re.IGNORECASE))
                if news_section:
                    parent = news_section.find_parent()
                    if parent:
                        news_elements = parent.find_all(['div', 'article'], class_=re.compile(r'news|press|alert'))
        
        for element in news_elements:
            try:
                # 提取标题
                title_elem = element.find(['h2', 'h3', 'h4', 'a'])
                title = title_elem.get_text(strip=True) if title_elem else "未知标题"
                
                # 提取链接
                link_elem = element.find('a', href=True)
                link = ""
                if link_elem:
                    href = link_elem.get('href')
                    link = urljoin(self.base_url, href) if href else ""
                
                # 提取日期
                date_text = ""
                date_selectors = ['.date', '.field-date', '.published', '.post-date', 'time']
                for selector in date_selectors:
                    date_elem = element.select_one(selector)
                    if date_elem:
                        date_text = date_elem.get_text(strip=True)
                        break
                
                # 如果没有找到日期，尝试从文本中提取
                if not date_text:
                    text_content = element.get_text()
                    date_match = re.search(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}', text_content, re.IGNORECASE)
                    if date_match:
                        date_text = date_match.group()
                
                parsed_date = self.parse_date_from_text(date_text)
                
                # 提取摘要
                summary_elem = element.find(['p', '.summary', '.teaser', '.excerpt'])
                summary = summary_elem.get_text(strip=True) if summary_elem else ""
                
                # 提取类型
                type_elem = element.find(['.type', '.category', '.field-type'])
                news_type = type_elem.get_text(strip=True) if type_elem else "新闻"
                
                if title and title != "未知标题":
                    news_item = {
                        'title': title,
                        'link': link,
                        'date': parsed_date,
                        'date_text': date_text,
                        'summary': summary,
                        'type': news_type
                    }
                    news_items.append(news_item)
                    logger.info(f"找到新闻: {title} - {parsed_date or date_text}")
                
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
            '.field-body',
            '.content',
            '.field-content',
            'main',
            'article'
        ]
        
        content = ""
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # 移除脚本和样式
                for script in content_elem(["script", "style"]):
                    script.decompose()
                
                content = content_elem.get_text(separator='\n', strip=True)
                if len(content) > 100:  # 确保内容有意义
                    break
        
        news_item['content'] = content
        return news_item

    def filter_news_by_date(self, news_items: List[Dict]) -> List[Dict]:
        """按日期过滤新闻"""
        filtered_news = []
        
        for item in news_items:
            if item.get('date') in self.target_dates:
                filtered_news.append(item)
                logger.info(f"匹配日期的新闻: {item['title']} - {item['date']}")
        
        # 如果没有找到匹配日期的新闻，返回最近的几条
        if not filtered_news:
            logger.warning("没有找到匹配日期的新闻，返回最近的新闻")
            filtered_news = news_items[:10]  # 返回前10条
        
        return filtered_news

    def generate_markdown(self, news_items: List[Dict]) -> str:
        """生成Markdown格式的输出"""
        if not news_items:
            return "# CISA 新闻\n\n没有找到相关新闻。\n"
        
        markdown = f"# CISA 新闻爬取结果\n\n"
        markdown += f"**爬取时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        markdown += f"**目标日期**: {', '.join(self.target_dates)}\n\n"
        markdown += f"**找到新闻数量**: {len(news_items)}\n\n"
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
                
                if item.get('type'):
                    markdown += f"**类型**: {item['type']}\n\n"
                
                if item.get('date_text'):
                    markdown += f"**发布日期**: {item['date_text']}\n\n"
                
                if item.get('link'):
                    markdown += f"**链接**: [{item['link']}]({item['link']})\n\n"
                
                if item.get('summary'):
                    markdown += f"**摘要**: {item['summary']}\n\n"
                
                if item.get('content'):
                    content = item['content'][:1000]  # 限制内容长度
                    if len(item['content']) > 1000:
                        content += "..."
                    markdown += f"**内容**:\n\n{content}\n\n"
                
                markdown += "---\n\n"
        
        return markdown

    def crawl(self) -> str:
        """主爬取方法"""
        logger.info("开始爬取CISA新闻...")
        
        # 获取新闻列表
        news_items = self.get_news_list()
        logger.info(f"获取到 {len(news_items)} 条新闻")
        
        # 按日期过滤
        filtered_news = self.filter_news_by_date(news_items)
        logger.info(f"过滤后剩余 {len(filtered_news)} 条新闻")
        
        # 获取详细内容
        detailed_news = []
        for i, item in enumerate(filtered_news):
            logger.info(f"获取详细内容 ({i+1}/{len(filtered_news)}): {item['title']}")
            detailed_item = self.get_news_detail(item)
            detailed_news.append(detailed_item)
            time.sleep(1)  # 避免请求过于频繁
        
        # 生成Markdown
        markdown_output = self.generate_markdown(detailed_news)
        
        return markdown_output


def main():
    """主函数"""
    try:
        crawler = CISANewsCrawler()
        markdown_content = crawler.crawl()
        
        # 保存到文件
        output_file = f"cisa_news_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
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
