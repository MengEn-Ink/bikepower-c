# 配置页设计与本地实现

[打开离线交互页](configuration.html)：运行当前生产 HTML/CSS/JS，接口使用隔离模拟数据。主题可切换并在浏览器允许存储时保持；修改与保存只作用于本页模拟数据，刷新重置模拟配置。文件打开后不请求真实设备或网络。

旧版静态设计预览与对比截图已随目录整理移除，当前以 `configuration.html` 为唯一离线入口。

重新生成离线交互页：`python3 scripts/tools/export_configuration_demo.py`。正式资源与测试结果见 [设计文档](../../dev/53-device-configuration-design.md)。
