# VideoOS AI Engine

TypeScript/Node engine for AI-generated assets (images, clips, ElevenLabs voiceover).

See [`../AGENTS.md`](../AGENTS.md) for responsibilities and scene workflow.

## Setup

```bash
cd engines/ai
npm install
cp .env.example .env   # add API keys
```

## Render / generate

```bash
npm run render -- \
  --project project_test_001 \
  --scene voiceover_intro \
  --props projects/project_test_001/voiceover_intro/props.json \
  --output ../../projects/project_test_001/scenes/voiceover_intro/render.mp4
```

Provider implementations live in `src/providers/`. Scene configs live in
`projects/<project_name>/<scene_id>/`.
