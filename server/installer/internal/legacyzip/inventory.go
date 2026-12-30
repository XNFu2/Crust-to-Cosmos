// Package legacyzip records original top-level files of historical installer ZIPs.
package legacyzip

// Inventory returns a fresh filename-to-SHA256 map for each verified release.
// To refresh offline, verify each archive against its adjacent SHA256SUMS.txt,
// then hash the selected uncompressed root entries without newline conversion
// (Python: hashlib.sha256(z.read(name)).hexdigest() with zipfile.ZipFile).
func Inventory() map[string]map[string]string {
	return map[string]map[string]string{
		"0.2.0-beta.1": {
			"README.md":             "cc949b627f9b1a8d87faac94e0a6fb0a419dde29ba0675917a96d25fb86eee63",
			"ctc-companion.jar":     "82ba6a44fbdd19023c9b0cca3c53110d0c5bea27ee314f5405fdc477423a1f03",
			"install.bat":           "f20bf8165ae296b34be5cdce0773003171f52757970c1863f5e682c6fbd306d0",
			"install.sh":            "09cd5991d639da60423dba6ed508addfd3c310c753750aa3b06f48735dc88097",
			"quest-writebacks.json": "c00f696b95e94b91f90e5356f6c4084c498aed5c581720da5f7f8e6eafe83fd1",
			"server-manifest.json":  "3e7482b293f4b8b5a49937bd195acfdfab5718eae2a8cec7d321e9e0e4c78f5f",
			"server-overrides.zip":  "e380a4ce2a16f84b950cadfbf11893bb579d0fcf69844d1d98df4824f239e19d",
			"update.py":             "bbf7e79237613c5ea3b5ab9fba53534e18511ee65f176b3c2050448570955f87",
		},
		"0.2.0-beta.2": {
			"README.md":             "e85a2270b240d7a46c0f422a312e1fbc6a3e772d372a8df25b196ad00ea97189",
			"ctc-companion.jar":     "82ba6a44fbdd19023c9b0cca3c53110d0c5bea27ee314f5405fdc477423a1f03",
			"install.bat":           "f20bf8165ae296b34be5cdce0773003171f52757970c1863f5e682c6fbd306d0",
			"install.sh":            "09cd5991d639da60423dba6ed508addfd3c310c753750aa3b06f48735dc88097",
			"quest-writebacks.json": "c00f696b95e94b91f90e5356f6c4084c498aed5c581720da5f7f8e6eafe83fd1",
			"server-manifest.json":  "04703a5be19e60bdf0d51b0deb22077df554e7356ead68152ffc01b02029b73c",
			"server-overrides.zip":  "697953cde2fc0189b330c855d7a79fe461f854e94c2f08bc3f7890bb830eb0db",
			"update.py":             "38c58e0ea1becb6daeedcaa9de1ec6550ad1ca4b0d08ed8f98c2605cd1d31f63",
		},
	}
}
