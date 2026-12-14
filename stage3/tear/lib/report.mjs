// One JSON file per contract under tear/run/, because tear's PASS line carries only the verdict and
// not the numbers (maxRunning, which params were rejected, how many frames a cancel left behind).
// Nothing here touches stage3/run/ — that socket+state dir belongs to the dev daemon.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const REPORT_DIR = fileURLToPath(new URL("../run/", import.meta.url));

export function writeReport(name, payload) {
  fs.mkdirSync(REPORT_DIR, { recursive: true });
  const file = path.join(REPORT_DIR, name + ".json");
  fs.writeFileSync(file, JSON.stringify(payload, null, 2) + "\n");
  return file;
}
