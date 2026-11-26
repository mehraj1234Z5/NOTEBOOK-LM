#!/usr/bin/env python3
"""Launcher for the WhatsApp Web Personal Account Bridge."""
import sys
import subprocess
import os
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if (CURRENT_DIR / "whatsapp_bridge").exists():
    BRIDGE_DIR = CURRENT_DIR / "whatsapp_bridge"
elif (CURRENT_DIR / "notebooklm-chatbot" / "whatsapp_bridge").exists():
    BRIDGE_DIR = CURRENT_DIR / "notebooklm-chatbot" / "whatsapp_bridge"
else:
    BRIDGE_DIR = CURRENT_DIR

def main():
    print("=" * 65)
    print("  NotebookLM - Personal WhatsApp Account Auto-Responder Bridge")
    print("=================================================================")
    print("  * Links your real personal WhatsApp account")
    print("  * Supports Camera QR Scan OR 8-digit Pairing Code")
    print("  * Automatically replies with NotebookLM answers after 1.0s delay")
    print("=================================================================\n")

    server_js = BRIDGE_DIR / "server.js"
    if not server_js.exists():
        print(f"[ERROR] Could not find server.js at: {server_js}")
        sys.exit(1)

    node_cmd = "node"
    node_args = ["server.js"] + sys.argv[1:]
    try:
        proc = subprocess.run([node_cmd] + node_args, cwd=str(BRIDGE_DIR))
        sys.exit(proc.returncode)
    except KeyboardInterrupt:
        print("\n[INFO] WhatsApp Web Bridge stopped by user.")
    except Exception as e:
        print(f"[ERROR] Failed to run WhatsApp bridge: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
