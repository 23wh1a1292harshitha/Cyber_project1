import argparse
import time
import random

# --- Simulated Brute Force Function ---
def brute_force(protocol, target, username, wordlist, threads=1, delay=0.1, stealth=True):
    print(f"\n[+] Starting brute force simulation on {target} ({protocol.upper()})")
    print(f"[+] Username: {username}")
    print(f"[+] Wordlist: {wordlist}")
    print(f"[+] Threads: {threads}, Delay: {delay}s, Stealth: {stealth}\n")

    # In the simulator, the "correct" password = username + "_pass"
    correct_password = username + "_pass"

    with open(wordlist, "r") as wl:
        passwords = [line.strip() for line in wl]

    for attempt, pwd in enumerate(passwords, 1):
        time.sleep(delay)  # simulate time delay
        if stealth and random.random() < 0.05:
            print(f"[!] IDS alert triggered at attempt {attempt}, simulating stealth bypass...")

        print(f"[*] Attempt {attempt}: {username}:{pwd}")
        if pwd == correct_password:
            print(f"\n[✓] SUCCESS! Found password: {pwd}\n")
            return

    print("\n[✗] Brute force failed. No valid password found.\n")


# --- CLI Arguments ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Advanced Brute Force Simulator")
    parser.add_argument("-p", "--protocol", choices=["http", "ftp", "ssh"], default="http")
    parser.add_argument("-t", "--target", required=True, help="Target host (simulated)")
    parser.add_argument("-u", "--username", required=True, help="Username to attack")
    parser.add_argument("-w", "--wordlist", required=True, help="Wordlist file path")
    parser.add_argument("-T", "--threads", type=int, default=1, help="Number of threads")
    parser.add_argument("-d", "--delay", type=float, default=0.1, help="Delay per attempt (seconds)")
    parser.add_argument("--no-stealth", action="store_true", help="Disable stealth mode")

    args = parser.parse_args()

    brute_force(args.protocol, args.target, args.username, args.wordlist,
                threads=args.threads, delay=args.delay, stealth=not args.no_stealth)
