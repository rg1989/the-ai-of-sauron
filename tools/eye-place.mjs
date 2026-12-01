// Where the headless screens of tools/eye.mjs run: on this Mac, or on another machine over SSH.
//
//   place(root) -> {name, most, running(), launch(port, flags), reach(port, url)}
//     running()            how many headless screens run there now
//     launch(port, flags)  start a Chrome there with these flags and its own profile for that port
//     reach(port, url)     make the DevTools port of that Chrome answer on this Mac, and let that Chrome load `url`
//                          when it is a page of this Mac (localhost, 127.0.0.1, *.localhost)
//
// The remote place is chosen by recordings/eye-remote.json (git-ignored):
//   {"host": "testbox", "chrome": "/usr/bin/chromium", "dir": "/home/<user>/ai-dm-runner", "most": 3,
//    "flags": ["--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=gl-egl"]}
// One SSH connection is kept open (a control socket in /tmp) and carries every forward: a local one per DevTools
// port, a remote one per page port. The other machine holds the Chrome, its profiles, a copy of the big files
// (art/, web/vendor/) and tools/eye_proxy.py, which serves those from the copy and sends the rest to this Mac.

import { execFileSync, execSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

const MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const MAC_FLAGS = ["--enable-unsafe-swiftshader"];
const LOCAL_MOST = 2; // this Mac has 16 GB and a screen takes about 1.4 GB
const SHIFT = 20000; // a page port P of this Mac is reached on the other machine as P + SHIFT (tools/eye_proxy.py)

function local(root) {
  return {
    name: "this Mac",
    most: LOCAL_MOST,
    running() {
      const lines = execSync("ps -Ao args").toString().split("\n");
      return lines.filter((line) => line.startsWith(MAC_CHROME) && line.includes("--headless=new")).length;
    },
    launch(port, flags) {
      const profile = join(root, "recordings", `chrome-eye-${port}`);
      mkdirSync(profile, { recursive: true });
      const args = [...flags, ...MAC_FLAGS, `--user-data-dir=${profile}`];
      spawn(MAC_CHROME, args, { detached: true, stdio: "ignore" }).unref();
    },
    reach() {},
  };
}

function ssh(config, args, quiet = false) {
  const socket = `/tmp/eye-${config.host}.sock`;
  const base = ["-o", "BatchMode=yes", "-o", "ControlMaster=auto", "-o", `ControlPath=${socket}`];
  const options = [...base, "-o", "ControlPersist=7200"];
  try {
    return execFileSync("ssh", [...options, ...args], { stdio: ["ignore", "pipe", "pipe"] }).toString();
  } catch (error) {
    if (quiet) return "";
    throw new Error(`ssh ${config.host}: ${error.stderr?.toString().trim() || error.message}`);
  }
}

// One forward on the open connection; asking twice for the same one fails and that is fine.
function forward(config, kind, from, to) {
  ssh(config, ["-O", "forward", kind, `${from}:127.0.0.1:${to}`, config.host], true);
}

function pagePort(url) {
  if (!url || !/^https?:/.test(url)) return null;
  const { hostname, port } = new URL(url);
  const mine = hostname === "localhost" || hostname === "127.0.0.1" || hostname.endsWith(".localhost");
  return mine && port ? Number(port) : null;
}

// The files a page loads live on the other machine too, so only the page, the API and the event stream go
// through the tunnel. art/ and web/vendor/ are copied when a screen starts; scripts, styles and the content the
// game shows (kit, catalog, zones: never the acts, which hold the DM's secrets) before every page load.
function syncArt(root, config) {
  const art = ["kit", "models", "portraits", "cutscenes"].map((folder) => join(root, "art", folder));
  rsync(config, ["--delete", ...art.filter(existsSync), `${config.host}:${config.dir}/art/`]);
  rsync(config, ["--delete", join(root, "web", "vendor"), `${config.host}:${config.dir}/web/`]);
  rsync(config, [join(root, "tools", "eye_proxy.py"), `${config.host}:${config.dir}/`]);
}

function syncCode(root, config) {
  const web = ["js", "css", "dev"].map((folder) => join(root, "web", folder)).filter(existsSync);
  rsync(config, ["--delete", ...web, `${config.host}:${config.dir}/web/`]);
  const shown = [
    "--include=/kit/***",
    "--include=/catalog/***",
    "--include=/worlds/",
    "--include=/worlds/*/",
  ];
  const zones = ["--include=/worlds/*/zones/***", "--exclude=*"];
  const from = join(root, "content") + "/";
  rsync(config, ["--delete", ...shown, ...zones, from, `${config.host}:${config.dir}/content/`]);
}

function rsync(config, args) {
  const via = `ssh -o BatchMode=yes -o ControlPath=/tmp/eye-${config.host}.sock`;
  execFileSync("rsync", ["-a", "-e", via, ...args], { stdio: ["ignore", "ignore", "pipe"] });
}

// A page of this Mac on port P: the other machine listens on P (tools/eye_proxy.py: big files from its own copy,
// the rest through the tunnel on P + SHIFT).
function servePage(config, port) {
  forward(config, "-R", port + SHIFT, port);
  const listening = `ss -ltn | grep -q '127.0.0.1:${port} '`;
  const proxy = `nohup python3 ${config.dir}/eye_proxy.py ${port} ${config.dir} >/dev/null 2>>${config.dir}/proxy.log &`;
  ssh(config, [config.host, `${listening} || (${proxy})`]);
}

function remote(root, config) {
  return {
    name: config.host,
    most: config.most || 6,
    running() {
      // a browser's main process: it has the DevTools port among its arguments and no --type
      const count = "ps -eo args | grep -- '--remote-debugging-[p]ort=' | grep -vc -- '--type=' || true";
      const out = ssh(config, [config.host, count]);
      return Number(out.trim()) || 0;
    },
    launch(port, flags) {
      syncArt(root, config);
      syncCode(root, config);
      const profile = `${config.dir}/profiles/eye-${port}`;
      const all = [...flags, ...(config.flags || []), `--user-data-dir=${profile}`];
      const quoted = all.map((flag) => `'${flag.replace(/'/g, "'\\''")}'`).join(" ");
      const command = `mkdir -p ${config.dir}/profiles && (nohup ${config.chrome} ${quoted} >/dev/null 2>&1 &)`;
      ssh(config, [config.host, command]);
    },
    reach(port, url) {
      ssh(config, [config.host, "true"]); // opens the shared connection when it is not open yet
      forward(config, "-L", port, port);
      const served = pagePort(url);
      if (!served) return;
      syncCode(root, config);
      servePage(config, served);
    },
  };
}

export function place(root) {
  const file = process.env.EYE_REMOTE || join(root, "recordings", "eye-remote.json");
  if (!existsSync(file)) return local(root);
  return remote(root, JSON.parse(readFileSync(file, "utf8")));
}
