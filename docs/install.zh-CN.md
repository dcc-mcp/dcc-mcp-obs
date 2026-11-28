# 安装与生命周期

## 安全模型

推荐的 shared-runtime 包同时包含 runtime 与 adapter wheel、运行时 manifests、
精确匹配的原生插件和跨平台安装入口。manifest 会绑定产品、版本、平台、每个文件
路径、大小和 SHA-256；发布器还会验证内嵌原生插件与单独发布的原生 artifact 字节
完全一致。当前版本需要 Python 3.10+ 作为一次性 bootstrap 解释器；真正的原生 runtime
launcher 发布前不会宣称“无需系统 Python”。

安装器拒绝路径穿越、链接、多链接 receipt、平台不匹配、成员漂移和 Windows
非可移植别名。receipt 会记录精确的受管理文件路径；verify 忽略无关条目，但任何
受管理路径漂移仍会失败关闭。upgrade 与 uninstall 只修改已验证的受管理文件，保留
操作者自有条目，并且仅在受管理目录为空时才移除它。文件在目标旁暂存；发布失败时
恢复此前由 receipt 管理的安装。

## 命令

从 Agent 或其他工作目录启动 OBS Studio 时，使用 adapter wheel 提供的命令。它把子进程的工作目录设为可执行文件所在目录，让 Windows OBS 能找到语言文件和其他资源。命令返回新进程的 PID，控制 OBS 前还需确认插件就绪。

```powershell
dcc-mcp-obs-launch-studio --obs-executable "C:\Program Files\obs-studio\bin\64bit\obs64.exe"
```

Windows 无人值守运行时，给独立的 OBS 便携副本传入 `--portable --multi`。
在 OBS 32.2.1 上，即使副本中留有上次异常退出的标记，也能正常启动。
核对返回的 PID 和插件就绪状态。结束时停止本次运行开启的录制、直播、回放缓冲或虚拟摄像头。
确认所有输出均已停止后调用 `request_graceful_shutdown`。OBS 接受请求后，
关闭 WebSocket 客户端，并等待该进程退出。

先使用 Core 安装规划器。它会把本仓库维护的安装说明作为第一个 next step，且不会
静默修改 OBS 插件目录：

```console
dcc-mcp-cli install --dcc-type obs
```

解压对应平台的 `*-runtime.zip` 后，先查看零修改计划，再显式批准安装：

```powershell
.\install.ps1 -DryRun
.\install.ps1 -Yes
```

```bash
bash install.sh --dry-run
bash install.sh --yes
```

安装器会先验证包内所有文件，再安装精确的 runtime/adapter wheel 和原生插件。只有
包装脚本成功启动 Python 后，安装器才承诺输出单个 JSON 报告，其中包含
`DCC_MCP_RUNTIME_ROOT` 与精确启动命令；Python 启动前的 shell 级错误由包装脚本直接报告。
运行时进程会把
`DCC_MCP_PYTHON_EXECUTABLE` 设置为自己的解释器；多 DCC 工作站不要全局持久化这个
通用变量。

可选的 PyPI/源码安装：

```console
dcc-mcp-obs-install install --plugin-archive <bundle> --sha256 <digest>
dcc-mcp-obs-install upgrade --plugin-archive <bundle> --sha256 <digest>
dcc-mcp-obs-install status
dcc-mcp-obs-install verify
dcc-mcp-obs-install uninstall
```

所有命令都支持 `--plugin-dir` 指定操作者拥有的 OBS 插件目录，并支持 `--dry-run`
生成零修改计划。每次调用只输出一个 Install SOP v1 JSON 文档，稳定退出码族为：
`0` 成功、`10` 预检、`20` 获取、`30` 安装、`40` 验证。
文件安装结果为 `requires_restart`，仅文件层的 status/verify 结果为 `partial`；
在 sidecar 观察到精确的真实 OBS 插件会话前，两者都保持
`verify.directly_usable=false` 和 `LIVE_OBS_VERIFICATION_REQUIRED`。

shared-runtime 安装器会读取包内由 Release 绑定的 `native/dcc-mcp-obs-plugin.zip`，
把验证过的 digest 传给同一份 Install SOP 实现，不会形成第二套安装逻辑。

默认插件目录遵循 OBS 的平台布局。Windows 使用
`%PROGRAMDATA%\obs-studio\plugins\dcc-mcp-obs`；macOS 与 Linux 仍使用当前用户的
OBS 插件目录。只有当 OBS 本身已配置为扫描另一个由操作者拥有的目录时，才应传入
`--plugin-dir`。

在 Linux 和 macOS 上，成功的文件系统验证是同步的时间点验证，不代表持久锁。
未特权 POSIX 进程既不能撤销已打开写描述符的能力，也不能在操作者自有父目录保持
可写时固定受管理根目录名称。因此安装器会在返回前恢复内部验证 guard，并在
`next_steps` 中发布 `POSIX_REVERIFY_BEFORE_USE`。依赖已安装文件前应立即重新运行
`status` 或 `verify`；之后发生的任何命名空间或内容漂移都会在该后续命令中失败关闭。

安装、升级或卸载已加载的原生插件前应关闭 OBS。安装完成后启用 OBS WebSocket，
只通过 `DCC_MCP_OBS_WEBSOCKET_PASSWORD` 设置密码，重启 OBS，再用精确 OBS PID
启动 sidecar，并运行 `dcc-mcp-cli wait-ready --dcc-type obs` 验证注册和就绪状态。
