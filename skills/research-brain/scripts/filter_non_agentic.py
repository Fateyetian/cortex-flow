"""
过滤非 Agentic RL 论文：将不相关的论文标记为 filtered
用法：python filter_non_agentic.py [--dry-run]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review_queue as rq

# 强信号：标题/摘要中出现任一即保留
STRONG_AGENTIC = [
    "agentic", "language model", "llm agent", "llm-based",
    "tool use", "tool-use", "function call", "multi-turn",
    "reasoning", "chain-of-thought", "planning",
    "RLHF", "DPO", "GRPO", "PPO", "process reward",
    "credit assignment", "step reward", "outcome reward",
    "self-play", "self-improv", "self-correct", "self-reflect",
    "multi-agent", "multi agent", "swarm",
    "world model", "environment model", "digital twin",
    "alignment", "preference optimization", "human feedback",
    "instruction follow", "prompt optim",
]

# 中等信号：需要在 LLM/NLP 上下文中
MEDIUM_AGENTIC = [
    "reinforcement learning", "reward model", "reward function",
    "policy optim", "policy gradient", "exploration",
    "actor-critic", "value function", "bandit",
    "sequential decision", "decision making",
    "verifier", "self-consistent",
]

# LLM/NLP 上下文关键词
LLM_CONTEXT = [
    "LLM", "large language model", "language model",
    "transformer", "GPT", "Claude", "Gemini", "LLaMA",
    "NLP", "natural language", "text generat",
    "chat", "dialogue", "conversation",
    "token", "vocabular", "embedding",
    "fine-tun", "pre-train", "post-train",
    "in-context", "few-shot", "zero-shot",
    "scaling law", "emergent",
    "instruction", "alignment tax",
]

# 排除信号：明确非 Agentic RL 领域
EXCLUSION = [
    "causal structure", "causal inference", "hawkes process",
    "physics-informed", "PDE", "navier-stokes",
    "watermark", "steganograph", "fingerprint",
    "differential privacy", "federated learn",
    "protein", "molecule", "genomic", "drug", "crystal",
    "quantum", "qubit", "hamiltonian",
    "grasp", "manipulator", "quadruped", "locomotion",
    "mujoco", "atari", "game play",
    "tensor decompos", "tensor network", "tensor train",
    "kernel method", "gaussian process",
    "kalman filter", "particle filter",
    "compressed sensing", "compressive sens",
    "channel coding", "error correct", "LDPC",
    "real-time system", "embedded system",
    "power grid", "smart grid", "energy harv",
    "radar", "antenna", "beamform",
    "biomedical", "clinical trial", "MRI", "CT scan",
    "spectroscopy", "microscop", "tomograph",
    "climate model", "weather forecast", "ocean",
    "seismic", "geologic",
]


def _text(item: dict) -> str:
    return ((item.get("title", "") or "") + " " + (item.get("abstract", "") or "")).lower()


def is_agentic_rl(item: dict) -> bool:
    text = _text(item)
    tags = " ".join(item.get("tags", []) or []).lower()
    title = (item.get("title", "") or "").lower()

    # 1. 强信号直接保留
    for kw in STRONG_AGENTIC:
        if kw.lower() in text:
            return True

    # 2. 中等信号 + LLM 上下文
    has_llm_context = any(kw.lower() in text for kw in LLM_CONTEXT)
    has_medium = any(kw.lower() in text for kw in MEDIUM_AGENTIC)
    if has_llm_context and has_medium:
        return True

    # 3. 标签中有强相关关键词
    strong_tags = ["GRPO", "RLHF", "DPO", "PPO", "credit_assignment", "PRM",
                   "agent", "multi_agent", "multi-agent", "world_model"]
    if any(t.lower() in tags for t in strong_tags):
        return True

    # 4. 标题直接包含 "agent" 或 "reinforcement learning" 且有 LLM 上下文
    if ("agent" in title or "reinforcement learning" in title) and has_llm_context:
        return True

    # 5. 排除明确不相关领域（仅在没有任何 LLM/Agent 信号时生效）
    has_any_rl_signal = has_llm_context or has_medium or ("agent" in title) or \
                        ("reinforcement learning" in title) or \
                        any(kw.lower() in text for kw in STRONG_AGENTIC)
    if not has_any_rl_signal:
        for kw in EXCLUSION:
            if kw in text:
                return False

    # 6. 没有任何 RL/Agent 信号
    if not has_any_rl_signal and not has_llm_context:
        return False

    return True


def filter_non_agentic(dry_run: bool = False):
    pending = rq.list_queue("pending")
    skipped = rq.list_queue("skipped")
    all_items = pending + skipped

    to_filter = []
    to_keep = []

    for item in all_items:
        if is_agentic_rl(item):
            to_keep.append(item)
        else:
            to_filter.append(item)

    print(f"Total reviewed: {len(all_items)}")
    print(f"Agentic RL (keep): {len(to_keep)}")
    print(f"Non-agentic (filter): {len(to_filter)}")

    if dry_run:
        print("\n=== Papers to filter (first 30) ===")
        for item in to_filter[:30]:
            print(f"  [{item.get('source','')[:30]}] {item['title'][:100]}")
    else:
        filtered_count = 0
        for item in to_filter:
            if rq.filter_out(item["id"], "non-agentic-rl"):
                filtered_count += 1
        print(f"\nFiltered: {filtered_count} papers")
        remaining = len(rq.list_queue("pending")) + len(rq.list_queue("skipped"))
        print(f"Remaining in queue: {remaining}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    filter_non_agentic(dry_run=args.dry_run)
