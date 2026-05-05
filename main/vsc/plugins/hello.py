name = "hello"
help = "Print a greeting message"


def register(cmd):

    cmd.add_argument("--name", default="world", help="Name to greet")

def run(args, repo):

    print(f"Hello, {args.name}!")
