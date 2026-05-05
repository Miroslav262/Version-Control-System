import argparse
from vsc.core.repo import Repository

class Color:
    RESET = "\033[0m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    BOLD = "\033[1m"

def print_status(st):
    staged = st["staged"]
    modified = st["modified"]
    untracked = st["untracked"]

    print(Color.BOLD + "On branch master" + Color.RESET)
    print()

    if staged:
        print(Color.GREEN + "Changes to be committed:" + Color.RESET)
        print(Color.YELLOW + '  (use "vsc reset <file>" to unstage)' + Color.RESET)
        for f in staged:
            print(Color.GREEN + f"        new file:   {f}" + Color.RESET)
        print()

    if modified:
        print(Color.YELLOW + "Changes not staged for commit:" + Color.RESET)
        print(Color.YELLOW + '  (use "vsc add <file>" to update)' + Color.RESET)
        for f in modified:
            print(Color.YELLOW + f"        modified:   {f}" + Color.RESET)
        print()

    if untracked:
        print(Color.RED + "Untracked files:" + Color.RESET)
        print(Color.YELLOW + '  (use "vsc add <file>" to track)' + Color.RESET)
        for f in untracked:
            print(Color.RED + f"        {f}" + Color.RESET)
        print()

    if not staged and not modified and not untracked:
        print(Color.GREEN + "nothing to commit, working tree clean" + Color.RESET)

def print_log(log):
    for entry in log:
        h = entry["hash"][:8]
        author = entry["author"]
        ts = entry["timestamp"].replace("T", " ").replace("Z", "")
        msg = entry["message"]

        print(Color.YELLOW + f"commit {h}" + Color.RESET)
        print(f"Author: {author}")
        print(f"Date:   {ts}")
        print()
        print(f"    {msg}")
        print()



def main():
    parser = argparse.ArgumentParser(prog="vsc", description="Version control system")
    subparsers = parser.add_subparsers(dest="command")

    init_cmd = subparsers.add_parser("init", help="Initialize repository")

    add_cmd = subparsers.add_parser("add", help="Add file to index")
    add_cmd.add_argument("path")

    status_cmd = subparsers.add_parser("status", help="Show repository status")

    commit_cmd = subparsers.add_parser("commit", help="Commit changes")
    commit_cmd.add_argument("-m", "--message", required=True)

    subparsers.add_parser("log", help="Show commit log")

    reset_cmd = subparsers.add_parser("reset", help="Unstage a file")
    reset_cmd.add_argument("path")

    checkout_cmd = subparsers.add_parser("checkout", help="Checkout commit")
    checkout_cmd.add_argument("hash")

    args = parser.parse_args()

    repo = Repository(".")

    if args.command == "init":
        repo.init()
    elif args.command == "add":
        try:
            added = repo.add(args.path)

            if not added:
                print(Color.YELLOW + "Nothing to add" + Color.RESET)
            else:
                for f in added:
                    print(Color.CYAN + f"Added {f}" + Color.RESET)

        except ValueError as e:
            print(Color.YELLOW + f"warning: {e}" + Color.RESET)
        except FileNotFoundError as e:
            print(Color.RED + f"error: {e}" + Color.RESET)

    elif args.command == "reset":
        try:
            repo.reset(args.path)
            print(Color.YELLOW + f"Unstaged {args.path}" + Color.RESET)
        except ValueError as e:
            print(Color.RED + f"error: {e}" + Color.RESET)


    elif args.command == "status":
        st = repo.status()
        print_status(st)

    elif args.command == "commit":
        repo.commit(args.message)
    elif args.command == "log":
        log = repo.log()
        print_log(log)

    elif args.command == "checkout":
        repo.checkout(args.hash)
    else:
        parser.print_help()
