# 原创日常动作库 06

这是独立试播版。主库按原编号保留 197 段对话和 67 段闲置。比心合集在这两类之内，另有 19 个带坐姿回应的可选版本。动作包不含人物、服装、场景或外部动捕数据。

## 重建

在解压目录运行以下命令。开发时使用 Python 3.12、NumPy 1.26.4 和 SciPy 1.16.2。下列操作只写入独立输出目录。

```powershell
python -m pip install numpy==1.26.4 scipy==1.16.2
python motionlab/originals/revision06/build06.py --out output/pack --archive output/xiaokeai-original-06.zip
python motionlab/originals/revision06/seated.py --out output/seated --archive output/seated-reply.zip
```

项目中运行时，工作目录为 companion。源码包所附 05 清单提供编号、用途、机位、道具与原文件校验值。无需 05 的 VMD 或角色模型即可导出。若项目已换成其他版本，可用 `--reference` 指定另存的 05 清单所在目录。

## 调整

- conversation.py 处理 001–080。daily.py 处理 081–160。special.py 处理 161–208。companionship.py 处理 209–264。
- 上轮的 14 段试改在 pilot.py。author.py 统一登记编号、动作说明、手形与时间点。support.py 对重心移动进行双腿求解。
- 保留的段落重新编码后必须与 05 的 SHA-256 相同。所有条目保持编号、名称、时长与原分类。第 52 段合掌调整到第 32–56 帧，主库应连同 06 清单一起试用。
- 主要控制参数 r 和 l 分别表示角色的右手与左手，t 和 h 分别控制躯干、头部。重心四元组分别为帧号、左右、向下、向前，后三项使用百分之一模型单位。动作时基为每秒 30 帧。
- seated.py 另外输出 19 段从站立开始的完整坐姿回应变体。index.json 给出接话提示帧、挥手侧与总帧数。它们沿用主库文件名以匹配道具，应放在单独目录。它们只适用于设计好的回应时点，播放器不会自动选择。
- 编号 117、124、264 仍为支撑试验。原地走步、盘腿落座和起身请在目标角色上核对脚底、裙摆和支撑手，暂不建议随机触发。

本次只验证在本机深蓝鲸女仆 PMX 上的舞台表现。换角色后，肩宽、手指、头发、裙摆和道具的位置可能需要另调。动作和角色素材的使用范围应分别核对。
