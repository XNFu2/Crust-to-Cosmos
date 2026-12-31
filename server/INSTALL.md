# Crust to Cosmos 服务端安装与更新

轻量安装包与同版本完整服务端 ZIP 提供相同的游戏内容。只需选用一种安装方式。请先核对来源、版本和 SHA-256。群内的 Server-Installer.zip 默认读取随附的版本清单，不能自动获取 QQ 群文件。

从 `0.3.0-beta` 开始，内测版不再追加序号。更新前停服并完整备份，保留原目录的 `.ctc` 安装记录。请先将单文件安装器更新至支持新格式的版本，或使用目标版本轻量包附带的 `update.py`。单文件安装器 1.3.1 无法识别新格式。

对于已托管的服务端（包含 `.ctc/server-manifest.json`），可直接用新版安装器或 `update.py` 跨版本升级。先核对预览：新版未改动的文件会继续保留本地修改；新版需要更新、新增纳管或移除但本地内容不一致的文件（如模组首启生成配置、任务书回写或本地改动）会以 `backup & replace` / `backup & remove` 列出。按 `Y` 确认会自动备份到 `.ctc/backup-*` 再写入；按 `K` 确认（或命令行加 `--keep-local`）可保留这些本地有差异的 `config/` 和 `kubejs/` 文件，同时正常同步其余更新（不影响清理多余旧版配套/Bridge JAR）。升级完成后会提示本次备份路径，如有手改可对照合回。若需长期跳过特定 `config/` 或 `kubejs/` 文件不被升级覆盖，可在 `.ctc/keep.txt` 中每行填写一个相对路径（支持 `#` 注释）。全新安装或 `--adopt` 接管陌生目录时仍会拦截冲突，避免误覆盖。

**旧世界请先用完整副本试升。** 本版移除了 Survivalist Essentials。旧区块加载时可能提示 `survivalistessentials:stone_loose_rock -> using default`，地面上的旧碎石可能消失。升级前先停服，备份整个目录并保留原版程序。安装器生成的 `.ctc/backup-*` 不含世界和玩家数据。需要回退时，请停服并恢复升级前的完整副本。

升级已托管服务端时，保留原目录中的 `.ctc`，停服并完整备份后直接选择原服务端文件夹即可。预览会列出需要备份并更新的本地差异文件；确认后写入前自动备份到 `.ctc/backup-*`。长期不想被覆盖的 `config/` 或 `kubejs/` 文件可写入 `.ctc/keep.txt`（每行一个相对路径，支持 `#` 注释）。

## 新建服务端

1. 准备 Python 3.11 或更高版本。将安装包完整解压到空目录。NeoForge 需要 PATH 中的 64 位 Java。建议使用 Java 21，脚本也允许更高版本，包括 Java 25。更高版本的模组兼容性须另行验证。
2. Windows 双击 install.bat，Linux 运行 sh install.sh。核对目标目录、整合包版本和文件变更后输入 y。脚本先校验并保存模组、配置、脚本和安装记录，之后检查 Java 并安装 NeoForge。
3. 确认安装成功，再用 run.bat 或 sh run.sh 启动。首次启动会生成 eula.txt，请阅读并自行决定是否同意。脚本不会自动接受协议或启动游戏。

## 安装中断

- 请保留原目录及隐藏的 `.ctc`。旧脚本在下载完模组后中断，仍有可能留下 `.ctc/downloads/` 缓存。Linux 可用 `ls -la .ctc` 查看。换用修正版脚本时先备份原 `update.py`，保留同版清单与其他文件。重新运行会按摘要复用缓存，只补缺失或校验不符的模组。
- 出现 `installation record retained` 表示包已保存，NeoForge 仍未装完。修正提示中的 Java 或网络问题后，回到原解压目录，运行 `sh install.sh` 或 `install.bat`。若之前指定过 `--target`，继续使用相同路径并加 `--interactive`。预览会提示只补装 NeoForge，确认后才执行。重试默认使用本地记录，不受在线最新版变化影响。
- 如果提示启动脚本不完整、目录已改变或版本不符，先人工核对，勿删除标记强行重装。安装器不会主动更新 Java、调整内存或启动服务。

## 更新已经安装的服务端

停服，完整备份整个服务端目录，包括世界、玩家数据、个人配置和隐藏的 .ctc 目录。把新版轻量安装包解压到一个单独的空目录。在新解压的目录里打开终端，使用旧服务端根目录的实际路径。

    .\install.bat --target "D:\CTC-Server" --interactive
    sh install.sh --target "/srv/ctc" --interactive

只运行适合当前系统的那一行。先看版本和变更摘要，再按 y 确认。去掉 --interactive 可以只预览。已使用 Beta.1 脚本安装的服务端可直接这样更新，请保留旧服的 .ctc/server-manifest.json。以后也用新版安装包指向原服务端，避免重新运行旧版脚本退回旧清单。

- 脚本只同步清单管理的文件。未变化的模组不会重新下载。替换或移除的文件及原清单备份到 .ctc/backup-*，这份备份不含存档。回滚时用停服前完整备份一起恢复。
- 已托管服务端升级时，旧版自行生成或修改过的文件若被新版更新，预览会标出 `backup & replace` / `backup & remove` 并在写入前自动备份到 `.ctc/backup-*`，完成后可按需对照合回；不想被覆盖的 `config/` 或 `kubejs/` 路径可写入 `.ctc/keep.txt`。全新安装或未托管目录遇到冲突仍会停止，避免误覆盖目录。
- 如果以前手工解压过完整服务端，优先用 --previous 指向对应版本的 server-manifest.json。没有历史清单时，仔细检查未知 JAR 后才能用 --adopt 接管。未知 JAR 会保留。NeoForge 版本变化需另行迁移。
- 下载失败时可将同名且摘要一致的模组放入 .ctc/imports/ 后重试。可通过 --threads 1 到 32 调整下载并发数，默认 8。

## 更新来源

默认使用随包清单。从 Beta.2 开始，可以用 --source 指向可信的新版安装 ZIP、解压目录或提供更新文件的 HTTPS 目录。需要每次运行都检查固定来源时，在脚本旁的 source.txt 写入一行受信任的绝对路径或 HTTPS 目录。脚本会在运行时检查版本并列出差异，确认后更新。换用新来源前请检查其可信度。

如果收到的是小型在线入口 ctc-server.zip，它不含本地清单。没有 source.txt 时需要指定 --source 或按提示输入来源。配置了 GitHub Release 来源的入口支持 --tag 和 --latest，首次安装可按 release.json 锁定版本。后续默认检查 latest，需来源实际提供对应附件。

Beta 服务端包含 MC Dev Bridge Data 0.3.1 和配套脚本。保持 online-mode=true，只给可信管理员 OP。经认证且拥有至少 2 级 OP 的人员可以提交持久化数据变更。完整开发桥不随包提供。
