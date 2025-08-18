# Defense Scoop 新闻爬虫

这是一个用于爬取 [Defense Scoop](https://defensescoop.com/) 网站新闻的Python程序，具有强大的去重功能。

## 功能特点

- 🚀 自动爬取Defense Scoop网站的最新新闻内容
- 📅 支持获取当日和前一天的新闻
- 🔄 **强大的去重功能**：基于URL、标题和内容哈希的三重去重机制
- 📝 输出格式化的Markdown文件
- 🛡️ 包含错误处理和重试机制
- 🎯 智能识别新闻内容和日期信息
- 📊 多页面爬取：主页 + 主题页面全覆盖

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 直接运行

```bash
cd defensescoop
python defensescoop_crawler.py
```

程序将自动：
1. 访问Defense Scoop官网主页
2. 访问各个主题页面（IT、Cybersecurity、AI、Space、Weapons、R&D）
3. 获取当日和前一天的新闻列表
4. 使用三重去重机制确保无重复
5. 抓取每条新闻的详细内容
6. 生成Markdown格式的报告
7. 保存到以时间戳命名的文件中

### 输出文件

程序会生成类似 `defensescoop_20250814_143022.md` 的文件，包含：
- 爬取时间和目标日期信息
- 去重后的新闻数量统计
- 按日期分组的新闻内容
- 每条新闻的标题、主题、作者、发布时间、链接、摘要和内容

## 程序特性

### 🔄 三重去重机制
1. **URL去重**：防止相同链接的新闻重复抓取
2. **标题去重**：防止标题相同的新闻重复（不区分大小写）
3. **内容哈希去重**：基于标题+摘要的MD5哈希，防止内容相似的新闻重复

### 🎯 智能内容识别
- 使用多种CSS选择器策略查找新闻内容
- 自动识别文章主体、标题、作者等信息
- 智能过滤广告和无关内容
- 自动清理作者名称前的"By "前缀

### 📊 多页面全覆盖
程序会自动访问以下页面：
- **主页** - 最新新闻和热门内容
- **IT** - IT技术和数字化转型
- **Cybersecurity** - 网络安全和防护
- **AI** - 人工智能和机器学习
- **Space** - 太空技术和卫星系统
- **Weapons** - 武器系统和军事装备
- **R&D** - 研发和创新技术

### 📅 日期解析能力
- 支持多种日期格式：`August 14, 2025`、`2025-08-14` 等
- 自动从URL中提取日期信息
- 支持ISO格式的日期时间解析

## Defense Scoop 网站特点

[Defense Scoop](https://defensescoop.com/) 是专业的国防技术新闻平台，隶属于Scoop News Group，涵盖：

- **🔧 IT** - 国防部门的IT现代化和数字化转型
- **🔒 Cybersecurity** - 军事网络安全和威胁防护
- **🤖 AI** - 人工智能在国防领域的应用
- **🚀 Space** - 太空军和卫星技术发展
- **⚔️ Weapons** - 先进武器系统和军事装备
- **🔬 R&D** - 国防研发和创新技术

## 示例输出

```markdown
# Defense Scoop 新闻爬取结果

**爬取时间**: 2025-08-14 14:30:22
**目标日期**: 2025-08-14, 2025-08-13
**找到新闻数量**: 18 (已去重)
**网站**: [Defense Scoop](https://defensescoop.com/)

---

## 2025-08-14 (12 条新闻)

### 1. DOD: Despite privacy concerns, new Instagram location tracker 'poses minimal risk' to personnel

**主题**: Cybersecurity
**作者**: Brandi Vincent
**发布时间**: August 14, 2025
**链接**: [https://defensescoop.com/2025/08/14/dod-instagram-location-tracker/]
**摘要**: The new function on the popular, Meta-owned social media platform enables users to see others' active locations when they post on the app...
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
程序会自动清理作者名称前的"By "前缀：
```python
author = re.sub(r'^By\s+', '', author, flags=re.IGNORECASE)
```

### 内容过滤
自动移除以下无关内容：
- 脚本和样式标签
- 广告区域
- 社交分享按钮
- 相关文章推荐

## 注意事项

1. **合规使用**：程序包含适当的请求间隔，请遵守网站的使用条款
2. **网络连接**：需要稳定的网络连接访问Defense Scoop网站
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
- 确认Defense Scoop网站是否可访问
- 查看日志中的错误信息

### 去重过度
- 检查标题和内容的相似度
- 查看日志中的去重信息
- 可以调整内容哈希的字符数量

### 日期过滤无效
- 程序会自动返回最近的新闻作为备选
- Defense Scoop更新频率较高

## 技术实现

- **HTTP客户端**：requests
- **HTML解析**：BeautifulSoup4
- **日期处理**：datetime
- **去重算法**：基于Set集合的O(1)查找
- **哈希算法**：MD5用于内容指纹
- **错误处理**：异常捕获和重试机制
- **输出格式**：Markdown

## 许可证

本项目仅供学习和研究使用。使用时请遵守相关网站的使用条款和法律法规。
