# The Register 新闻爬虫

这是一个用于爬取 [The Register](https://www.theregister.com/) 网站新闻的Python程序，具有强大的去重功能。

## 功能特点

- 🚀 自动爬取The Register网站的最新新闻内容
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
cd theregister
python theregister_crawler.py
```

程序将自动：
1. 访问The Register官网主页
2. 访问各个分类页面（Security、Off-Prem、On-Prem、Software、Offbeat）
3. 获取当日和前一天的新闻列表
4. 使用三重去重机制确保无重复
5. 抓取每条新闻的详细内容
6. 生成Markdown格式的报告
7. 保存到以时间戳命名的文件中

### 输出文件

程序会生成类似 `theregister_20250814_143022.md` 的文件，包含：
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
- **Security** - 网络安全、数据保护、隐私相关
- **Off-Prem** - 云计算、边缘计算、IoT、渠道合作
- **On-Prem** - 本地部署、系统、存储、网络、HPC
- **Software** - 软件开发、AI/ML、应用程序、数据库
- **Offbeat** - 轻松话题、辩论、专栏、科学、法律

### 📅 日期解析能力
- 支持多种日期格式：`14 Aug 2025`、`August 14, 2025`、`2025-08-14` 等
- 自动从URL中提取日期信息
- 支持ISO格式的日期时间解析

## The Register 网站特点

[The Register](https://www.theregister.com/) 是英国著名的IT新闻网站，以其独特的风格和深度报道闻名，专注于：

- **🔒 Security** - 网络安全威胁、数据泄露、隐私保护、补丁更新
- **☁️ Off-Prem** - 云计算服务、边缘计算、IoT设备、渠道合作
- **🏢 On-Prem** - 企业级系统、存储解决方案、网络设备、高性能计算
- **💻 Software** - 软件开发、人工智能、机器学习、数据库技术
- **🎭 Offbeat** - 轻松话题、行业辩论、专家专栏、科技法律

## 示例输出

基于当前网站内容，输出示例：

```markdown
# The Register 新闻爬取结果

**爬取时间**: 2025-08-14 14:30:22
**目标日期**: 2025-08-14, 2025-08-13
**找到新闻数量**: 25 (已去重)
**网站**: [The Register](https://www.theregister.com/)

---

## 2025-08-14 (18 条新闻)

### 1. MS confidence in Windows 11: Pay us to host VMs for when your desktop inevitably dies

**分类**: Software
**作者**: The Register Staff
**发布时间**: 14 Aug 2025
**链接**: [https://www.theregister.com/2025/08/14/windows_365_reserve/]
**摘要**: Windows 365 Reserve offers 10-day cloud PCs when your machine goes kaput – but you'll still need another device to access them...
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

### 日期解析优化
The Register使用独特的日期格式，程序专门优化了解析：
```python
date_patterns = [
    r'(\d{1,2})\s+(\w+)\s+(\d{4})',   # 14 Aug 2025 (The Register常用格式)
    r'(\w+)\s+(\d{1,2}),?\s+(\d{4})', # August 14, 2025
    r'(\d{4})-(\d{2})-(\d{2})',       # 2025-08-14
]
```

### 作者名称清理
程序会自动清理作者名称中的多余字符：
```python
author = re.sub(r'^By\s+|\s+-\s+.*$', '', author, flags=re.IGNORECASE)
```

### 内容过滤
自动移除以下无关内容：
- 脚本和样式标签
- 广告区域
- 社交分享按钮
- 评论区域
- 相关文章推荐

### 链接过滤
智能过滤以下非新闻链接：
- 白皮书页面（/whitepapers/）
- 网络研讨会（/webinars/）
- 活动页面（/events/）
- 时事通讯（/newsletters/）
- 供应商声音（/vendor-voice/）

## 基于网站内容的特殊优化

基于对 [The Register](https://www.theregister.com/) 网站的分析，程序包含以下特殊优化：

1. **英式幽默识别**：保留The Register独特的讽刺和幽默风格
2. **技术深度**：优化对深度技术分析文章的内容提取
3. **多样化内容**：处理从严肃技术到轻松话题的各种内容
4. **专业术语**：准确识别IT和科技领域的专业术语

## 注意事项

1. **合规使用**：程序包含适当的请求间隔，请遵守网站的使用条款
2. **网络连接**：需要稳定的网络连接访问The Register网站
3. **内容变化**：如果网站结构发生变化，可能需要更新选择器
4. **去重效果**：三重去重机制确保高质量的无重复内容
5. **内容风格**：保持The Register独特的新闻风格和语调

## 日志说明

程序运行时会输出详细的日志信息：
- `INFO` 级别：显示正常的处理进度和去重信息
- `WARNING` 级别：显示可恢复的错误
- `ERROR` 级别：显示严重错误

## 故障排除

### 无法获取新闻
- 检查网络连接
- 确认The Register网站是否可访问
- 查看日志中的错误信息

### 去重过度
- 检查标题和内容的相似度
- 查看日志中的去重信息
- 可以调整内容哈希的字符数量

### 日期过滤无效
- 程序会自动返回最近的新闻作为备选
- The Register更新频率很高

### 日期解析问题
- 检查The Register是否更改了日期格式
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
- **文本处理**：正则表达式用于内容清理

## 许可证

本项目仅供学习和研究使用。使用时请遵守相关网站的使用条款和法律法规。
