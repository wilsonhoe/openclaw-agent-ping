#!/usr/bin/env python3
"""
agent-ping: Health check CLI for Agentic AI infrastructure.

Day 001 of the OpenClaw Agent Toolkit.
Pings your Agentic AI stack and reports status:
  - OpenClaw Gateway (HTTP check)
  - Ollama (model availability + response time)
  - Browser CDP (Chrome debug protocol connectivity)
  - System Resources (load, memory, swap, disk)

Usage:
  python agent_ping.py [--openclaw] [--ollama] [--gateway] [--cdp] [--sys] [--all] [--json] [--watch SECONDS]

Exit codes:
  0 = all checked services healthy
  1 = one or more issues found
  2 = argument error
"""

import argparse
import json
import os
import socket
import sys
import time
from datetime import datetime, timezone

try:
    import requests
except ImportError:
    print("ERROR: 'requests' not installed. Run: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(2)

try:
    import psutil
except ImportError:
    print("ERROR: 'psutil' not installed. Run: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(2)


# ── Defaults ─────────────────────────────────────────────────────────────────

DEFAULT_GATEWAY_HOST = "127.0.0.1"
DEFAULT_GATEWAY_PORT = 18789
DEFAULT_OLLAMA_HOST = "127.0.0.1"
DEFAULT_OLLAMA_PORT = 11434
DEFAULT_CDP_HOST = "127.0.0.1"
DEFAULT_CDP_PORT = 18800


# ── Check Functions ──────────────────────────────────────────────────────────

def check_gateway(host: str, port: int, timeout: float = 5.0) -> dict:
    """Check OpenClaw Gateway HTTP endpoint."""
    result = {"service": "gateway", "host": host, "port": port}
    url = f"http://{host}:{port}/health"
    try:
        start = time.monotonic()
        resp = requests.get(url, timeout=timeout)
        elapsed = time.monotonic() - start
        result["response_ms"] = round(elapsed * 1000, 1)
        result["http_code"] = resp.status_code
        if resp.status_code == 200:
            try:
                body = resp.json()
                result["status"] = "up" if body.get("ok") or body.get("status") == "live" else "degraded"
                result["version"] = body.get("version", None)
                result["uptime_s"] = body.get("uptime", None)
                if body.get("status"):
                    result["health_status"] = body["status"]
            except Exception:
                result["status"] = "up"  # 200 but non-JSON = still up
                result["version"] = "unknown"
        else:
            result["status"] = "degraded"
    except requests.ConnectionError:
        result["status"] = "down"
        result["error"] = "connection_refused"
    except requests.Timeout:
        result["status"] = "down"
        result["error"] = "timeout"
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
    return result


def check_ollama(host: str, port: int, timeout: float = 10.0) -> dict:
    """Check Ollama API and list available models."""
    result = {"service": "ollama", "host": host, "port": port}
    base_url = f"http://{host}:{port}"
    
    # Check /api/tags (model list)
    try:
        start = time.monotonic()
        resp = requests.get(f"{base_url}/api/tags", timeout=timeout)
        elapsed = time.monotonic() - start
        if resp.status_code == 200:
            data = resp.json()
            models = [m.get("name", "unknown") for m in data.get("models", [])]
            result["status"] = "up"
            result["response_ms"] = round(elapsed * 1000, 1)
            result["model_count"] = len(models)
            result["models"] = models[:10]  # first 10 to avoid overflow
            if len(models) > 10:
                result["models_truncated"] = True
        else:
            result["status"] = "degraded"
            result["http_code"] = resp.status_code
    except requests.ConnectionError:
        result["status"] = "down"
        result["error"] = "connection_refused"
    except requests.Timeout:
        result["status"] = "down"
        result["error"] = "timeout"
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
    return result


def check_cdp(host: str, port: int, timeout: float = 5.0) -> dict:
    """Check Chrome DevTools Protocol (CDP) endpoint."""
    result = {"service": "cdp", "host": host, "port": port}
    url = f"http://{host}:{port}/json/version"
    try:
        start = time.monotonic()
        resp = requests.get(url, timeout=timeout)
        elapsed = time.monotonic() - start
        if resp.status_code == 200:
            data = resp.json()
            result["status"] = "up"
            result["response_ms"] = round(elapsed * 1000, 1)
            result["browser"] = data.get("Browser", "unknown")
            result["protocol_version"] = data.get("Protocol-Version", "unknown")
            result["web_socket_url"] = data.get("webSocketDebuggerUrl", "unknown")[:80]
        else:
            result["status"] = "degraded"
            result["http_code"] = resp.status_code
    except requests.ConnectionError:
        result["status"] = "down"
        result["error"] = "connection_refused"
    except requests.Timeout:
        result["status"] = "down"
        result["error"] = "timeout"
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
    return result


def check_system() -> dict:
    """Check system resources: load, memory, swap, disk."""
    result = {"service": "system"}
    try:
        # CPU Load
        load1, load5, load15 = os.getloadavg()
        cpu_count = os.cpu_count() or 1
        result["load_1m"] = round(load1, 2)
        result["load_5m"] = round(load5, 2)
        result["load_15m"] = round(load15, 2)
        result["cpu_count"] = cpu_count
        result["load_pct"] = round((load1 / cpu_count) * 100, 1)
        
        # Memory
        mem = psutil.virtual_memory()
        result["mem_total_gb"] = round(mem.total / (1024**3), 1)
        result["mem_used_gb"] = round(mem.used / (1024**3), 1)
        result["mem_available_gb"] = round(mem.available / (1024**3), 1)
        result["mem_pct"] = mem.percent
        
        # Swap
        swap = psutil.swap_memory()
        result["swap_total_gb"] = round(swap.total / (1024**3), 1)
        result["swap_used_gb"] = round(swap.used / (1024**3), 1)
        result["swap_pct"] = swap.percent
        
        # Disk (root)
        disk = psutil.disk_usage("/")
        result["disk_total_gb"] = round(disk.total / (1024**3), 1)
        result["disk_used_gb"] = round(disk.used / (1024**3), 1)
        result["disk_free_gb"] = round(disk.free / (1024**3), 1)
        result["disk_pct"] = disk.percent
        
        # Uptime
        result["uptime_s"] = round(time.time() - psutil.boot_time(), 0)
        
        # Determine status
        issues = []
        if result["mem_pct"] > 90:
            issues.append("memory_critical")
        elif result["mem_pct"] > 80:
            issues.append("memory_high")
        if result["swap_pct"] > 80:
            issues.append("swap_high")
        if result["disk_pct"] > 90:
            issues.append("disk_critical")
        if result["load_pct"] > 200:
            issues.append("load_critical")
        elif result["load_pct"] > 150:
            issues.append("load_high")
        
        result["status"] = "down" if len(issues) >= 2 else ("degraded" if issues else "up")
        if issues:
            result["issues"] = issues
            
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
    return result


# ── Rendering ────────────────────────────────────────────────────────────────

STATUS_ICONS = {"up": "✅", "degraded": "⚠️", "down": "❌", "error": "💥"}


def render_table(results: list) -> str:
    """Render results as a human-readable table."""
    lines = []
    lines.append(f"\n{'═' * 60}")
    lines.append(f"  agent-ping — OpenClaw Infrastructure Health Check")
    lines.append(f"  {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    lines.append(f"{'═' * 60}")
    
    for r in results:
        svc = r["service"].upper()
        status = r["status"]
        icon = STATUS_ICONS.get(status, "?")
        lines.append(f"\n  {icon} {svc:12s} {status.upper()}")
        
        # Service-specific details
        if svc == "GATEWAY":
            if "response_ms" in r:
                lines.append(f"      {'Response':12s} {r['response_ms']}ms")
            if "version" in r:
                lines.append(f"      {'Version':12s} {r['version']}")
            if "http_code" in r:
                lines.append(f"      {'HTTP Code':12s} {r['http_code']}")
            if "error" in r:
                lines.append(f"      {'Error':12s} {r['error']}")
                
        elif svc == "OLLAMA":
            if "response_ms" in r:
                lines.append(f"      {'Response':12s} {r['response_ms']}ms")
            if "model_count" in r:
                lines.append(f"      {'Models':12s} {r['model_count']}")
            if "models" in r:
                for m in r["models"][:5]:
                    lines.append(f"      {'':12s}   • {m}")
                if len(r["models"]) > 5:
                    lines.append(f"      {'':12s}   ... and {len(r['models'])-5} more")
            if "error" in r:
                lines.append(f"      {'Error':12s} {r['error']}")
                
        elif svc == "CDP":
            if "response_ms" in r:
                lines.append(f"      {'Response':12s} {r['response_ms']}ms")
            if "browser" in r:
                lines.append(f"      {'Browser':12s} {r['browser']}")
            if "protocol_version" in r:
                lines.append(f"      {'Protocol':12s} {r['protocol_version']}")
            if "error" in r:
                lines.append(f"      {'Error':12s} {r['error']}")
                
        elif svc == "SYSTEM":
            if "load_1m" in r:
                lines.append(f"      {'Load (1m)':12s} {r['load_1m']} ({r['load_pct']}% of {r['cpu_count']} CPUs)")
            if "mem_used_gb" in r:
                lines.append(f"      {'Memory':12s} {r['mem_used_gb']}G / {r['mem_total_gb']}G ({r['mem_pct']}%)")
            if "swap_used_gb" in r:
                lines.append(f"      {'Swap':12s} {r['swap_used_gb']}G / {r['swap_total_gb']}G ({r['swap_pct']}%)")
            if "disk_used_gb" in r:
                lines.append(f"      {'Disk':12s} {r['disk_used_gb']}G / {r['disk_total_gb']}G ({r['disk_pct']}%)")
            if "uptime_s" in r:
                days = int(r["uptime_s"] // 86400)
                hours = int((r["uptime_s"] % 86400) // 3600)
                lines.append(f"      {'Uptime':12s} {days}d {hours}h")
            if "issues" in r:
                lines.append(f"      {'Issues':12s} {', '.join(r['issues'])}")
            if "error" in r:
                lines.append(f"      {'Error':12s} {r['error']}")
    
    # Summary
    total = len(results)
    up = sum(1 for r in results if r["status"] == "up")
    degraded = sum(1 for r in results if r["status"] == "degraded")
    down = sum(1 for r in results if r["status"] in ("down", "error"))
    
    lines.append(f"\n{'─' * 60}")
    lines.append(f"  SUMMARY: {up}/{total} UP  |  {degraded}/{total} DEGRADED  |  {down}/{total} DOWN")
    
    if down > 0:
        lines.append(f"  ⚠️  Issues detected. Check service logs.")
    elif degraded > 0:
        lines.append(f"  ⚡ Some services degraded but operational.")
    else:
        lines.append(f"  🟢 All systems nominal.")
    lines.append(f"{'═' * 60}\n")
    
    return "\n".join(lines)


def render_json(results: list) -> str:
    """Render results as JSON."""
    return json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": results,
        "summary": {
            "total": len(results),
            "up": sum(1 for r in results if r["status"] == "up"),
            "degraded": sum(1 for r in results if r["status"] == "degraded"),
            "down": sum(1 for r in results if r["status"] in ("down", "error")),
        }
    }, indent=2)


# ── Main ────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agent-ping",
        description="Health check CLI for Agentic AI infrastructure (OpenClaw Agent Toolkit Day 001)",
    )
    # Service flags
    p.add_argument("--gateway", action="store_true", help="Check OpenClaw Gateway")
    p.add_argument("--ollama", action="store_true", help="Check Ollama API + models")
    p.add_argument("--cdp", action="store_true", help="Check Chrome DevTools Protocol")
    p.add_argument("--sys", action="store_true", help="Check system resources")
    p.add_argument("--all", "-a", action="store_true", help="Check all services (default)")
    # Host/port overrides
    p.add_argument("--gateway-host", default=DEFAULT_GATEWAY_HOST, help=f"Gateway host (default: {DEFAULT_GATEWAY_HOST})")
    p.add_argument("--gateway-port", type=int, default=DEFAULT_GATEWAY_PORT, help=f"Gateway port (default: {DEFAULT_GATEWAY_PORT})")
    p.add_argument("--ollama-host", default=DEFAULT_OLLAMA_HOST, help=f"Ollama host (default: {DEFAULT_OLLAMA_HOST})")
    p.add_argument("--ollama-port", type=int, default=DEFAULT_OLLAMA_PORT, help=f"Ollama port (default: {DEFAULT_OLLAMA_PORT})")
    p.add_argument("--cdp-host", default=DEFAULT_CDP_HOST, help=f"CDP host (default: {DEFAULT_CDP_HOST})")
    p.add_argument("--cdp-port", type=int, default=DEFAULT_CDP_PORT, help=f"CDP port (default: {DEFAULT_CDP_PORT})")
    # Output
    p.add_argument("--json", "-j", action="store_true", help="Output as JSON")
    p.add_argument("--timeout", type=float, default=5.0, help="HTTP timeout in seconds (default: 5)")
    # Watch mode
    p.add_argument("--watch", "-w", type=int, metavar="SECS", help="Re-run every N seconds (Ctrl+C to stop)")
    return p


def run_checks(args) -> list:
    """Execute the selected checks and return results."""
    any_flag = args.gateway or args.ollama or args.cdp or args.sys
    do_all = args.all or not any_flag
    
    results = []
    
    if args.gateway or do_all:
        results.append(check_gateway(args.gateway_host, args.gateway_port, args.timeout))
    if args.ollama or do_all:
        results.append(check_ollama(args.ollama_host, args.ollama_port, args.timeout))
    if args.cdp or do_all:
        results.append(check_cdp(args.cdp_host, args.cdp_port, args.timeout))
    if args.sys or do_all:
        results.append(check_system())
    
    return results


def main():
    parser = build_parser()
    args = parser.parse_args()
    
    def run_once():
        results = run_checks(args)
        if args.json:
            print(render_json(results))
        else:
            print(render_table(results))
        return results
    
    if args.watch:
        try:
            while True:
                results = run_once()
                down = sum(1 for r in results if r["status"] in ("down", "error"))
                sys.exit_code = 1 if down > 0 else 0
                time.sleep(args.watch)
        except KeyboardInterrupt:
            print("\nWatch stopped.")
            sys.exit(0)
    else:
        results = run_once()
        down = sum(1 for r in results if r["status"] in ("down", "error"))
        sys.exit(1 if down > 0 else 0)


if __name__ == "__main__":
    main()