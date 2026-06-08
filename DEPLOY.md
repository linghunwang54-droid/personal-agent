# 发布到 GitHub Pages

这个项目是纯静态网页，不需要 Node、Vite、React 或构建命令。GitHub Pages 可以直接托管 `index.html`。

## 1. 本地预览

```powershell
cd "C:\Users\lll\Documents\New project\personal-agent"
python -m http.server 8765
```

打开：

```text
http://localhost:8765/index.html
```

## 2. 创建 GitHub 仓库

1. 打开 https://github.com/new
2. Repository name 填 `personal-agent`
3. 选择 Public 或 Private
4. 创建仓库

## 3. 推送代码

如果 `personal-agent` 是一个独立仓库，可以在项目目录运行：

```powershell
git init
git add .
git commit -m "Create agent learning map"
git branch -M main
git remote add origin https://github.com/你的用户名/personal-agent.git
git push -u origin main
```

如果你在外层仓库里管理这个项目，只提交并推送包含 `personal-agent/` 的更改即可。

## 4. 开启 GitHub Pages

1. 进入 GitHub 仓库页面
2. 打开 Settings
3. 打开 Pages
4. Source 选择 `Deploy from a branch`
5. Branch 选择 `main`
6. Folder 选择 `/root`
7. 保存后等待 GitHub 生成链接

常见链接格式：

```text
https://你的用户名.github.io/personal-agent/
```

如果你把 `personal-agent/` 放在一个更大的仓库子目录里，GitHub Pages 不能直接选择任意深层目录。最简单的做法是把这个静态站点作为独立仓库发布，或者把 `index.html` 放到仓库根目录。

## 5. 发布前检查

- `index.html` 打开后中文不乱码
- `.nojekyll` 存在
- 所有学习资源链接可以点击
- 知识模块点击后能展开详情
- 学习状态切换后刷新仍保留
- 命令行代码块在手机上可以横向滚动
- README 中的本地预览命令可用
