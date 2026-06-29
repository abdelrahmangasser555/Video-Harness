export type EngineName = "remotion" | "manim" | "ai";

export type SceneProps = Record<string, unknown>;

export interface RenderRequest {
  project: string;
  sceneId: string;
  props: SceneProps;
  outputPath: string;
}

export interface RenderResult {
  outputPath: string;
  provider: string;
  metadata: Record<string, unknown>;
}

export interface AssetProvider {
  readonly name: string;
  render(request: RenderRequest): Promise<RenderResult>;
}
