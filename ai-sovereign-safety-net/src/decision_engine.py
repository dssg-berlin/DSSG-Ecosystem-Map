"""Conservative, deterministic assessment of existing pipeline findings.

The MVP has no independently verified legal applicability, exceptions or violation
inputs. Consequently it cannot establish a blocking finding or clear a detected
static finding. Model conclusions never decide the outcome.
"""

PRIORITY = {'Not Passed': 0, 'Insufficient Information': 1, 'Review Required': 2,
            'Passed with Recommendations': 3, 'Passed': 4}
LIMITATIONS = [
    'Assessment is limited to patterns detected by the static analyzer and the mapped rules.',
    'Legal applicability, exceptions and legal reasoning have not been independently established.',
    'A Passed outcome means no findings were detected within the assessed scope; it is not a compliance certification.',
]


def decide(findings, assessment_date, jurisdictions=('EU', 'India')):
    """Return jurisdiction and overall outcomes; no LLM conclusion is used as fact."""
    findings = findings if isinstance(findings, list) else None
    jurisdictions = tuple(jurisdictions)
    recognized_jurisdictions = {'EU', 'India'} | set(jurisdictions)
    outcomes = {}
    for jurisdiction in jurisdictions:
        reasons, finding_ids, rule_ids, questions, actions, future = set(), set(), set(), set(), set(), []
        statuses = []
        if findings is None:
            statuses.append('Insufficient Information')
            reasons.add('FINDINGS_UNAVAILABLE')
            questions.add('Are static analysis findings available?')
        else:
            for finding in findings:
                if not isinstance(finding, dict):
                    statuses.append('Insufficient Information')
                    reasons.add('INVALID_FINDING')
                    continue
                fid = finding.get('check_id')
                rules = finding.get('regulatory_rules')
                if not isinstance(rules, list) or not rules:
                    statuses.append('Insufficient Information')
                    reasons.add('RULE_MAPPING_MISSING')
                    if isinstance(fid, str): finding_ids.add(fid)
                    questions.add('Which regulatory rules apply to the detected finding?')
                    continue
                for rule in rules:
                    if not isinstance(rule, dict):
                        code, target = 'INVALID_RULE_ENTRY', None
                    elif not isinstance(rule.get('jurisdiction'), str) or rule['jurisdiction'] not in recognized_jurisdictions:
                        code, target = 'UNKNOWN_RULE_JURISDICTION', None
                    elif not isinstance(rule.get('rule_id'), str) or not rule['rule_id'].strip():
                        code, target = 'RULE_ID_MISSING', rule['jurisdiction']
                    else:
                        continue
                    # Unknown provenance cannot safely be assigned to one jurisdiction.
                    if target is None or target == jurisdiction:
                        statuses.append('Insufficient Information')
                        reasons.add(code)
                        if isinstance(fid, str): finding_ids.add(fid)
                        questions.add('What is the correct rule ID and jurisdiction for the detected finding?')
                relevant = [r for r in rules if isinstance(r, dict) and r.get('jurisdiction') == jurisdiction
                            and isinstance(r.get('rule_id'), str) and r['rule_id'].strip()]
                if not relevant:
                    continue
                if isinstance(fid, str): finding_ids.add(fid)
                statuses.append('Review Required')
                reasons.add('STATIC_FINDING_REQUIRES_REVIEW')
                questions.add('Does the detected pattern fall within the rule applicability conditions?')
                actions.add('Review the detected finding, applicability, safeguards and any relevant exceptions.')
                for rule in relevant:
                    rid = rule.get('rule_id')
                    if isinstance(rid, str): rule_ids.add(rid)
                    temporal = rule.get('temporal_status')
                    if temporal == 'Not yet in force':
                        reasons.add('FUTURE_OBLIGATION')
                        future.append({'finding_id': fid, 'rule_id': rid,
                                       'applicable_from': rule.get('applicable_from'),
                                       'requirement': rule.get('requirement'),
                                       'applicability': rule.get('applicability')})
                        questions.add('Will the future rule apply to the detected finding when effective?')
                        actions.add('Review preparedness for mapped future obligations and their applicability.')
                    elif temporal != 'In force':
                        statuses.append('Insufficient Information')
                        reasons.add('TEMPORAL_STATUS_MISSING')
                        questions.add('What is the temporal status of the mapped rule?')
                if 'llm_analysis' in finding:
                    llm = finding['llm_analysis']
                    if not isinstance(llm, dict) or llm.get('status') != 'success':
                        reasons.add('LLM_ANALYSIS_UNAVAILABLE')
                    validation = finding.get('citation_validation')
                    if not isinstance(validation, dict) or validation.get('status') != 'valid_citations':
                        reasons.add('CITATION_VALIDATION_UNRESOLVED')
                    else:
                        reasons.add('LEGAL_REASONING_UNVALIDATED')
                else:
                    reasons.add('OFFLINE_STATIC_FINDING')
        if not statuses:
            statuses.append('Passed')
            reasons.add('NO_FINDINGS_IN_ASSESSED_SCOPE')
        outcomes[jurisdiction] = {
            'assessment_date': str(assessment_date),
            'decision_status': min(statuses, key=PRIORITY.get),
            'reason_codes': sorted(reasons), 'supporting_finding_ids': sorted(finding_ids),
            'supporting_rule_ids': sorted(rule_ids), 'unresolved_questions': sorted(questions),
            'recommended_actions': sorted(actions), 'future_regulatory_obligations': future,
            'assessment_limitations': LIMITATIONS.copy(),
        }
    if not outcomes:
        overall_status = 'Insufficient Information'
        overall_reasons = ['JURISDICTIONS_UNAVAILABLE']
    else:
        overall_status = min((o['decision_status'] for o in outcomes.values()), key=PRIORITY.get)
        overall_reasons = sorted({r for o in outcomes.values() for r in o['reason_codes']})
    overall = {'assessment_date': str(assessment_date), 'decision_status': overall_status,
               'reason_codes': overall_reasons,
               'supporting_finding_ids': sorted({x for o in outcomes.values() for x in o['supporting_finding_ids']}),
               'supporting_rule_ids': sorted({x for o in outcomes.values() for x in o['supporting_rule_ids']}),
               'unresolved_questions': sorted({x for o in outcomes.values() for x in o['unresolved_questions']}),
               'recommended_actions': sorted({x for o in outcomes.values() for x in o['recommended_actions']}),
               'future_regulatory_obligations': [x for o in outcomes.values() for x in o['future_regulatory_obligations']],
               'assessment_limitations': LIMITATIONS.copy()}
    return {'assessment_date': str(assessment_date), 'jurisdictions': outcomes, 'overall': overall}
