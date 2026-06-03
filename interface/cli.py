import argparse


def create_cli():
    parser = argparse.ArgumentParser(prog="jql")

    parser.add_argument("-q", "--query")
    parser.add_argument("-f", "--file", default="data/sample.json")
    parser.add_argument("--format", default="table")
    parser.add_argument("--demo", action="store_true")

    return parser