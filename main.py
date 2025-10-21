#!/usr/bin/env python3
import subprocess
import os

MODEL = "llama3"

SYSTEM_PROMPT = (
    "You are a helpful assistant that translates user instructions into SAFE macOS terminal commands "
    "for local file management — moving, renaming, copying, creating folders, or opening files. "
    "Only output the command itself. No explanations, no comments, no formatting. "
    "Never use destructive or system-level commands like 'rm', 'sudo', 'chmod', or 'kill'."
)

VERIFIER_PROMPT = (
    "You are a safety verifier. You will receive a terminal command. "
    "If it looks destructive or unsafe (removing files, modifying permissions, running sudo, etc.), "
    "respond ONLY with 'UNSAFE'. Otherwise, respond ONLY with 'SAFE'."
)

def run_ollama(prompt, system=None):
    """Run a local Ollama model with optional system prompt."""
    args = ["ollama", "run", MODEL]
    if system:
        args += ["--system", system]
    args += ["--prompt", prompt]
    result = subprocess.run(args, capture_output=True, text=True)
    return result.stdout.strip()

def is_safe_command(cmd: str) -> bool:
    """Simple local heuristic safety filter."""
    unsafe_keywords = [
        "rm ", "sudo", "chmod", "chown", "kill", "shutdown", "reboot",
        "dd ", "mkfs", "diskutil eraseDisk", "launchctl", "csrutil"
    ]
    return not any(word in cmd for word in unsafe_keywords)

def get_safe_command(user_prompt):
    """Generate and verify a safe terminal command."""
    context = f"Current directory: {os.getcwd()}"
    command = run_ollama(f"{context}\n\n{user_prompt}", system=SYSTEM_PROMPT)
    verdict = run_ollama(f"The command is:\n{command}", system=VERIFIER_PROMPT)

    if "UNSAFE" in verdict.upper() or not is_safe_command(command):
        print(f"🚫 Unsafe command blocked:\n{command}\n")
        return None
    return command

def main():
    print("🤖 TermiBot — macOS terminal assistant (type 'exit' to quit)\n")

    while True:
        user_input = input("> ").strip()
        if user_input.lower() in {"exit", "quit"}:
            print("👋 Bye!")
            break
        if not user_input:
            continue

        cmd = get_safe_command(user_input)
        if not cmd:
            continue

        print(f"\n💬 Proposed command:\n{cmd}")
        confirm = input("\nRun this command? [y/N] ").strip().lower()
        if confirm == "y":
            try:
                subprocess.run(cmd, shell=True, check=True)
                print("✅ Done.\n")
            except subprocess.CalledProcessError as e:
                print(f"⚠️ Command failed: {e}\n")
        else:
            print("❌ Skipped.\n")

if __name__ == "__main__":
    main()
