# voice-agent-turn-lab — Voice AI Agent Turn-Taking, Interruption & Latency Analyser

**Measure how natural your voice AI receptionist actually sounds: interruptions, dead air, talk-over and response latency from a call transcript — no audio pipeline required.**

Voice agents are getting fast and full-duplex, which moves the quality bar from "can it answer?" to "does it converse like a human?" A receptionist that cuts callers off, leaves 3.5 seconds of silence, or answers 2 seconds late loses bookings even when every answer is correct. `voice-agent-turn-lab` analyses the conversation layer — transcript turns with timings — and turns it into a call-quality report you can track release over release.

> Honest scope: this is a simulator/analyser for turn timings. It does not process audio, do speech recognition, or place calls. Feed it turns from your STT/TTS logs, a test harness, or a hand-timed transcript.

## Features

- **Interruption detection** — who cut in on whom, at what second, with overlap duration; agent cut-ins and user barge-ins counted separately (barge-in is often healthy, agent cut-in is not)
- **Dead-air detection** — silences over 1.5s flagged with position and duration
- **Response-latency stats** — user-end → agent-start latency: median, mean, max, and count of slow responses (>1.2s), measured only on clean handoffs so overlaps don't skew the numbers
- **Talk balance** — talk seconds per speaker and agent talk share, with a monologue penalty above 75%
- **Explainable quality score** — 0–100, every deduction traceable to a named event (agent interruption, dead air, slow response, monologuing)
- **JSON in, text or JSON out** — drop it into eval pipelines and dashboards
- **Zero dependencies, no API keys** — Python 3.9+ standard library only

## Quickstart

```bash
git clone https://github.com/armanahmed3/voice-agent-turn-lab
cd voice-agent-turn-lab

# Analyse the bundled fictional clinic call
python3 voice_turn_lab.py fixtures/clinic-call.json

# Machine-readable report
python3 voice_turn_lab.py fixtures/clinic-call.json --json

# Run the tests (9 tests)
python3 -m unittest -v
```

Input format — a list of turns, or `{"turns": [...]}`:

```json
{"speaker": "user",  "start": 3.7, "end": 7.9,  "text": "I have tooth pain since last night."}
{"speaker": "agent", "start": 8.4, "end": 12.0, "text": "I am sorry to hear that. Sharp pain, or swelling too?"}
```

Use `"agent"` for the AI speaker; any other label counts as the caller side.

## Example output

```text
voice-agent-turn-lab report
Turns: 11  Call length: 41.0s  Quality score: 81/100
Talk time: {'agent': 22.0, 'user': 13.0}  (agent share 63%)
Interruptions: agent cut in 1x, user cut in 1x
  - user interrupted agent at 20.8s (overlap 0.7s)
  - agent interrupted user at 32.6s (overlap 0.4s)
Dead air: 1 gap(s), 3.5s total
  - 3.5s silence at 22.4s (user -> agent)
Agent response latency: median 0.55s, mean 1.275s, max 3.5s, slow (>1.2s): 1
```

The sample call is fictional and deliberately imperfect: one healthy user barge-in, one agent cut-in to fix, and one 3.5s dead-air gap where the booking confirmation should have been instant.

## How it works / architecture

1. **Normalise** — sort turns by start time, validate `end >= start`.
2. **Pairwise scan** — each adjacent pair yields an overlap (interruption), a gap (dead air if >1.5s), or a clean handoff (latency sample when user → agent).
3. **Aggregate** — talk seconds, agent share, latency median/mean/max/slow-count.
4. **Score** — start at 100; deduct per agent interruption, dead-air gap and slow response, plus median-latency and monologue penalties. No black box: the report lists every event behind the score.

## Roadmap

- Per-intent latency breakdown (booking vs pricing vs triage turns)
- Threshold profiles (clinic receptionist vs sales call vs support)
- Batch mode: score a folder of calls and diff two agent versions
- Optional adapter examples for common voice-agent log formats

## GitHub topics to set

`voice-ai` `voice-agent` `ai-receptionist` `conversational-ai` `llm` `ai-agent` `call-analytics` `latency` `python` `cli` `automation` `chatbot`

## Author

Built by **Arman Ahmed** (Karachi, Pakistan) — AI engineering: AI receptionists, chatbots, voice agents, MCP tooling and automation for clinics and service businesses. Open to remote AI roles and client projects: https://github.com/armanahmed3

## License

MIT — see [LICENSE](LICENSE).
