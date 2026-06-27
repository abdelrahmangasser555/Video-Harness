"""Layer stack utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.models.composition import Layer


def create_layer(
    layer_id: str,
    layer_type: str,
    source: Path | None = None,
    *,
    position: str = "center",
    scale: float = 1.0,
    opacity: float = 1.0,
    start_time: float = 0.0,
    duration: float | None = None,
    z_index: int = 0,
    metadata: dict[str, Any] | None = None,
) -> Layer:
    """Create a typed composition layer."""
    return Layer(
        id=layer_id,
        type=layer_type,  # type: ignore[arg-type]
        source=source,
        position=position,  # type: ignore[arg-type]
        scale=scale,
        opacity=opacity,
        start_time=start_time,
        duration=duration,
        z_index=z_index,
        visible=True,
        metadata=metadata or {},
    )


def merge_layers(layers: list[Layer]) -> list[Layer]:
    """Merge and sort layers by z-index."""
    return sorted(layers, key=lambda layer: layer.z_index)


def duplicate_layer(layer: Layer, new_id: str) -> Layer:
    """Duplicate a layer with a new identifier."""
    payload = layer.model_dump()
    payload["id"] = new_id
    return Layer.model_validate(payload)


def remove_layer(layers: list[Layer], layer_id: str) -> list[Layer]:
    """Remove a layer by identifier."""
    return [layer for layer in layers if layer.id != layer_id]


def reorder_layers(layers: list[Layer], ordered_ids: list[str]) -> list[Layer]:
    """Reorder layers according to ``ordered_ids``."""
    lookup = {layer.id: layer for layer in layers}
    reordered = [lookup[layer_id] for layer_id in ordered_ids if layer_id in lookup]
    for layer in layers:
        if layer.id not in ordered_ids:
            reordered.append(layer)
    for index, layer in enumerate(reordered):
        layer.z_index = index
    return reordered


def hide_layer(layers: list[Layer], layer_id: str) -> list[Layer]:
    """Hide a layer without removing it from the stack."""
    updated: list[Layer] = []
    for layer in layers:
        if layer.id == layer_id:
            updated.append(layer.model_copy(update={"visible": False}))
        else:
            updated.append(layer)
    return updated


