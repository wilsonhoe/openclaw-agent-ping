# openclaw-agent-ping

Health check CLI for Agentic AI infrastructure. Day 001 of the OpenClaw Agent Toolkit.

## What it does

Pings your Agentic AI stack and reports status:

- **OpenClaw Gateway** — HTTP check on configured port
- **Ollama** — Model availability and response time
- **Browser CDP** — Chrome debug protocol connectivity
- **System Resources** — Load, memory, swap, disk

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python agent_ping.py [--openclaw] [--ollama] [--gateway] [--cdp] [--all] [--json]
```

## Output

Default: Human-readable status table.
With `--json`: Machine-readable JSON status report.

Exit code: `0` = all checks healthy, `1` = issues found.

## License

MIT
