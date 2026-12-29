# CTC 服务端构建工具

需要 Python 3.11+，在本目录执行。将 $instance 指向 Prism 实例根目录，其中包含 pack 和 minecraft。输出目录应已存在，目标 ZIP 必须是新文件。

```powershell
$instance = '<Prism instance root>'
$kit = '<Bridge build>/distributions/mc_dev_bridge-0.3.1-data-kit.zip'
python -B check_dependencies.py --instance "$instance"
python -B build.py --instance "$instance" --bridge-kit "$kit"
python -B build.py --instance "$instance" --bridge-kit "$kit" --write .\Server.zip
python -B test_server.py
```

- build.py 读取 pack/pack.toml 的 version。仅 x.y.z-beta.N 需要 --bridge-kit，其余版本须去掉此参数。只取已锁定 SHA-256 的接收端 JAR 和脚本。省略 --write 时只读预检。写入时输出 ZIP 的 SHA-256。成功返回 0，校验或文件错误返回 1，参数错误返回 2。
- mods.json 的 server、client 和 local 对照 Prism 的 minecraft/mods/.index 及本地文件名。保留原分类说明和 modrinthOnly 数据。构建器直接打入服务端 JAR，校验索引哈希和配套版本。需在内存中容纳全部服务端文件。
- 使用 pack/sync-manifest.json 的排除规则和配置白名单，跳过客户端菜单，YAML 只取 servercore/optimizations.yml。仅在 ZIP 内修正 FML 早期窗口。KubeJS 取 config/common.json、启动与服务端 JS、data 中的 JSON 和 mcfunction。新增类型需先复核。
- check_dependencies.py 只读检查基础模组、声明的 JarJar、必需依赖 ID、配套精确可选依赖和脚本直接引用的模组类。build.py 还将 Beta 接收端加入依赖检查。无法覆盖所有版本范围、动态引用、JarJar 实际选择或运行时兼容。
- test_server.py 使用本目录下的临时目录做离线测试。ZIP 仅含 mods、config、kubejs，需另备匹配的 NeoForge 服务端。构建器不联网，不安装或启动游戏。
