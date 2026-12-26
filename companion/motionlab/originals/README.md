# 小可爱动作定稿

- [日常动作](../../assets/motions/xiaokeai-original/manifest.json) 共 264 个，包含 197 个对话互动和 67 个闲置待机动作。文件名沿用原名，收藏和镜头关联继续有效。显示名和动作内容见[日常动作记录表](../../docs/motions/小可爱原创动作记录表.md)。
- [精修舞蹈](../../assets/motions/xiaokeai-dance/manifest.json) 共 34 支，包含 3 支原创短舞和 31 支翻跳改编。第 22 支《科目三》采用 V27 膝步定稿，其余采用 V26 定稿。各曲来源和景别见[舞蹈记录表](../../docs/motions/小可爱舞蹈动作记录表.md)。
- [道具](../../assets/props/) 包含椅子、手机、手表和水杯的 GLB 文件。小可爱舞台在播放时处理道具、手部接触和镜头跟随。VMD 不含配乐。
- `legacy.json` 供前端按原库名称搜索和匹配动作。保留它不会把原库的动作文件加入定稿包。

每个编号仅保留一份定稿。更新时同步替换对应的 VMD 和清单记录，核对文件名、版本和 SHA-256，重新构建前端。审片网页、试作文件和个人标注不进入正式库。

## 校验与迁移

在 `companion` 目录执行以下命令，只读校验正式文件。日常库还会核对本机已有的审片标注。

```powershell
.\backend\.venv\Scripts\python.exe -B -X utf8 motionlab/originals/final_pack.py
.\backend\.venv\Scripts\python.exe -B -X utf8 motionlab/originals/reviewed_dances.py
```

检出仓库即可获得两套定稿文件。需要登记到本机已有开发数据库时，分别添加 `--install`，仅补登记缺失的资产，保留已有编号和审核状态。单独迁移一套动作时，添加 `--archive <新压缩包路径.zip>` 导出到动作库目录之外，再解压到目标项目的 `assets/motions/`。
