# 3d-pathfinding · V2

多层八向 A* 三维寻路可视化系统

用小乌龟演示 A* 如何探索网格、回溯路径并通过过孔跨层移动。

![四层寻路示例](preview.png)

## 快速开始

~~~sh
git clone --branch upgrade-v2 https://github.com/ziran1234/3d-pathfinding.git
cd 3d-pathfinding
~~~

## 运行

使用 Python 3.11 和 PySide6。以下命令适用于 Windows PowerShell。在 PyCharm 中选择项目的 .venv/Scripts/python.exe 作为解释器，即可运行 main.py。

~~~sh
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
~~~

按 R 运行示例，空格暂停或继续，F 复位视角。右键拖动旋转，滚轮缩放，中键或 Shift + 左键平移。

## V2 视图

Qt 使用正交投影绘制分层网格和立体障碍物。滚轮以指针为中心缩放。调节层间距展开或压缩图层，调高其他层透明度可突出编辑层。“仅显示编辑层”只改变视图，搜索仍在所有活动层进行。蓝色圆点表示跨层位置。

## 编辑地图

用“图层总数”调整层数（2 到 5 层），选中 L1 至 L5 中的目标层后，用左键放置或擦除障碍。紫色障碍只影响当前层，红墙影响所有层。起点位于 L1，任一层的目标坐标均可结束搜索。

## 算法

- 默认八向使用 Octile 距离，直移代价 1，斜移代价 √2。相邻两个直向格均畅通才允许斜移。八边形是方格的切角显示。
- 四向使用曼哈顿距离。界面允许相邻层双向切换，过孔按设置的半径检查所有活动层。
- routing.py 提供同步接口 route 和动画事件生成器 route_steps。调用时会清除 blocked 中起点及终点的障碍标记。

## 测试

~~~sh
.\.venv\Scripts\python.exe -m unittest -v
~~~
