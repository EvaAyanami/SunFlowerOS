"""Recommandation de modèles d'IA locaux à partir du matériel réel.

Les besoins mémoire sont des ESTIMATIONS calculées (poids quantifiés + cache KV + marge),
pas des mesures. Aucun débit (tokens/s) n'est inventé : l'AI Lab le mesure sur la machine.
"""
from __future__ import annotations

from dataclasses import dataclass

from .hw import Hardware

BITS = {"q4_K_M": 4.85, "q5_K_M": 5.69, "q8_0": 8.5, "f16": 16.0}


@dataclass(frozen=True)
class ModelSpec:
    tag: str           # nom Ollama
    params_b: float    # milliards de paramètres
    layers: int
    kv_dim: int        # n_kv_heads * head_dim
    use: str
    license: str


CATALOG = [
    ModelSpec("llama3.2:3b", 3.2, 28, 1024, "chat léger, ordinateurs modestes", "Llama 3.2 Community"),
    ModelSpec("qwen2.5:7b", 7.6, 28, 512, "chat et code généralistes", "Apache-2.0"),
    ModelSpec("qwen2.5-coder:7b", 7.6, 28, 512, "programmation", "Apache-2.0"),
    ModelSpec("mistral:7b", 7.2, 32, 1024, "chat (français correct)", "Apache-2.0"),
    ModelSpec("gemma3:12b", 12.2, 48, 2048, "chat multimodal", "Gemma Terms of Use"),
    ModelSpec("qwen2.5:14b", 14.8, 48, 1024, "raisonnement, code", "Apache-2.0"),
    ModelSpec("qwen2.5-coder:32b", 32.8, 64, 1024, "code avancé (GPU 24 Go)", "Apache-2.0"),
    ModelSpec("llama3.3:70b", 70.6, 80, 1024, "très grand modèle (stations de travail)", "Llama 3.3 Community"),
]


def estimate_bytes(m: ModelSpec, quant: str = "q4_K_M", ctx: int = 4096) -> int:
    weights = m.params_b * 1e9 * BITS[quant] / 8
    kv = 2 * m.layers * ctx * m.kv_dim * 2          # K et V en f16
    return int((weights + kv) * 1.10 + 300e6)        # +10 % et ~300 Mo de runtime


@dataclass
class Recommendation:
    model: ModelSpec
    quant: str
    need_bytes: int
    target: str          # "GPU", "CPU", "trop gros"
    reason: str


def recommend(hw: Hardware, vram_bytes: int | None, quant: str = "q4_K_M") -> list[Recommendation]:
    ram = hw.ram_bytes or 0
    out = []
    for m in CATALOG:
        need = estimate_bytes(m, quant)
        if vram_bytes and need <= vram_bytes * 0.9:
            out.append(Recommendation(m, quant, need, "GPU", "tient dans la VRAM"))
        elif ram and need <= (ram - 4e9) * 0.8:
            out.append(Recommendation(m, quant, need, "CPU", "tient en RAM (plus lent qu'en VRAM)"))
        else:
            out.append(Recommendation(m, quant, need, "trop gros", "mémoire insuffisante"))
    return out


def backend_for(hw: Hardware) -> str:
    vendors = {g.vendor for g in hw.gpus}
    if "nvidia" in vendors:
        return "CUDA (ollama-cuda)"
    if "amd" in vendors:
        return "ROCm si GPU supporté, sinon Vulkan (ollama-vulkan / llama.cpp)"
    if "intel" in vendors:
        return "Vulkan (ollama-vulkan) ou CPU"
    return "CPU"
