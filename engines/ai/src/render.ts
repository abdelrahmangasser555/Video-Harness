#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { config } from "dotenv";

import { renderScene } from "./index.js";

config();

interface CliArgs {
  project: string;
  sceneId: string;
  propsPath?: string;
  outputPath: string;
  provider: string;
}

function parseArgs(argv: string[]): CliArgs {
  const args: Record<string, string> = {};
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === "--project") args.project = argv[++i];
    else if (token === "--scene") args.sceneId = argv[++i];
    else if (token === "--props") args.propsPath = argv[++i];
    else if (token === "--output") args.outputPath = argv[++i];
    else if (token === "--provider") args.provider = argv[++i];
  }
  if (!args.project || !args.sceneId || !args.outputPath) {
    throw new Error("usage: npm run render -- --project <name> --scene <id> --output <path> [--props <json>] [--provider stub]");
  }
  return {
    project: args.project,
    sceneId: args.sceneId,
    propsPath: args.propsPath,
    outputPath: args.outputPath,
    provider: args.provider ?? "stub",
  };
}

function loadProps(propsPath?: string): Record<string, unknown> {
  if (!propsPath) return {};
  const raw = readFileSync(resolve(propsPath), "utf8");
  return JSON.parse(raw) as Record<string, unknown>;
}

async function main(): Promise<void> {
  const args = parseArgs(process.argv.slice(2));
  const props = loadProps(args.propsPath);
  mkdirSync(dirname(resolve(args.outputPath)), { recursive: true });

  const result = await renderScene(
    {
      project: args.project,
      sceneId: args.sceneId,
      props,
      outputPath: resolve(args.outputPath),
    },
    args.provider,
  );

  console.log(result.outputPath);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
