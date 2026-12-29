# CTC 服务端构建工具

需要 Python 3.11+，在本目录执行。将 $instance 指向 Prism 实例根目录，其中包含 pack 和 minecraft。输出目录应已存在，目标 ZIP 必须是新文件。

```powershell
$instance = '<Prism instance root>'
$kit = '<Bridge build>/distributions/mc_dev_bridge-0.3.1-data-kit.zip'
python -B check_dependencies.py --instance "$instance"
python -B build.py --instance "$instance" --bridge-kit "$kit"
python -B build.py --instance "$instance" --bridge-kit "$kit" --write .\Server.zip --installer .\Server-Installer.zip
python -B -m unittest discover -b
```

- build.py 读取 pack/pack.toml 的 version。仅 x.y.z-beta.N 需要 --bridge-kit，其余版本须去掉此参数。只取已锁定 SHA-256 的接收端 JAR 和脚本。省略 --write、--installer 和 --assets 时只读预检。写入时输出 ZIP 的 SHA-256。成功返回 0，校验或文件错误返回 1，参数错误返回 2。
- mods.json 的 server、client 和 local 对照 Prism 的 minecraft/mods/.index 及本地文件名。保留原分类说明和 modrinthOnly 数据。构建器直接打入服务端 JAR，校验索引哈希和配套版本。需在内存中容纳全部服务端文件。
- 使用 pack/sync-manifest.json 的排除规则和配置白名单，跳过客户端菜单，YAML 只取 servercore/optimizations.yml。仅在 ZIP 内修正 FML 早期窗口。KubeJS 取 config/common.json、启动与服务端 JS、data 中的 JSON 和 mcfunction。新增类型需先复核。
- check_dependencies.py 只读检查基础模组、声明的 JarJar、必需依赖 ID、配套精确可选依赖和脚本直接引用的模组类。build.py 还将 Beta 接收端加入依赖检查。无法覆盖所有版本范围、动态引用、JarJar 实际选择或运行时兼容。
- 构建器不联网，不安装或启动游戏。日常从主实例运行 tools/release_bundle.py，产出带版本的完整 ZIP 和轻量安装包。源文件与安装包的用法分别在本页和 [INSTALL.md](INSTALL.md)。

## 同一份服务端的两种安装方式

- --write 生成完整 ZIP，只含 mods、config、kubejs，另备匹配的 NeoForge 服务端。
- --installer 生成轻量安装包，含启动安装的两个脚本、update.py、使用说明、任务书已审核回写表、server-manifest.json、server-overrides.zip 和 ctc-companion.jar。第三方 JAR 使用对应的索引和摘要，Beta Data 和适配脚本放在 overrides 内。群包不绑定公网源。
- 升级用新版安装脚本读取已安装的 .ctc/server-manifest.json，保护本地改动和未托管文件。只有经人工核对的任务书回写才能通过 import_quest_writebacks.py 的显式审批流程加入 quest-writebacks.json。

## 可选更新源

需要托管更新文件时，给同一次构建另加 --assets NEW_DIRECTORY，生成三份清单及载荷文件和 ctc-server.zip 入口。已配置更新目录的服主只需再次运行脚本。添加 --repository OWNER/REPO 可让这个入口使用对应的 GitHub Release 来源，可选 --release-tag TAG 只锁定首次安装。未配置来源的入口需由服主指定 --source。上述参数不改变群包。构建只生成本地文件，QQ 群 Beta 不自动上传、发布或切换到 GitHub。

## 离线测试

在本目录执行下列命令。脚本使用临时目录，禁止联网下载，失败返回非零。旧版第三方 JAR 必须能在完整 ZIP 中按摘要找到。--fresh 还会通过本地导入完成一次整合包文件安装，预留约 2 GiB 空间。

```powershell
python -B rehearse_update.py --previous "<old installer ZIP>" --installer "<new installer ZIP>" --full "<full server ZIP>" --fresh
```
