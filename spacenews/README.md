# SpaceNews 新闻爬虫

这是一个用于爬取 [SpaceNews](https://spacenews.com/) 网站新闻的Python程序，具有强大的去重功能。

## 功能特点

- 🚀 自动爬取SpaceNews网站的最新新闻内容
- 📅 支持获取当日和前一天的新闻
- 🔄 **强大的去重功能**：基于URL、标题和内容哈希的三重去重机制
- 📝 输出格式化的Markdown文件
- 🛡️ 包含错误处理和重试机制
- 🎯 智能识别新闻内容和日期信息
- 📊 多页面爬取：主页 + 分类页面全覆盖
- 🔍 智能作者名称清理

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 直接运行

```bash
cd spacenews
python spacenews_crawler.py
```

程序将自动：
1. 访问SpaceNews官网主页
2. 访问各个分类页面（Civil、Commercial、Launch、Military、Policy & Politics）
3. 获取当日和前一天的新闻列表
4. 使用三重去重机制确保无重复
5. 抓取每条新闻的详细内容
6. 生成Markdown格式的报告
7. 保存到以时间戳命名的文件中

### 输出文件

程序会生成类似 `spacenews_20250814_143022.md` 的文件，包含：
- 爬取时间和目标日期信息
- 去重后的新闻数量统计
- 按日期分组的新闻内容
- 每条新闻的标题、分类、作者、发布时间、链接、摘要和内容

## 程序特性

### 🔄 三重去重机制
1. **URL去重**：防止相同链接的新闻重复抓取
2. **标题去重**：防止标题相同的新闻重复（不区分大小写）
3. **内容哈希去重**：基于标题+摘要的MD5哈希，防止内容相似的新闻重复

### 🎯 智能内容识别
- 使用多种CSS选择器策略查找新闻内容
- 自动识别文章主体、标题、作者等信息
- 智能过滤广告、评论和无关内容
- 智能清理作者名称中的多余字符

### 📊 多页面全覆盖
程序会自动访问以下页面：
- **主页** - 最新新闻和热门内容
- **Civil** - 民用航天和NASA相关新闻
- **Commercial** - 商业航天公司和市场动态
- **Launch** - 火箭发射和发射服务
- **Military** - 军用航天和国防相关
- **Policy & Politics** - 航天政策和政治动态

### 📅 日期解析能力
- 支持多种日期格式：`August 14, 2025`、`2025-08-14` 等
- 自动从URL中提取日期信息
- 支持ISO格式的日期时间解析

## SpaceNews 网站特点

[SpaceNews](https://spacenews.com/) 是领先的航天商业和政治新闻平台，专注于：

- **🚀 Civil** - 民用航天：NASA任务、科学探索、国际合作
- **💼 Commercial** - 商业航天：私人航天公司、卫星服务、太空经济
- **🔥 Launch** - 发射服务：火箭发射、发射市场、新技术
- **🛡️ Military** - 军用航天：国防卫星、太空军、军事技术
- **🏛️ Policy & Politics** - 政策政治：航天政策、预算、国际关系
- **📺 Video & Audio** - 多媒体内容：播客、网络研讨会、访谈

## 示例输出

基于当前网站内容，输出示例：

```markdown
# SpaceNews 新闻爬取结果

**爬取时间**: 2025-08-14 14:30:22
**目标日期**: 2025-08-14, 2025-08-13
**找到新闻数量**: 18 (已去重)
**网站**: [SpaceNews](https://spacenews.com/)

---

## 2025-08-14 (12 条新闻)

### 1. White House issues executive order to revamp commercial space regulations

**分类**: Policy & Politics
**作者**: Jeff Foust
**发布时间**: August 14, 2025
**链接**: [https://spacenews.com/white-house-executive-order-space-regulations/]
**摘要**: The White House has issued a widely anticipated executive order addressing several commercial space regulatory issues, from launch licensing reform to mission authorization...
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

## 智能内容处理

### 作者名称清理
程序会自动清理作者名称中的多余字符：
```python
author = re.sub(r'^By\s+|\s+-\s+.*$', '', author, flags=re.IGNORECASE)
```
- 移除"By "前缀
- 移除作者名称后的日期或其他信息

### 内容过滤
自动移除以下无关内容：
- 脚本和样式标签
- 广告区域
- 社交分享按钮
- 评论区域
- 相关文章推荐

### 链接过滤
智能过滤以下非新闻链接：
- 订阅页面（/subscribe/）
- 时事通讯（/newsletter/）
- 活动页面（/events/）
- 招聘页面（/jobs/）
- 商店页面（/shop/）
- 联系页面（/contact/）

## 基于网站内容的特殊优化

基于对 [SpaceNews](https://spacenews.com/) 网站的分析，程序包含以下特殊优化：

1. **航天术语识别**：准确识别火箭、卫星、航天器等专业术语
2. **分类识别**：自动识别民用、商业、发射、军用等分类
3. **技术内容处理**：优化对技术文章和行业分析的内容提取
4. **多媒体识别**：识别播客、视频等多媒体内容

## 注意事项

1. **合规使用**：程序包含适当的请求间隔，请遵守网站的使用条款
2. **网络连接**：需要稳定的网络连接访问SpaceNews网站
3. **内容变化**：如果网站结构发生变化，可能需要更新选择器
4. **去重效果**：三重去重机制确保高质量的无重复内容

## 日志说明

程序运行时会输出详细的日志信息：
- `INFO` 级别：显示正常的处理进度和去重信息
- `WARNING` 级别：显示可恢复的错误
- `ERROR` 级别：显示严重错误

## 故障排除

### 无法获取新闻
- 检查网络连接
- 确认SpaceNews网站是否可访问
- 查看日志中的错误信息

### 去重过度
- 检查标题和内容的相似度
- 查看日志中的去重信息
- 可以调整内容哈希的字符数量

### 日期过滤无效
- 程序会自动返回最近的新闻作为备选
- SpaceNews更新频率较高

### 作者信息不准确
- 检查网站是否更新了作者信息的HTML结构
- 查看作者名称清理的正则表达式是否需要调整

## 技术实现

- **HTTP客户端**：requests
- **HTML解析**：BeautifulSoup4
- **日期处理**：datetime
- **去重算法**：基于Set集合的O(1)查找
- **哈希算法**：MD5用于内容指纹
- **错误处理**：异常捕获和重试机制
- **输出格式**：Markdown
- **文本处理**：正则表达式用于内容清理

## 许可证

本项目仅供学习和研究使用。使用时请遵守相关网站的使用条款和法律法规。