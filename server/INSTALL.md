# Crust to Cosmos 服务端安装与更新

轻量安装包与同版本完整服务端 ZIP 提供相同的游戏内容。只需选用一种安装方式。请先核对来源、版本和 SHA-256。群内的 Server-Installer.zip 默认读取随附的版本清单，不能自动获取 QQ 群文件。

## 新建服务端

1. 准备 Python 3.11 或更高版本，以及 64 位 Java 21。确认命令行可以找到 java。把安装包完整解压到一个空目录。
2. Windows 双击 install.bat，Linux 运行 sh install.sh。核对目标目录、整合包版本和文件变更后输入 y。脚本下载并校验所需的第三方模组和 NeoForge，安装配套模组、配置及脚本。首次安装需要联网。下载中断后可在原目录重试。
3. 确认安装成功，再用 run.bat 或 sh run.sh 启动。首次启动会生成 eula.txt，请阅读并自行决定是否同意。脚本不会自动接受协议或启动游戏。

## 更新已经安装的服务端

停服，完整备份整个服务端目录，包括世界、玩家数据、个人配置和隐藏的 .ctc 目录。把新版轻量安装包解压到一个单独的空目录。在新解压的目录里打开终端，使用旧服务端根目录的实际路径。

    .\install.bat --target "D:\CTC-Server" --interactive
    sh install.sh --target "/srv/ctc" --interactive

只运行适合当前系统的那一行。先看版本和变更摘要，再按 y 确认。去掉 --interactive 可以只预览。已使用 Beta.1 脚本安装的服务端可直接这样更新，请保留旧服的 .ctc/server-manifest.json。以后也用新版安装包指向原服务端，避免重新运行旧版脚本退回旧清单。

- 脚本只同步清单管理的文件。未变化的模组不会重新下载。替换或移除的文件及原清单备份到 .ctc/backup-*，这份备份不含存档。回滚时用停服前完整备份一起恢复。
- 遇到冲突时会停止。比如旧版自行生成了不同的 config/servercore/optimizations.yml，应先备份，核对后再移开冲突文件，重试并按需合并服主设置。不要直接覆盖目录。
- 如果以前手工解压过完整服务端，优先用 --previous 指向对应版本的 server-manifest.json。没有历史清单时，仔细检查未知 JAR 后才能用 --adopt 接管。未知 JAR 会保留。NeoForge 版本变化需另行迁移。
- 下载失败时可将同名且摘要一致的模组放入 .ctc/imports/ 后重试。可通过 --threads 1 到 32 调整下载并发数，默认 8。

## 更新来源

默认使用随包清单。从 Beta.2 开始，可以用 --source 指向可信的新版安装 ZIP、解压目录或提供更新文件的 HTTPS 目录。需要每次运行都检查固定来源时，在脚本旁的 source.txt 写入一行受信任的绝对路径或 HTTPS 目录。脚本会在运行时检查版本并列出差异，确认后更新。换用新来源前请检查其可信度。

如果收到的是小型在线入口 ctc-server.zip，它不含本地清单。没有 source.txt 时需要指定 --source 或按提示输入来源。配置了 GitHub Release 来源的入口支持 --tag 和 --latest，首次安装可按 release.json 锁定版本。后续默认检查 latest，需来源实际提供对应附件。

Beta 服务端包含 MC Dev Bridge Data 0.3.1 和配套脚本。保持 online-mode=true，只给可信管理员 OP。经认证且拥有至少 2 级 OP 的人员可以提交持久化数据变更。完整开发桥不随包提供。
