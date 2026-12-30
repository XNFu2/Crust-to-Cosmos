package main

import (
	"bufio"
	"bytes"
	"crypto/sha256"
	_ "embed"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"strings"
)

//go:embed data.json
var data []byte

const trimTag = "kubejs/data/blueprint/tags/trim_material/generates_overrides.json"
const backupName = "ctc-prism-backup.json"

type release struct {
	Version   string
	Manifest  map[string]any
	Overrides []string
	Jars      map[string]string
}
type records struct{ Manifest, Overrides []byte }
type plan struct {
	dir                     string
	before, after, original records
	backup                  []byte
}

func check(path string, dir bool) error {
	i, e := os.Lstat(path)
	if e != nil {
		return e
	}
	if i.IsDir() != dir || (!dir && !i.Mode().IsRegular()) || i.Mode()&os.ModeSymlink != 0 {
		return fmt.Errorf("拒绝链接或异常文件类型 %s", path)
	}
	return nil
}
func read(p string) ([]byte, error) {
	if e := check(p, false); e != nil {
		return nil, e
	}
	return os.ReadFile(p)
}
func resolve(path string) (string, string, error) {
	root, e := filepath.Abs(path)
	if e != nil {
		return "", "", e
	}
	if n := strings.ToLower(filepath.Base(root)); n == "minecraft" || n == ".minecraft" {
		root = filepath.Dir(root)
	}
	for _, p := range []string{root, filepath.Join(root, "flame")} {
		if e := check(p, true); e != nil {
			return "", "", e
		}
	}
	game := ""
	for _, n := range []string{"minecraft", ".minecraft"} {
		p := filepath.Join(root, n)
		e := check(p, true)
		if errors.Is(e, os.ErrNotExist) {
			continue
		}
		if e != nil {
			return "", "", e
		}
		if game != "" {
			return "", "", errors.New("实例同时含 minecraft 和 .minecraft，无法确定游戏目录")
		}
		game = p
	}
	if game == "" {
		return "", "", errors.New("未找到游戏目录")
	}
	return root, game, check(filepath.Join(game, "mods"), true)
}
func lines(b []byte) []string {
	s := strings.ReplaceAll(strings.TrimPrefix(string(b), "\ufeff"), "\r\n", "\n")
	return strings.Split(strings.TrimSuffix(s, "\n"), "\n")
}
func managed(b []byte) bool {
	section := ""
	var pack, kind []string
	for _, line := range lines(b) {
		line = strings.TrimSpace(line)
		if strings.HasPrefix(line, "[") {
			section = line
			continue
		}
		if section != "" && section != "[General]" {
			continue
		}
		k, v, _ := strings.Cut(line, "=")
		switch strings.TrimSpace(k) {
		case "ManagedPack":
			pack = append(pack, strings.TrimSpace(v))
		case "ManagedPackType":
			kind = append(kind, strings.TrimSpace(v))
		}
	}
	return slices.Equal(pack, []string{"true"}) && slices.Equal(kind, []string{"flame"})
}

func match(b []byte, expected []string) bool {
	got := lines(b)
	if len(got) != len(expected) {
		return false
	}
	want := make(map[string]bool, len(expected))
	for _, v := range expected {
		want[v] = true
	}
	for _, v := range got {
		if v == "json" {
			v = trimTag
		}
		if !want[v] {
			return false
		}
		delete(want, v)
	}
	return len(want) == 0
}

func (r release) validate(rec records) (bool, error) {
	var m map[string]any
	if e := json.Unmarshal(bytes.TrimPrefix(rec.Manifest, []byte("\ufeff")), &m); e != nil {
		return false, e
	}
	normal := reflect.DeepEqual(m, r.Manifest)
	if !normal {
		files, ok := m["files"].([]any)
		if !ok || len(files) != 0 {
			return false, errors.New("清单 files 与内置版本不符")
		}
		m["files"] = r.Manifest["files"]
		if !reflect.DeepEqual(m, r.Manifest) {
			return false, errors.New("Full 清单与内置版本不符")
		}
	}
	paths := slices.Clone(r.Overrides)
	if !normal {
		for n := range r.Jars {
			paths = append(paths, "mods/"+n)
		}
	}
	if !match(rec.Overrides, paths) {
		return normal, errors.New("overrides.txt 与内置清单不符，可能存在增删、重复或改名")
	}
	return normal, nil
}
func (r release) target() records {
	b, _ := json.MarshalIndent(r.Manifest, "", "  ")
	return records{append(b, '\n'), []byte(strings.Join(r.Overrides, "\n") + "\n")}
}
func (r release) verify(game string) error {
	for n, want := range r.Jars {
		p := filepath.Join(game, "mods", n)
		if _, e := os.Lstat(p + ".disabled"); !errors.Is(e, os.ErrNotExist) {
			return fmt.Errorf("发现禁用副本或无法检查 %s.disabled", p)
		}
		if e := check(p, false); e != nil {
			return e
		}
		f, e := os.Open(p)
		if e != nil {
			return e
		}
		h := sha256.New()
		_, e = io.Copy(h, f)
		f.Close()
		if e != nil {
			return e
		}
		if fmt.Sprintf("%x", h.Sum(nil)) != want {
			return fmt.Errorf("SHA-256 不符 %s", p)
		}
	}
	return nil
}

