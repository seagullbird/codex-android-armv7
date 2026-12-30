# 项目章程 / Project charter

## 目标
在 Android 11 / ARMv7 / 2 GB RAM 参考环境上，通过 ADB Shell 原生执行 Codex，并通过 iPhone ChatGPT Remote 远程操控。无需 Root、刷机、Termux、PRoot、Debian 或设备端 QEMU。真实账号配对与实际设备验收是独立阶段。

## 约束
- 不影响看电视功能、DRM、现有系统、电源管理；不修改系统分区、SELinux、Bootloader。
- 不要求待机期间强制常驻。
- 先云端测试。不能将交叉编译成功误报成可用。模拟器中的 ARM translation 仅用于测试，不能视为真实 ARMv7。
- 第一轮使用标准 GitHub hosted runner。无额外付费授权，无 CI 账号秘密，无不受控的 CI 自动重试。
- Android 11 API 30，NDK 28.2.13676358 为第一轮探索选择；Rust 版本取上游源码锁定。
- 公开仓库内只包含通用兼容代码、合成测试和脱敏报告，不上传真实电视信息或登录态。公开仓库创建和发布需有授权。

## 阶段与门禁
1. 接入仓库、获取源码，记录确切 commit、Rust 工具链、依赖图。
2. NDK 编译最小 ARMv7 动态 ELF，并在 Android 11 非 root ADB shell 中直接执行，检查 ARM 32-bit ABI、TLS、线程、64-bit 原子和 Unix socket。失败则调查模拟器的 ARM native bridge 或搭建真实 ARM AOSP 测试环境。
3. 对比 Android ARM64 移植与 Linux ARMv7 移植，优先选择可审计的最小补丁；先跑无补丁基线，不盲目删除功能。
4. 交叉编译 Codex CLI，检查 ELF32、ARM、Android linker、动态库和 SHA256。
5. 同一测试环境运行 --version、help、app-server stdio initialize；之后增加无认证的命令执行协议、日志、内存、进程清理及重复启动测试。
6. 研究上游 complete CLI package 格式、辅助程序、daemon/foreground startup、认证和 Remote enrollment。不能假设 bare CLI 足以配对。
7. 用隔离模拟环境进一步验证启动、TLS、服务生命周期、断线重连和 2GB 限制；实际配对需合法授权及客户端，不使用公开 CI 的真实凭据。
8. 最后提供可回滚 TV 部署包，通过合法授权的 ADB / Codex Remote 环境部署到 /data/local/tmp 的独立路径；真机设备特有差异、待机唤醒、认证及 Remote 操作验收。
9. 仅在门禁通过后才标记对应成熟度并发布候选，真实 TV 验收未完成时明确标记。

## 回报纪律
每次运行记录 commit、runner、NDK、Rust、编译日志、ABI/依赖、运行证据、失败分类、修复和下一步。遇到重复失败先分析根因，不盲目试错。每个阶段保留 checkpoint；如果权限、网络、运行时长或资源受限，汇报确切阻塞，不让用户自己 Debug。
