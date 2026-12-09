import ast
import re
import sys

# Potential personal data indicators
PII_FIELDS = {
    "email",
    "phone",
    "phone_number",
    "name",
    "first_name",
    "last_name",
    "full_name",
    "address",
    "date_of_birth",
    "passport_number",
    "credit_card",
    "ip_address",
    "user_id"
}

LOG_METHODS = {
    "debug",
    "info",
    "warning",
    "error",
    "critical",
    "exception",
    "log"
}


def analyze_code(source_code):
    findings = []

    # Parse source code without executing it
    tree = ast.parse(source_code)

    for node in ast.walk(tree):

        if not isinstance(node, ast.Call):
            continue

        is_logging = (
            isinstance(node.func, ast.Attribute)
            and node.func.attr in LOG_METHODS
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in {"logger", "logging", "log"}
        )

        if not is_logging:
            continue

        detected_fields = set()

        for argument in node.args + node.keywords:
            for element in ast.walk(argument):

                if isinstance(element, ast.Attribute):
                    field = element.attr.lower()

                elif isinstance(element, ast.Name):
                    field = element.id.lower()

                else:
                    continue

                if field in PII_FIELDS:
                    detected_fields.add(field)

        if detected_fields:
            findings.append({
                "check_id": "RC03-004",
                "line": node.lineno,
                "risk": "Potential unmasked PII logging",
                "pii_fields": sorted(detected_fields),
                "evidence_level": "Code-supported"
            })

    return findings


if __name__ == "__main__":

    # Read an external file or use a synthetic example
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as file:
            source_code = file.read(100001)
    else:
        source_code = """
logger.info("Application started")
logger.info(f"User email: {user.email}")
logger.warning(f"Phone: {user.phone_number}")
"""

    if len(source_code) > 100000:
        raise SystemExit("Source code exceeds size limit.")

    try:
        findings = analyze_code(source_code)
    except SyntaxError:
        raise SystemExit("Invalid Python source code.")

    print("Static Code Analysis")
    print("Potential findings:", len(findings))

    for finding in findings:
        print("\nRegulatory check:", finding["check_id"])
        print("Line:", finding["line"])
        print("Risk:", finding["risk"])
        print("PII fields:", ", ".join(finding["pii_fields"]))
        print("Evidence level:", finding["evidence_level"])
