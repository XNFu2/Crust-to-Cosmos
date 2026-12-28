"""Check Java 21 proxy selection offline. --head also checks one public Maven URL.

Run python -B tools/server_dist/check_java_proxy.py [--head] [--expect HTTP]
in the distribution checkout. Needs a JDK. No installation or game launch.
"""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pack/server"))
import update


SOURCE = """
import java.net.*;

class CheckProxy {
    public static void main(String[] args) {
        URI uri = URI.create("https://maven.neoforged.net/releases/net/neoforged/bus/8.0.5/bus-8.0.5.jar");
        Proxy.Type selected = ProxySelector.getDefault().select(uri).getFirst().type();
        System.out.println("Maven HTTPS route: " + selected);
        if (!args[0].equals("ANY") && !selected.name().equals(args[0])) System.exit(1);
        if (args.length == 1) return;
        try {
            var conn = (HttpURLConnection) uri.toURL().openConnection();
            conn.setInstanceFollowRedirects(false);
            conn.setConnectTimeout(6000);
            conn.setReadTimeout(6000);
            conn.setRequestMethod("HEAD");
            int status = conn.getResponseCode();
            System.out.println("Maven HEAD: " + status);
            conn.disconnect();
            if (status != 200) System.exit(1);
        } catch (Exception e) {
            System.err.println("Maven HEAD failed: " + e.getClass().getSimpleName());
            System.exit(1);
        }
    }
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--head", action="store_true", help="send a HEAD request to maven.neoforged.net")
    parser.add_argument("--expect", choices=("DIRECT", "HTTP", "SOCKS"), default="ANY")
    parser.add_argument("--system-only", action="store_true", help="compare the previous system-only behavior")
    args = parser.parse_args()
    options = ["-Djava.net.useSystemProxies=true"] if args.system_only else update.java_proxy_options()
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "CheckProxy.java"
        source.write_text(SOURCE, encoding="ascii")
        cmd = [update.java21(), *options, str(source), args.expect]
        if args.head:
            cmd.append("HEAD")
        return subprocess.run(cmd, timeout=30).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.TimeoutExpired:
        sys.exit("Java proxy check timed out.")
    except (OSError, update.Error) as exc:
        sys.exit(str(exc))
