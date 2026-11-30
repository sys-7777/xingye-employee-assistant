# 星野员工小助手

一个零依赖的本地 RAG（检索增强问答）应用。它只根据本地 Markdown 知识库回答，并在有依据时附上来源；未检索到规定时会按预设话术拒答，不会补充猜测内容。

> 本仓库只包含程序代码，不包含任何企业员工手册、内部制度或知识条目。

## 启动

需要 Python 3.10+，无需安装第三方包。

1. 先创建自己的内部知识库：将 Markdown 知识条目放入 `knowledge/entries/`；或设置环境变量 `XINGYE_KNOWLEDGE_DIR` 指向该目录。
2. 在项目目录运行：

   ```powershell
   python server.py
   ```

3. 浏览器会自动打开 `http://127.0.0.1:8000`。

Windows PowerShell 设置外部知识库目录的示例：

```powershell
$env:XINGYE_KNOWLEDGE_DIR = 'D:\your-knowledge-base\entries'
python server.py
```

每个 Markdown 文件可按以下格式组织：

```markdown
# 主题

## 条目名称

- 制度内容与适用条件。
```

`knowledge/entries/*.md` 已在 `.gitignore` 中排除，请勿把内部制度文件提交到公开仓库。

## 约束行为

- 仅在检索到足够相关的知识片段时回答。
- 未命中时固定回复：`手册里没有找到这条规定，建议联系 HR 确认。`
- 回答保留原文中的时间、部门、金额、试用期等条件，且不超过 120 字。
- 有依据的回答使用 `【出处：员工手册 · 主题-条目】` 收尾。

## 文件结构

- `server.py`：本地 Web 服务和 API。
- `rag.py`：知识加载、检索与合规答案组装。
- `规则.md`：助手输出规则。
- `static/`：网页界面资源。
- `knowledge/entries/`：你的本地知识文件目录（默认不提交）。