func inspect(path string, rollback bool, catalog []release) (*plan, error) {
	root, game, e := resolve(path)
	if e != nil {
		return nil, e
	}
	fmt.Println("实例目录", root)
	cfg, e := read(filepath.Join(root, "instance.cfg"))
	if e != nil {
		return nil, e
	}
	if !managed(cfg) {
		return nil, errors.New("需要 Prism 管理的 CurseForge 实例")
	}
	p := &plan{dir: root}
	p.before.Manifest, e = read(filepath.Join(root, "flame", "manifest.json"))
	if e != nil {
		return nil, e
	}
	p.before.Overrides, e = read(filepath.Join(root, "flame", "overrides.txt"))
	if e != nil {
		return nil, e
	}
	var head struct{ Version string }
	if e = json.Unmarshal(bytes.TrimPrefix(p.before.Manifest, []byte("\ufeff")), &head); e != nil {
		return nil, e
	}
	i := slices.IndexFunc(catalog, func(r release) bool { return r.Version == head.Version })
	if i < 0 {
		return nil, fmt.Errorf("不支持版本 %q", head.Version)
	}
	r := catalog[i]
	target := r.target()
	normal, invalid := r.validate(p.before)
	if normal && invalid == nil && !rollback {
		if e = r.verify(game); e != nil {
			return nil, e
		}
		fmt.Println(r.Version, "已经是普通包记录，无需迁移。")
		return nil, nil
	}
	p.backup, e = read(filepath.Join(root, backupName))
	if errors.Is(e, os.ErrNotExist) {
		if rollback {
			return nil, errors.New("未找到备份")
		}
		if invalid != nil {
			return nil, invalid
		}
		p.original = p.before
	} else {
		if e != nil {
			return nil, e
		}
		if e = json.Unmarshal(p.backup, &p.original); e != nil {
			return nil, e
		}
		if isNormal, err := r.validate(p.original); isNormal || err != nil {
			return nil, errors.New("备份不是同版 Full 记录")
		}
		if !reflect.DeepEqual(p.before, p.original) && !reflect.DeepEqual(p.before, target) &&
			!(bytes.Equal(p.before.Manifest, target.Manifest) && bytes.Equal(p.before.Overrides, p.original.Overrides)) {
			return nil, errors.New("当前记录与备份或程序写入的内容不一致，拒绝覆盖")
		}
	}
	p.after = target
	if rollback {
		p.after = p.original
	}
	if e = r.verify(game); e != nil {
		return nil, e
	}
	fmt.Printf("%s 已核对 %d 个 JAR 的 SHA-256。\n", r.Version, len(r.Jars))
	if reflect.DeepEqual(p.before, p.after) {
		fmt.Println("记录已恢复，无需写入。")
		return nil, nil
	}
	if rollback {
		fmt.Println("将恢复原始 Full 记录。")
	} else {
		fmt.Printf("将转换为普通包记录，保留 %d 条覆盖路径。\n", len(r.Overrides))
	}
	fmt.Println("仅改写 flame/manifest.json 和 flame/overrides.txt。备份保留在", filepath.Join(root, backupName))
	fmt.Println("不会改动游戏目录。请先关闭游戏和 Prism。")
	return p, nil
}

