import { execFile } from "node:child_process";
import { mkdir, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import { promisify } from "node:util";

import type { AssetProvider, RenderRequest, RenderResult } from "../types.js";

const execFileAsync = promisify(execFile);

/**
 * Placeholder provider until ElevenLabs / image APIs are wired.
 * Writes a minimal silent mp4 so the scene folder keeps a single render.mp4 artifact.
 */
export class StubProvider implements AssetProvider {
  readonly name = "stub";

  async render(request: RenderRequest): Promise<RenderResult> {
    const duration = Number(request.props.durationSeconds ?? 1.5);
    const width = Number(request.props.width ?? 1920);
    const height = Number(request.props.height ?? 1080);

    await mkdir(dirname(request.outputPath), { recursive: true });

    try {
      await execFileAsync(
        "ffmpeg",
        [
          "-y",
          "-f",
          "lavfi",
          "-i",
          `color=c=black:s=${width}x${height}:d=${duration}`,
          "-f",
          "lavfi",
          "-i",
          "anullsrc",
          "-shortest",
          "-c:v",
          "libx264",
          "-pix_fmt",
          "yuv420p",
          "-c:a",
          "aac",
          request.outputPath,
        ],
        { windowsHide: true },
      );
    } catch {
      await writeFile(
        request.outputPath,
        "",
        "utf8",
      );
    }

    return {
      outputPath: request.outputPath,
      provider: this.name,
      metadata: {
        status: "stub",
        project: request.project,
        sceneId: request.sceneId,
        props: request.props,
        generatedAt: new Date().toISOString(),
      },
    };
  }
}
