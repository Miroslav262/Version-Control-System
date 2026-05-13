import argparse
from vsc.core.repo import Repository

class Color:
    RESET = "\033[0m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    CYAN = "\033[36m"
    BOLD = "\033[1m"


def print_status(st, branch):
    print(Color.BOLD + f"On branch {branch}" + Color.RESET)
    print()

    staged = st["staged"]
    modified = st["modified"]
    untracked = st["untracked"]

    if staged:
        print(Color.GREEN + "Changes to be committed:" + Color.RESET)
        for f in staged:
            print(Color.GREEN + f"        new file:   {f}" + Color.RESET)
        print()

    if modified:
        print(Color.YELLOW + "Changes not staged for commit:" + Color.RESET)
        for f in modified:
            print(Color.YELLOW + f"        modified:   {f}" + Color.RESET)
        print()

    if untracked:
        print(Color.RED + "Untracked files:" + Color.RESET)
        for f in untracked:
            print(Color.RED + f"        {f}" + Color.RESET)
        print()

    if not staged and not modified and not untracked:
        print(Color.GREEN + "nothing to commit, working tree clean" + Color.RESET)


def print_log(log):
    for entry in log:
        h = entry["hash"][:8]
        print(Color.YELLOW + f"commit {h}" + Color.RESET)
        print(f"Author: {entry['author']}")
        print(f"Date:   {entry['timestamp'].replace('T', ' ')}")
        print()
        print(f"    {entry['message']}")
        print()


def print_branches(repo):
    branches = repo.commits.list_branches()
    head = repo.commits.head_file.read_text().strip()

    if head.startswith("ref: refs/"):
        current = head.replace("ref: refs/", "")
    else:
        current = None

    for b in branches:
        if b == current:
            print(Color.GREEN + f"* {b}" + Color.RESET)
        else:
            print(f"  {b}")

    if current is None:
        print(Color.YELLOW + "* (detached HEAD)" + Color.RESET)


def main():
    parser = argparse.ArgumentParser(prog="vsc")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("init")

    add_cmd = subparsers.add_parser("add")
    add_cmd.add_argument("path")

    subparsers.add_parser("status")

    commit_cmd = subparsers.add_parser("commit")
    commit_cmd.add_argument("-m", "--message", required=True)

    subparsers.add_parser("log")

    reset_cmd = subparsers.add_parser("reset")
    reset_cmd.add_argument("path")

    checkout_cmd = subparsers.add_parser("checkout")
    checkout_cmd.add_argument("target")

    branch_cmd = subparsers.add_parser("branch")
    branch_cmd.add_argument("name", nargs="?")

    merge_cmd = subparsers.add_parser("merge")
    merge_cmd.add_argument("branch")

    plugins_parser = subparsers.add_parser("plugins", help="Plugin management")
    plugins_sub = plugins_parser.add_subparsers(dest="plugins_cmd")
    plugins_sub.add_parser("log", help="Show plugin debug info")
    plugins_sub.add_parser("reload", help="Reload plugins")

    repo = Repository(".")

    for plugin in repo.plugins.command_plugins:
        cmd = subparsers.add_parser(plugin.name, help=getattr(plugin, "help", ""))
        plugin.register(cmd)

    args = parser.parse_args()

    if args.command == "init":
        repo.init()

    elif args.command == "add":
        try:
            added = repo.add(args.path)
            for f in added:
                print(Color.CYAN + f"Added {f}" + Color.RESET)
        except Exception as e:
            print(Color.RED + f"error: {e}" + Color.RESET)

    elif args.command == "reset":
        try:
            repo.reset(args.path)
            print(Color.YELLOW + f"Unstaged {args.path}" + Color.RESET)
        except Exception as e:
            print(Color.RED + f"error: {e}" + Color.RESET)

    elif args.command == "status":
        head = repo.commits.head_file.read_text().strip()
        branch = head.replace("ref: refs/", "") if head.startswith("ref:") else "(detached)"
        print_status(repo.status(), branch)

    elif args.command == "commit":
        repo.commit(args.message)

    elif args.command == "log":
        print_log(repo.log())

    elif args.command == "checkout":
        repo.checkout(args.target)

    elif args.command == "branch":
        if args.name is None:
            print_branches(repo)
        else:
            try:
                repo.commits.create_branch(args.name)
                print(Color.GREEN + f"Branch '{args.name}' created" + Color.RESET)
            except Exception as e:
                print(Color.RED + f"error: {e}" + Color.RESET)

    elif args.command == "merge":
        repo.merge(args.branch)

    elif args.command in repo.plugins.get_command_names():
        plugin = repo.plugins.get_command(args.command)
        plugin.run(args, repo)

    elif args.command == "plugins":
        if args.plugins_cmd == "log":
            repo.plugins.debug_log()
        elif args.plugins_cmd == "reload":
            repo.plugins.reload()
        else:
            print("vsc: error: invalid syntax for 'vsc plugins'")
            print("usage: vsc plugins [log|reload]")

    else:
        parser.print_help()
