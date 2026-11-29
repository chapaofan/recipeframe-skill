# RecipeFrame Skill

在 Agent 中搜索和调用配方、自由生图、查询任务进度、下载图片和创建配方。

```sh
npx skills add https://github.com/chapaofan/recipeframe-skill.git --skill recipeframe
```

在网页「个人中心 → Agent Skill」复制 API Key，并在 Agent 的密钥设置里配置 `RECIPEFRAME_API_KEY`。配方页面的「用 Agent 运行此配方」可复制带 `recipeId` 的指令。

本地验收可设置 `RECIPEFRAME_BASE_URL=http://127.0.0.1:8791`。生产地址为 `https://recipeframe.cn`。
