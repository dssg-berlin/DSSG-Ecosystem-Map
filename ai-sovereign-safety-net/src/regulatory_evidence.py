from knowledge_graph import (
    build_graph,
    get_regulatory_rules
)
from regulatory_retriever import RegulatoryRetriever
from approved_citations import approved_for_rule


def retrieve_regulatory_evidence(
    graph,
    retriever,
    check_id,
    assessment_date=None
):
    rules = get_regulatory_rules(
        graph,
        check_id,
        assessment_date
    )

    evidence = []

    for rule in rules:
        query = (
            f"{rule['article']} "
            f"{rule['requirement']}"
        )

        chunks = retriever.search(
            query=query,
            jurisdiction=rule["jurisdiction"],
            source_file=rule["source_file"],
            top_k=3
        )

        evidence.append({
            "rule": rule,
            "retrieved_chunks": chunks,
            "approved_citations": approved_for_rule(rule, retriever.chunks),
            "retrieval_status": (
                "Candidates retrieved"
                if chunks
                else "No evidence retrieved"
            )
        })

    return evidence


if __name__ == "__main__":
    graph = build_graph()
    retriever = RegulatoryRetriever()

    check_id = input(
        "Enter regulatory check ID: "
    ).strip()

    evidence = retrieve_regulatory_evidence(
        graph,
        retriever,
        check_id
    )

    print("\nRegulatory Evidence Retrieval")
    print("Mapped rules:", len(evidence))

    for item in evidence:
        rule = item["rule"]

        print("\n" + "=" * 50)
        print("Rule:", rule["rule_id"])
        print("Jurisdiction:", rule["jurisdiction"])
        print("Article:", rule["article"])
        print("Temporal status:", rule["temporal_status"])
        print("Retrieval:", item["retrieval_status"])

        for chunk in item["retrieved_chunks"]:
            print(
                "Candidate:",
                chunk["chunk_id"],
                "| PDF page:",
                chunk["page_number"],
                "| Score:",
                chunk["relevance_score"]
            )
