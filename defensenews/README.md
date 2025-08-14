# Defense News 新闻爬虫

这是一个用于爬取 [Defense News](https://www.defensenews.com/) 网站新闻的Python程序。

## 功能特点

- 🚀 自动爬取Defense News网站的最新新闻内容
- 📅 支持获取当日和前一天的新闻
- 📝 输出格式化的Markdown文件
- 🔄 包含错误处理和重试机制
- 🛡️ 使用合理的请求间隔，避免对服务器造成压力
- 📊 智能识别新闻内容和日期信息
- 🎯 自动去重和内容过滤

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 直接运行

```bash
cd defensenews
python defensenews_crawler.py
```

程序将自动：
1. 访问Defense News官网
2. 获取当日和前一天的新闻列表
3. 抓取每条新闻的详细内容
4. 生成Markdown格式的报告
5. 保存到以时间戳命名的文件中

### 输出文件

程序会生成类似 `defensenews_20250813_143022.md` 的文件，包含：
- 爬取时间和目标日期信息
- 按日期分组的新闻内容
- 每条新闻的标题、分类、作者、发布时间、链接、摘要和内容

## 程序特性

### 智能内容识别
- 使用多种CSS选择器策略查找新闻内容
- 自动识别文章主体、标题、作者等信息
- 智能过滤广告和无关内容

### 日期解析能力
- 支持多种日期格式：`Aug 13, 2025`、`6 hours ago`、`2 days ago` 等
- 自动处理相对时间表达
- 识别ISO格式的日期时间

### 内容提取
- 提取新闻标题、链接、分类、作者
- 获取完整的新闻正文内容
- 自动清理HTML标签和脚本内容
- 智能摘要提取

### 错误处理
- 网络请求失败时自动重试（指数退避策略）
- 解析错误时跳过有问题的项目
- 详细的日志记录和错误报告

## Defense News 网站特点

[Defense News](https://www.defensenews.com/) 是领先的国防和军事新闻网站，涵盖：

- **Air Warfare** - 空中作战相关新闻
- **Land** - 陆军和地面作战
- **Naval** - 海军和海上安全
- **Space** - 太空和卫星技术
- **Cyber** - 网络安全和网络战
- **Pentagon** - 五角大楼政策和决策
- **Congress** - 国会军事预算和立法
- **Global** - 国际军事和防务新闻

## 示例输出

```markdown
# Defense News 新闻爬取结果

**爬取时间**: 2025-08-13 14:30:22
**目标日期**: 2025-08-13, 2025-08-12
**找到新闻数量**: 12
**网站**: [Defense News](https://www.defensenews.com/)

---

## 2025-08-13

### 1. Trump and Putin will meet at Alaska base long used to counter Russia

**分类**: Pentagon
**作者**: Associated Press
**发布时间**: 6 hours ago
**链接**: [https://www.defensenews.com/pentagon/2025/08/13/...]
**摘要**: Their summit on the Russia-Ukraine war is scheduled to take place Friday at Joint Base Elmendorf-Richardson in Anchorage...
```

## 注意事项

1. **合规使用**：程序包含适当的请求间隔，请遵守网站的使用条款
2. **网络连接**：需要稳定的网络连接访问Defense News网站
3. **内容变化**：如果网站结构发生变化，可能需要更新选择器
4. **访问频率**：避免过于频繁的请求，程序已内置延迟机制

## 日志说明

程序运行时会输出详细的日志信息：
- `INFO` 级别：显示正常的处理进度
- `WARNING` 级别：显示可恢复的错误
- `ERROR` 级别：显示严重错误

## 故障排除

### 无法获取新闻
- 检查网络连接
- 确认Defense News网站是否可访问
- 查看日志中的错误信息

### 日期过滤无效
- 程序会自动返回最近的新闻作为备选
- Defense News更新频率较高，通常有当日新闻

### 内容解析错误
- 网站结构可能发生变化
- 查看日志中的详细错误信息
- 可能需要更新CSS选择器

## 技术实现

- **HTTP客户端**：requests
- **HTML解析**：BeautifulSoup4
- **日期处理**：datetime
- **错误处理**：异常捕获和重试机制
- **输出格式**：Markdown
- **去重算法**：基于URL的去重

## 许可证

本项目仅供学习和研究使用。使用时请遵守相关网站的使用条款和法律法规。
