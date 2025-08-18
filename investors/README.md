# Rigetti 投资者新闻爬虫

这是一个用于爬取 [Rigetti 投资者新闻](https://investors.rigetti.com/news-events/news-releases) 页面的Python程序，具有强大的去重功能。

## 功能特点

- 🚀 自动爬取Rigetti投资者新闻页面的最新新闻内容
- 📅 支持获取当日和前一天的新闻
- 🔄 **强大的去重功能**：基于URL、标题和内容哈希的三重去重机制
- 📝 输出格式化的Markdown文件
- 🛡️ 包含错误处理和重试机制
- 🎯 智能识别新闻内容和日期信息
- 📊 多页面爬取支持
- 📄 自动提取PDF链接

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 直接运行

```bash
cd investors
python rigetti_news_crawler.py
```

程序将自动：
1. 访问Rigetti投资者新闻页面
2. 获取当日和前一天的新闻列表（支持多页）
3. 使用三重去重机制确保无重复
4. 抓取每条新闻的详细内容
5. 提取PDF链接（如果有）
6. 生成Markdown格式的报告
7. 保存到以时间戳命名的文件中

### 输出文件

程序会生成类似 `rigetti_news_20250814_143022.md` 的文件，包含：
- 爬取时间和目标日期信息
- 去重后的新闻数量统计
- 按日期分组的新闻内容
- 每条新闻的标题、发布时间、链接、PDF链接、摘要和内容

## 程序特性

### 🔄 三重去重机制
1. **URL去重**：防止相同链接的新闻重复抓取
2. **标题去重**：防止标题相同的新闻重复（不区分大小写）
3. **内容哈希去重**：基于标题+摘要的MD5哈希，防止内容相似的新闻重复

### 🎯 智能内容识别
- 使用多种策略查找新闻内容
- 智能识别日期格式和标题
- 自动提取摘要和正文内容
- 智能过滤无关内容

### 📊 投资者新闻特化功能
- 专门针对投资者新闻页面优化
- 自动识别财报、公告等投资者信息
- 提取PDF版本链接
- 支持多页面爬取

### 📅 日期解析能力
- 支持投资者新闻常用的日期格式：`Aug 12, 2025` 等
- 自动从页面内容中提取日期信息
- 智能日期过滤

## Rigetti Computing 简介

[Rigetti Computing](https://investors.rigetti.com/) 是量子计算领域的先驱公司，专注于：

- **🔬 量子计算技术** - 全栈量子-经典计算解决方案
- **💻 量子处理器** - 多芯片量子计算机开发
- **📊 量子云服务** - 量子计算云平台和API
- **🔧 量子软件** - 量子编程工具和算法
- **🏭 量子制造** - 量子芯片制造和封装技术

## 示例输出

基于最新的投资者新闻，输出示例：

```markdown
# Rigetti 投资者新闻爬取结果

**爬取时间**: 2025-08-14 14:30:22
**目标日期**: 2025-08-14, 2025-08-13
**找到新闻数量**: 3 (已去重)
**网站**: [Rigetti 投资者新闻](https://investors.rigetti.com/news-events/news-releases)

---

## 2025-08-12 (1 条新闻)

### 1. Rigetti Computing Reports Second Quarter 2025 Financial Results; Announces General Availability of its 36-Qubit Multi-Chip Quantum Computer

**分类**: Investor News
**发布时间**: Aug 12, 2025
**链接**: [https://investors.rigetti.com/news-releases/news-release-details/rigetti-computing-reports-second-quarter-2025-financial]
**PDF版本**: [https://investors.rigetti.com/static-files/pdf-version.pdf]
**摘要**: BERKELEY, Calif., Aug. 12, 2025 (GLOBE NEWSWIRE) -- Rigetti Computing, Inc. (Nasdaq: RGTI) ("Rigetti" or the "Company"), a pioneer in full-stack quantum-classical computing, today announced its financial results for the second quarter ended June 30, 2025...
```

## 去重机制详解

### 1. URL级别去重
```python
self.seen_urls: Set[str] = set()
```
确保相同URL的新闻不会被重复处理。

### 2. 标题级别去重
```python
self.seen_titles: Set[str] = set()
```
防止标题完全相同的新闻重复（不区分大小写）。

### 3. 内容哈希去重
```python
def generate_content_hash(self, title: str, content: str = "") -> str:
    combined = f"{title.lower().strip()}{content[:200].lower().strip()}"
    return hashlib.md5(combined.encode('utf-8')).hexdigest()
```
基于标题和前200字符内容生成MD5哈希，防止内容相似的新闻重复。

## 投资者新闻特殊处理

### 日期识别策略
程序专门针对投资者新闻的日期格式优化：
- 识别 "Aug 12, 2025" 格式
- 从页面文本中智能提取日期
- 处理多种日期表示方式

### 内容提取优化
- 优先提取新闻标题（通常是最长的文本）
- 智能识别摘要内容
- 自动查找PDF版本链接
- 过滤导航和广告内容

### PDF链接提取
```python
pdf_elem = soup.find('a', string=re.compile(r'PDF', re.I))
if pdf_elem and pdf_elem.get('href'):
    pdf_link = urljoin(self.base_url, pdf_elem.get('href'))
```

## 注意事项

1. **合规使用**：程序包含适当的请求间隔，请遵守网站的使用条款
2. **网络连接**：需要稳定的网络连接访问Rigetti投资者网站
3. **内容变化**：如果网站结构发生变化，可能需要更新选择器
4. **去重效果**：三重去重机制确保高质量的无重复内容
5. **投资者信息**：程序专门优化了对财报、公告等投资者信息的处理

## 日志说明

程序运行时会输出详细的日志信息：
- `INFO` 级别：显示正常的处理进度和去重信息
- `WARNING` 级别：显示可恢复的错误
- `ERROR` 级别：显示严重错误

## 故障排除

### 无法获取新闻
- 检查网络连接
- 确认Rigetti投资者网站是否可访问
- 查看日志中的错误信息

### 日期识别问题
- 检查网站是否更改了日期格式
- 查看日期解析的正则表达式是否需要调整

### 内容提取不完整
- 检查网站结构是否发生变化
- 查看内容选择器是否需要更新

## 技术实现

- **HTTP客户端**：requests
- **HTML解析**：BeautifulSoup4
- **日期处理**：datetime + 正则表达式
- **去重算法**：基于Set集合的O(1)查找
- **哈希算法**：MD5用于内容指纹
- **错误处理**：异常捕获和重试机制
- **输出格式**：Markdown

## 许可证

本项目仅供学习和研究使用。使用时请遵守相关网站的使用条款和法律法规。
