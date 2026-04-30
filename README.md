# openclaw-agent-ping

Health check CLI for Agentic AI infrastructure. Day 001 of the OpenClaw Agent Toolkit.

## What it does

Pings your Agentic AI stack and reports status:

- **OpenClaw Gateway** — HTTP health check (`/health` endpoint)
- **Ollama** — Model availability, count, and response time
- **Browser CDP** — Chrome debug protocol connectivity and browser version
- **System Resources** — Load, memory, swap, disk, uptime

## Installation

```bash
# From source
git clone https://github.com/wilsonhoe/openclaw-agent-ping.git
cd openclaw-agent-ping
pip install -r requirements.txt

# Or install as package
pip install .
```

## Usage

```bash
# Check everything (default)
python agent_ping.py

# Check specific services
python agent_ping.py --gateway --ollama --cdp --sys

# JSON output (for scripting/monitoring)
python agent_ping.py --json

# Custom host/port
python agent_ping.py --gateway-port 18789 --cdp-port 9222

# Watch mode (re-run every 30 seconds)
python agent_ping.py --watch 30

# After pip install (entry point)
agent-ping --all --json
```

## Output

### Human-readable (default)

```
════════════════════════════════════════════════════════════
  agent-ping — OpenClaw Infrastructure Health Check
  2026-04-30 12:04:21 UTC
════════════════════════════════════════════════════════════

  ✅ GATEWAY      UP
      Response     2.6ms
      HTTP Code    200

  ✅ OLLAMA       UP
      Response     2.0ms
      Models       10

  ✅ CDP          UP
      Response     1.2ms
      Browser      Chrome/145.0.7632.6

  ✅ SYSTEM       UP
      Load (1m)    1.0 (12.5% of 8 CPUs)
      Memory       8.5G / 15.5G (57.5%)
      Uptime       4d 21h

────────────────────────────────────────────────────────────
  SUMMARY: 4/4 UP  |  0/4 DEGRADED  |  0/4 DOWN
  🟢 All systems nominal.
════════════════════════════════════════════════════════════
```

### JSON output (`--json`)

```json
{
  "timestamp": "2026-04-30T12:04:32.603179+00:00",
  "checks": [
    {
      "service": "gateway",
      "host": "127.0.0.1",
      "port": 18789,
      "status": "up",
      "response_ms": 2.6
    }
  ],
  "summary": {
    "total": 4,
    "up": 4,
    "degraded": 0,
    "down": 0
  }
}
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | All checked services healthy |
| 1 | One or more services down or errored |
| 2 | Argument error or missing dependency |

## Configuration

| Flag | Default | Description |
|------|---------|-------------|
| `--gateway-host` | 127.0.0.1 | Gateway host |
| `--gateway-port` | 18789 | Gateway port |
| `--ollama-host` | 127.0.0.1 | Ollama host |
| `--ollama-port` | 11434 | Ollama port |
| `--cdp-host` | 127.0.0.1 | CDP host |
| `--cdp-port` | 18800 | CDP port |
| `--timeout` | 5.0 | HTTP timeout (seconds) |

## License

MIT