# The Defense Post 新闻爬虫

这是一个用于爬取 [The Defense Post](https://thedefensepost.com/) 网站新闻的Python程序，具有强大的去重功能。

## 功能特点

- 🚀 自动爬取The Defense Post网站的最新新闻内容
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
cd thedefensepost
python thedefensepost_crawler.py
```

程序将自动：
1. 访问The Defense Post官网主页
2. 访问各个分类页面（News、Military、Defense、Security、Technology）
3. 获取当日和前一天的新闻列表
4. 使用三重去重机制确保无重复
5. 抓取每条新闻的详细内容
6. 生成Markdown格式的报告
7. 保存到以时间戳命名的文件中

### 输出文件

程序会生成类似 `thedefensepost_20250814_143022.md` 的文件，包含：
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
- **News** - 综合新闻报道
- **Military** - 军事相关新闻
- **Defense** - 国防政策和装备
- **Security** - 安全和反恐
- **Technology** - 军事技术和创新

### 📅 日期解析能力
- 支持多种日期格式：`August 14, 2025`、`2025-08-14` 等
- 自动从URL中提取日期信息
- 支持ISO格式的日期时间解析

## The Defense Post 网站特点

[The Defense Post](https://thedefensepost.com/) 是专业的国防和军事新闻平台，专注于：

- **🪖 Military** - 军事行动、部队动态、军事演习
- **🛡️ Defense** - 国防政策、军事预算、装备采购
- **🔒 Security** - 国家安全、反恐行动、情报分析
- **⚙️ Technology** - 军事技术、武器系统、创新研发
- **🌍 Global** - 国际军事合作、地缘政治、冲突分析
- **📊 Analysis** - 深度分析、专家观点、战略评估

## 示例输出

```markdown
# The Defense Post 新闻爬取结果

**爬取时间**: 2025-08-14 14:30:22
**目标日期**: 2025-08-14, 2025-08-13
**找到新闻数量**: 15 (已去重)
**网站**: [The Defense Post](https://thedefensepost.com/)

---

## 2025-08-14 (10 条新闻)

### 1. US military announces new defense partnership with allied nations

**分类**: Defense
**作者**: John Smith
**发布时间**: August 14, 2025
**链接**: [https://thedefensepost.com/2025/08/14/us-defense-partnership/]
**摘要**: The United States military has announced a comprehensive new defense partnership with key allied nations, focusing on enhanced cooperation in emerging technologies and joint operations...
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
- 分类页面根目录（/category/$）
- 订阅页面（/subscribe/）
- 时事通讯（/newsletter/）
- 活动页面（/events/）
- 招聘页面（/jobs/）

## 基于网站内容的特殊优化

基于对 [The Defense Post](https://thedefensepost.com/) 网站的分析，程序包含以下特殊优化：

1. **军事术语识别**：准确识别军事装备、作战概念等专业术语
2. **分类识别**：自动识别军事、国防、安全、技术等分类
3. **地理信息处理**：优化对地缘政治和军事行动地点的识别
4. **技术内容处理**：优化对军事技术和装备分析的内容提取

## 注意事项

1. **合规使用**：程序包含适当的请求间隔，请遵守网站的使用条款
2. **网络连接**：需要稳定的网络连接访问The Defense Post网站
3. **内容变化**：如果网站结构发生变化，可能需要更新选择器
4. **去重效果**：三重去重机制确保高质量的无重复内容
5. **敏感内容**：军事新闻可能涉及敏感信息，请合理使用

## 日志说明

程序运行时会输出详细的日志信息：
- `INFO` 级别：显示正常的处理进度和去重信息
- `WARNING` 级别：显示可恢复的错误
- `ERROR` 级别：显示严重错误

## 故障排除

### 无法获取新闻
- 检查网络连接
- 确认The Defense Post网站是否可访问
- 查看日志中的错误信息

### 去重过度
- 检查标题和内容的相似度
- 查看日志中的去重信息
- 可以调整内容哈希的字符数量

### 日期过滤无效
- 程序会自动返回最近的新闻作为备选
- The Defense Post更新频率较高

### 作者信息不准确
- 检查网站是否更新了作者信息的HTML结构
- 查看作者名称清理的正则表达式是否需要调整

### 内容提取不完整
- 检查网站结构是否发生变化
- 查看内容选择器是否需要更新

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

本项目仅供学习和研究使用。使用时请遵守相关网站的使用条款和法律法规。请注意军事新闻的敏感性，合理使用相关信息。
