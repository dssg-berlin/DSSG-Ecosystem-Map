from datetime import date
from code_analyzer import analyze_code
from knowledge_graph import build_graph, get_regulatory_rules
from decision_engine import decide

import sys


def audit_code(source_code, assessment_date=None, llm=False, api_key=None):

    if assessment_date is None:
        assessment_date = date.today()

    if len(source_code) > 100000:
        raise ValueError("Source code exceeds size limit.")

    G = build_graph()

    findings = analyze_code(source_code)

    if llm and findings:
        print('Retrieving regulatory evidence...', file=sys.stderr, flush=True)
        from regulatory_retriever import RegulatoryRetriever
        from regulatory_evidence import retrieve_regulatory_evidence
        from llm_analyzer import analyze_finding
        from citation_validator import validate_citations
        retriever = RegulatoryRetriever()

    for finding in findings:

        finding["regulatory_rules"] = get_regulatory_rules(
            G,
            finding["check_id"],
            assessment_date
        )

        if llm:
            evidence = retrieve_regulatory_evidence(G, retriever, finding['check_id'], assessment_date)
            finding['regulatory_evidence'] = evidence
            print('Requesting preliminary IRAC analysis...', file=sys.stderr, flush=True)
            if api_key:
                finding['llm_analysis'] = analyze_finding(finding, evidence, assessment_date, api_key=api_key)
            else:
                finding['llm_analysis'] = analyze_finding(finding, evidence, assessment_date)
            finding['citation_validation'] = validate_citations(finding['llm_analysis'], evidence)
            print('IRAC request finished.', file=sys.stderr, flush=True)

    return {
        "assessment_date": str(assessment_date),
        "execution_mode": "LLM" if llm else "Offline",
        "potential_findings": len(findings),
        "findings": findings,
        "decision": decide(findings, assessment_date)
    }


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description='Preliminary regulatory assessment')
    parser.add_argument('file', nargs='?', help='Python source file to inspect without executing')
    parser.add_argument('--llm', action='store_true', help='Request unvalidated IRAC analysis')
    parser.add_argument('--report', metavar='PATH', help='Write a Markdown report to PATH; use - for stdout')
    args = parser.parse_args()
    if args.file:
        with open(args.file, encoding="utf-8") as file:
            source_code = file.read(100001)
    else:
        source_code = """
logger.info("Application started")
logger.info(f"User email: {user.email}")
"""

    try:
        print('Analyzing code and mapping regulatory rules...', file=sys.stderr, flush=True)
        report = audit_code(source_code, llm=args.llm)
    except (SyntaxError, ValueError):
        raise SystemExit("Invalid or unsupported source code.")

    if args.report:
        from report_generator import render_report
        markdown = render_report(report)
        if args.report == '-':
            print(markdown, end='')
        else:
            from pathlib import Path
            Path(args.report).write_text(markdown, encoding='utf-8')
            print(f'Report saved to {args.report}', file=sys.stderr)
        raise SystemExit(0)

    print("AI SOVEREIGN SAFETY NET")
    print("Preliminary Regulatory Risk Assessment")
    print("Assessment date:", report["assessment_date"])
    print("Potential findings:", report["potential_findings"])

    for finding in report["findings"]:

        print("\n" + "=" * 50)
        print("Regulatory check:", finding["check_id"])
        print("Code line:", finding["line"])
        print("Risk:", finding["risk"])
        print("PII fields:", ", ".join(finding["pii_fields"]))
        print("Evidence level:", finding["evidence_level"])

        if args.llm:
            print('\nRetrieved candidates and approved citation excerpts:')
            print(json.dumps(finding['regulatory_evidence'], indent=2, ensure_ascii=False))
            print('\nLLM analysis (UNVALIDATED):')
            print(json.dumps(finding['llm_analysis'], indent=2, ensure_ascii=False))
            print('\nCitation validation (legal reasoning not validated):')
            print(json.dumps(finding['citation_validation'], indent=2, ensure_ascii=False))

        print("\nRelevant regulatory provisions:")

        for rule in finding["regulatory_rules"]:

            print(f"\nJurisdiction: {rule['jurisdiction']}")
            print(f"Source: {rule['legal_source']}")
            print(f"Article: {rule['article']}")
            print(f"Requirement: {rule['requirement']}")
            print(f"Applicability: {rule['applicability']}")
            print(f"Temporal status: {rule['temporal_status']}")
            print(f"Applicable from: {rule['applicable_from']}")
            print(f"Source file: {rule['source_file']}")

    print('\nDeterministic decision:')
    print(json.dumps(report['decision'], indent=2, ensure_ascii=False))
    print("\n" + "=" * 50)
    print("Preliminary assessment only.")
    print("Potential findings require further validation.")
    print("No legal compliance certification is provided.")