// Each rename replaces one record. A stopped migration can resume in either
// direction from the single intermediate state (new manifest, old overrides).
func replace(path string, old, next []byte) error {
	if bytes.Equal(old, next) {
		return nil
	}
	f, e := os.CreateTemp(filepath.Dir(path), ".ctc-*")
	if e != nil {
		return e
	}
	defer os.Remove(f.Name())
	_, e = f.Write(next)
	if e == nil {
		e = f.Sync()
	}
	closeErr := f.Close()
	if e != nil {
		return e
	}
	if closeErr != nil {
		return closeErr
	}
	if old == nil {
		// Publish atomically if possible. On volumes without hard links, use
		// exclusive creation and sync before either original is touched.
		if err := os.Link(f.Name(), path); err == nil || errors.Is(err, os.ErrExist) {
			return err
		}
		backup, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if err != nil {
			return err
		}
		if _, err = backup.Write(next); err == nil {
			err = backup.Sync()
		}
		closeErr := backup.Close()
		if err != nil {
			return err
		}
		return closeErr
	}
	b, e := read(path)
	if e != nil {
		return e
	}
	if !bytes.Equal(b, old) {
		return fmt.Errorf("预览后文件发生变化 %s", path)
	}
	return os.Rename(f.Name(), path)
}

func (p *plan) write() error {
	path := filepath.Join(p.dir, backupName)
	if p.backup == nil {
		b, e := json.Marshal(p.original)
		if e != nil {
			return e
		}
		if e = replace(path, nil, b); e != nil {
			return e
		}
		p.backup = b
	}
	if b, e := read(path); e != nil || !bytes.Equal(b, p.backup) {
		return errors.New("备份校验失败，未改动实例记录")
	}
	for name, expected := range map[string][]byte{"manifest.json": p.before.Manifest, "overrides.txt": p.before.Overrides} {
		if b, e := read(filepath.Join(p.dir, "flame", name)); e != nil || !bytes.Equal(b, expected) {
			return fmt.Errorf("预览后文件发生变化 %s", name)
		}
	}
	manifest := func() error {
		return replace(filepath.Join(p.dir, "flame", "manifest.json"), p.before.Manifest, p.after.Manifest)
	}
	overrides := func() error {
		return replace(filepath.Join(p.dir, "flame", "overrides.txt"), p.before.Overrides, p.after.Overrides)
	}
	if reflect.DeepEqual(p.after, p.original) {
		if e := overrides(); e != nil {
			return e
		}
		return manifest()
	}
	if e := manifest(); e != nil {
		return e
	}
	return overrides()
}

func run(in *bufio.Reader, interactive bool) error {
	path := flag.String("instance", "", "Prism 实例根目录或其 minecraft / .minecraft 目录，默认只读预览")
	apply := flag.Bool("apply", false, "执行迁移")
	rollback := flag.Bool("rollback", false, "从同版备份直接恢复")
	flag.Parse()
	if interactive {
		exe, e := os.Executable()
		if e != nil {
			return e
		}
		*path = filepath.Dir(exe)
	}
	if *path == "" || (*apply && *rollback) || flag.NArg() != 0 {
		flag.Usage()
		return errors.New("参数错误")
	}
	var db struct{ Versions []release }
	if e := json.Unmarshal(data, &db); e != nil {
		return e
	}
	if len(db.Versions) == 0 {
		return errors.New("未内置任何版本")
	}
	p, e := inspect(*path, *rollback, db.Versions)
	if e != nil || p == nil {
		return e
	}
	if interactive {
		fmt.Print("确认迁移请输入 YES 并回车，其他输入取消 > ")
		answer, _ := in.ReadString('\n')
		if strings.TrimSpace(answer) != "YES" {
			fmt.Println("已取消。")
			return nil
		}
		again, e := inspect(*path, false, db.Versions)
		if e != nil {
			return e
		}
		if !reflect.DeepEqual(p, again) {
			return errors.New("预览后实例发生变化")
		}
	} else if !*apply && !*rollback {
		fmt.Println("只读预览。添加 -apply 执行迁移。")
		return nil
	}
	if e = p.write(); e != nil {
		return fmt.Errorf("写入未完成，请保留备份，排除错误后重试或使用 -rollback 恢复。%w", e)
	}
	fmt.Println("完成。")
	return nil
}
func main() {
	interactive := len(os.Args) == 1
	in := bufio.NewReader(os.Stdin)
	e := run(in, interactive)
	if e != nil {
		fmt.Fprintln(os.Stderr, "停止，原因是", e)
	}
	if interactive {
		fmt.Print("回车退出。")
		in.ReadString('\n')
	}
	if e != nil {
		os.Exit(1)
	}
}
