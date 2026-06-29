import { StubProvider } from "./providers/stub.js";
import type { AssetProvider, RenderRequest, RenderResult } from "./types.js";

const providers: Record<string, AssetProvider> = {
  stub: new StubProvider(),
};

export function getProvider(name: string): AssetProvider {
  const provider = providers[name];
  if (!provider) {
    throw new Error(`unknown AI provider: ${name}`);
  }
  return provider;
}

export async function renderScene(request: RenderRequest, providerName = "stub"): Promise<RenderResult> {
  return getProvider(providerName).render(request);
}
