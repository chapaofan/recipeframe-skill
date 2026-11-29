# RecipeFrame Skill

在 Agent 中搜索和调用配方、自由生图、查询任务进度、下载图片和创建配方。

```sh
npx skills add https://github.com/chapaofan/recipeframe-skill.git --skill recipeframe
```

在网页的「个人中心 → 接入 Agent Skill」复制接入文本，把 `RECIPEFRAME_API_KEY` 配置到 Agent 的密钥设置。配方详情和上传页的接入文本会附带当前 `recipeId`。

Skill 自带 Python 客户端。图生图、调用配方和图片实测需要 Pillow。在安装目录运行以下命令即可查看帮助或搜索配方。

```sh
python scripts/recipeframe.py --help
python scripts/recipeframe.py search "人像"
```

本地市场库预览使用 `RECIPEFRAME_BASE_URL=http://127.0.0.1:8792`。本地密钥和本地地址应配套使用。接口字段见 [Agent API 参考](references/api.md)。
