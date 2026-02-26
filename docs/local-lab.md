# Local Pentest Practice Lab

Use this lab only on your own machine for authorized training.

## Start lab
```bash
cd /root/codex
./scripts/start_local_lab.sh
```

Target URL:
- `http://127.0.0.1:8080`

## Run codex-termux safely on local target
```bash
codex-termux preset recon 127.0.0.1
codex-termux preset ports 127.0.0.1
codex-termux run "Enumerate web tech and suggest non-destructive checks for http://127.0.0.1:8080"
```

## Stop lab
```bash
cd /root/codex
./scripts/stop_local_lab.sh
```
