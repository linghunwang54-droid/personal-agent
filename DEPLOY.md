# 发布到 GitHub Pages

这个项目是纯静态网页，不需要 Node、Vite、React 或构建命令。GitHub Pages 可以直接托管仓库根目录里的 `index.html`。

当前仓库地址：

```text
https://github.com/linghunwang54-droid/personal-agent.git
```

发布后的公网地址：

```text
https://linghunwang54-droid.github.io/personal-agent/
```

## 1. 本地预览

```powershell
cd "C:\Users\lll\Documents\New project\personal-agent"
python -m http.server 8765
```

打开：

```text
http://localhost:8765/index.html
```

## 2. 提交并推送

确认只提交网站和文档相关文件：

```powershell
git status --short
git add index.html README.md DEPLOY.md
git commit -m "Redesign agent learning console"
git push origin main
```

注意：如果工作区里还有 `src/personal_agent/rag.py`、`scripts/`、`start-rag.bat` 等未完成改动，不要把它们一起 `git add .`。

## 3. 开启 GitHub Pages

1. 打开 GitHub 仓库页面。
2. 进入 `Settings`。
3. 打开 `Pages`。
4. `Source` 选择 `Deploy from a branch`。
5. `Branch` 选择 `main`。
6. `Folder` 选择 `/root`。
7. 保存后等待 GitHub 生成或更新页面。

GitHub Pages 通常需要几十秒到几分钟刷新。为了避开浏览器缓存，可以访问：

```text
https://linghunwang54-droid.github.io/personal-agent/?v=2
```

## 4. 发布前检查

- `index.html` 打开后中文不乱码。
- `.nojekyll` 存在。
- 顶部进度、模块筛选、模块切换都可用。
- 学习状态切换后刷新仍保留。
- 精选资源链接会在新标签页打开。
- 手机宽度下没有横向溢出，按钮和中文不重叠。
- README 中的本地预览命令可用。

## 5. 常见问题

如果公网链接打不开，优先检查：

- 仓库是否已经 push 到 GitHub。
- GitHub Pages 是否选择了 `main` 和 `/root`。
- 仓库根目录是否有 `index.html`。
- 页面是否还在部署中，可以等 1-3 分钟再刷新。
- 浏览器是否缓存了旧版页面，可以在网址后加 `?v=2`。
