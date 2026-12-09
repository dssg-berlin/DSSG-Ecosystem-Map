import json
import networkx as nx
from datetime import date
from pathlib import Path

RULES_FILE = Path(__file__).resolve().parent.parent / 'data' / 'regulatory_rules.json'


def build_graph():
    with open(RULES_FILE, encoding="utf-8") as file:
        checks = json.load(file)

    G = nx.DiGraph()

    for check in checks:
        check_id = check["check_id"]

        G.add_node(
            check_id,
            type="regulatory_check",
            principle=check["principle"]
        )

        for rule in check["rules"]:
            rule_id = rule["rule_id"]

            G.add_node(rule_id, type="legal_rule", **rule)

            G.add_edge(
                check_id,
                rule_id,
                relation="mapped_to"
            )

    return G


def get_regulatory_rules(G, check_id, assessment_date=None):

    if assessment_date is None:
        assessment_date = date.today()

    if check_id not in G:
        return []

    if G.nodes[check_id]["type"] != "regulatory_check":
        return []

    results = []

    for rule_id in G.successors(check_id):
        rule = dict(G.nodes[rule_id])

        applicable_from = date.fromisoformat(
            rule["applicable_from"]
        )

        if assessment_date >= applicable_from:
            status = "In force"
        else:
            status = "Not yet in force"

        rule["temporal_status"] = status

        results.append(rule)

    return results


if __name__ == "__main__":

    G = build_graph()

    print("Nodes:", G.number_of_nodes())
    print("Edges:", G.number_of_edges())

    check_id = input("\nEnter regulatory check ID: ").strip()

    rules = get_regulatory_rules(G, check_id)

    if not rules:
        raise SystemExit("Regulatory check not found.")

    print(f"\nAssessment date: {date.today()}")
    print(f"Regulatory rules for {G.nodes[check_id]['principle']}:")

    for rule in rules:
        print(f"\nJurisdiction: {rule['jurisdiction']}")
        print(f"Source: {rule['legal_source']}")
        print(f"Article: {rule['article']}")
        print(f"Requirement: {rule['requirement']}")
        print(f"Applicability: {rule['applicability']}")
        print(f"Applicable from: {rule['applicable_from']}")
        print(f"Temporal status: {rule['temporal_status']}")
        print(f"Source file: {rule['source_file']}")
