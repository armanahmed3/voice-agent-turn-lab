#!/usr/bin/env python3
"""voice-agent-turn-lab: analyse turn-taking in a voice AI agent call.

Input: transcript turns with timings (JSON). No audio needed — this is a
simulator/analyser for the conversation layer of a voice AI receptionist:
interruptions, dead air, talk-over and response latency.

Zero dependencies (Python stdlib only). No API keys.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

DEAD_AIR_SECONDS = 1.5   # silence longer than this counts as dead air
SLOW_RESPONSE_SECONDS = 1.2  # agent latency above this feels sluggish on a call


def analyse(turns):
    """turns: list of {speaker, start, end, text} (seconds). Returns report dict."""
    turns = sorted(turns, key=lambda t: t["start"])
    for t in turns:
        if t["end"] < t["start"]:
            raise ValueError(f"turn ends before it starts: {t}")

    interruptions = []
    dead_air = []
    latencies = []          # user end -> agent start, non-overlapping only
    talk_seconds = {}
    for t in turns:
        talk_seconds[t["speaker"]] = talk_seconds.get(t["speaker"], 0.0) + (t["end"] - t["start"])

    for prev, cur in zip(turns, turns[1:]):
        gap = cur["start"] - prev["end"]
        if gap < 0 and cur["speaker"] != prev["speaker"]:
            interruptions.append({
                "interrupter": cur["speaker"],
                "interrupted": prev["speaker"],
                "at": round(cur["start"], 2),
                "overlap_seconds": round(-gap, 2),
            })
        elif gap > DEAD_AIR_SECONDS:
            dead_air.append({
                "after": prev["speaker"], "before": cur["speaker"],
                "at": round(prev["end"], 2), "seconds": round(gap, 2),
            })
        if prev["speaker"] != "agent" and cur["speaker"] == "agent" and gap >= 0:
            latencies.append(round(gap, 3))

    total = (max(t["end"] for t in turns) - min(t["start"] for t in turns)) if turns else 0.0
    agent_talk = talk_seconds.get("agent", 0.0)
    talk_total = sum(talk_seconds.values()) or 1.0

    latency_stats = None
    if latencies:
        latency_stats = {
            "count": len(latencies),
            "mean": round(statistics.mean(latencies), 3),
            "median": round(statistics.median(latencies), 3),
            "max": max(latencies),
            "slow_responses": sum(1 for x in latencies if x > SLOW_RESPONSE_SECONDS),
        }

    # Simple, explainable quality score out of 100.
    score = 100
    score -= 8 * len([i for i in interruptions if i["interrupter"] == "agent"])
    score -= 6 * len(dead_air)
    if latency_stats:
        score -= 5 * latency_stats["slow_responses"]
        if latency_stats["median"] > 0.8:
            score -= 10
    agent_share = agent_talk / talk_total
    if agent_share > 0.75:
        score -= 10  # agent monologuing
    score = max(0, min(100, score))

    return {
        "turns": len(turns),
        "call_seconds": round(total, 2),
        "talk_seconds": {k: round(v, 2) for k, v in talk_seconds.items()},
        "agent_talk_share": round(agent_share, 3),
        "interruptions": interruptions,
        "agent_interruptions": sum(1 for i in interruptions if i["interrupter"] == "agent"),
        "user_interruptions": sum(1 for i in interruptions if i["interrupter"] != "agent"),
        "dead_air": dead_air,
        "dead_air_seconds": round(sum(d["seconds"] for d in dead_air), 2),
        "response_latency": latency_stats,
        "quality_score": score,
    }


def format_report(r):
    lines = [
        "voice-agent-turn-lab report",
        f"Turns: {r['turns']}  Call length: {r['call_seconds']}s  Quality score: {r['quality_score']}/100",
        f"Talk time: {r['talk_seconds']}  (agent share {r['agent_talk_share']:.0%})",
        f"Interruptions: agent cut in {r['agent_interruptions']}x, user cut in {r['user_interruptions']}x",
    ]
    for i in r["interruptions"]:
        lines.append(f"  - {i['interrupter']} interrupted {i['interrupted']} at {i['at']}s "
                     f"(overlap {i['overlap_seconds']}s)")
    lines.append(f"Dead air: {len(r['dead_air'])} gap(s), {r['dead_air_seconds']}s total")
    for d in r["dead_air"]:
        lines.append(f"  - {d['seconds']}s silence at {d['at']}s ({d['after']} -> {d['before']})")
    lat = r["response_latency"]
    if lat:
        lines.append(f"Agent response latency: median {lat['median']}s, mean {lat['mean']}s, "
                     f"max {lat['max']}s, slow (>{SLOW_RESPONSE_SECONDS}s): {lat['slow_responses']}")
    else:
        lines.append("Agent response latency: no clean user->agent handoffs measured")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Analyse turn-taking, interruptions, dead air and response "
                    "latency in a voice AI agent call transcript (JSON turns).")
    parser.add_argument("file", help="JSON file: list of {speaker,start,end,text} turns, "
                                     "or {\"turns\": [...]}")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args(argv)
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    turns = data["turns"] if isinstance(data, dict) else data
    report = analyse(turns)
    print(json.dumps(report, indent=2) if args.json else format_report(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
