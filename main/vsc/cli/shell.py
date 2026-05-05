import argparse
from pathlib import Path
from vsc.core.repo import Repository


def main():
    parser = argparse.ArgumentParser(prog="vsc")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("init")
    subparsers.add_parser("status")

    commit_parser = subparsers.add_parser("commit")
    commit_parser.add_argument("-m", "--message", required=True)

    checkout_parser = subparsers.add_parser("checkout")
    checkout_parser.add_argument("target")

    plugins_parser = subparsers.add_parser("plugins")
    plugins_sub = plugins_parser.add_subparsers(dest="plugins_cmd")
    plugins_sub.add_parser("log")
    plugins_sub.add_parser("reload")

    repo = Repository(Path("."))

    for plugin in repo.plugins.command_plugins:
        cmd = subparsers.add_parser(plugin.name, help=getattr(plugin, "help", ""))
        plugin.register(cmd)

    args = parser.parse_args()

    if args.command == "init":
        repo.init()

    elif args.command == "status":
        st = repo.status()
        print("On branch main\n")
        if not st["modified"] and not st["staged"]:
            print("nothing to commit, working tree clean")

    elif args.command == "commit":
        repo.commit(args.message)

    elif args.command == "checkout":
        repo.checkout(args.target)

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
        print(f"vsc: error: unknown command '{args.command}'")
