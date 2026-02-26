from __future__ import annotations

import shutil
from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass
class PresetPlan:
    name: str
    target: str
    commands: list[str]


def _has_command(name: str) -> bool:
    return shutil.which(name) is not None


def _as_http_url(target: str) -> str:
    parsed = urlparse(target)
    if parsed.scheme in {"http", "https"}:
        return target
    return f"http://{target}"


def _host_for_scan(target: str) -> str:
    parsed = urlparse(target if "://" in target else f"//{target}")
    if parsed.hostname:
        return parsed.hostname
    return target.split(":")[0]


def _python_resolve_cmd(target: str) -> str:
    host = _host_for_scan(target)
    return f'python -c "import socket; print(socket.gethostbyname({host!r}))"'


def _python_common_ports_cmd(target: str) -> str:
    host = _host_for_scan(target)
    return (
        "python -c \"import socket; "
        f"host={host!r}; ports=[21,22,25,53,80,110,143,443,445,3306,8080,8443]; "
        "open_ports=[]; "
        "for p in ports:\n"
        " s=socket.socket(); s.settimeout(0.4); "
        "ok=(s.connect_ex((host,p))==0); s.close(); "
        "open_ports.append(p) if ok else None; "
        "print('open',open_ports)\""
    )


def _http_headers_cmd(url: str) -> str:
    return (
        f"curl -sSI {url} | head -n 20; "
        f"curl -sS -D - -o /dev/null {url} | head -n 20"
    )


def build_preset(name: str, target: str) -> PresetPlan:
    key = name.strip().lower()
    if key == "recon":
        commands = [_python_resolve_cmd(target)]
        commands.append("cat /etc/resolv.conf")
        url = _as_http_url(target)
        host = _host_for_scan(target)
        commands.append(_http_headers_cmd(url))
        if _has_command("nmap"):
            commands.append(f"nmap -sT -Pn --top-ports 20 {host}")
        else:
            commands.append(_python_common_ports_cmd(target))
    elif key == "ports":
        host = _host_for_scan(target)
        if _has_command("nmap"):
            commands = [f"nmap -sT -Pn -sV --top-ports 100 {host}"]
        else:
            commands = [_python_common_ports_cmd(target)]
    elif key in {"web-enum", "webenum", "web_enum"}:
        url = _as_http_url(target)
        commands = [_http_headers_cmd(url)]
        if _has_command("whatweb"):
            commands.append(f"whatweb {url}")
        else:
            commands.append(f"curl -sS {url} | head -n 60")
        if _has_command("nikto"):
            commands.append(f"nikto -h {url}")
    else:
        raise ValueError(f"Unsupported preset: {name}")
    return PresetPlan(name=key, target=target, commands=commands)
