# 妲己 · 月汐

当前定稿为 V28。仓库保留 `v28/work/` 下的建模、导出与验收脚本。初稿和中间版本只在本地保存。角色目录下的新版本默认由上一级 `.gitignore` 排除，更新定稿时需要替换对应的例外并停止跟踪旧版。

## 本地工程

- `v28/Daji.blend` 为带材质与绑定的工程，`v28/01-Daji-clay.blend` 为灰模，`v28/Daji-PMX.zip` 为舞台导入包。
- 在 PowerShell 7 中运行 `./v28/work/rebuild.ps1` 可重建工程、导出包与验收对照。运行会覆盖生成文件，手动修改过的工程请先另存。
- 重建需要本地 V27 的 `work/look.dat`、`work/finalrig.pkl`、`work/arm-basis.json`、贴图、材质配置及两份 Blender 工程，以及大飞鱼 V37 的来源说明。还需本机 Python、Blender、mmd_tools、前端依赖与后端虚拟环境。这些模型和中间数据未随代码发布，单独克隆仓库无法重建。

## 来源与使用限制

底模来源为 deepseek-whale-maid/v37，原说明署名 liupig、鸣潮／白泽。`v28/runtime/Readme.txt` 保留了原说明，其条款禁止素体化、改成其他角色和二次配布等。未核实另行授权，当前仅为本地文件，未发布。
