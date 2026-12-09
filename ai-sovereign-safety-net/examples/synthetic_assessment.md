# Preliminary Regulatory Assessment

**Assessment date:** 2026-12-09
**Execution mode:** Offline

## Overall deterministic assessment

**Review Required**

Reason codes: FUTURE_OBLIGATION, OFFLINE_STATIC_FINDING, STATIC_FINDING_REQUIRES_REVIEW

## Summary

- Detected findings: 1
- Distinct mapped provisions: 4
- Citation validation: 0 valid, 0 unresolved, 1 not assessed

## Jurisdiction assessments

### EU

**Review Required**

Reason codes: OFFLINE_STATIC_FINDING, STATIC_FINDING_REQUIRES_REVIEW

### India

**Review Required**

Reason codes: FUTURE_OBLIGATION, OFFLINE_STATIC_FINDING, STATIC_FINDING_REQUIRES_REVIEW

## Findings and provisions

### Finding 1: RC03-004

- Code line: 3
- Risk: Potential unmasked PII logging
- PII field labels: email
- Evidence level: Code-supported
- Citation validation: not assessed

#### EU-GDPR-5-1-c (EU)

- Provision: GDPR, 5(1)(c)
- Requirement: Personal data must be limited to what is necessary for the processing purpose.
- Applicability: Processing of personal data within the scope of GDPR.
- Temporal status: In force; applicable from 2018-05-25

Selected approved excerpt (source: regulatory_sources/EU/GDPR.pdf, page 35, chunk GDPR-p35-c2):

> (c) adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed (‘data minimisation’);

#### EU-GDPR-32-1 (EU)

- Provision: GDPR, 32(1)
- Requirement: Controllers and processors must implement technical and organisational security measures appropriate to the risk.
- Applicability: Controllers and processors subject to GDPR.
- Temporal status: In force; applicable from 2018-05-25

Selected approved excerpt (source: regulatory_sources/EU/GDPR.pdf, page 51, chunk GDPR-p51-c3):

> the controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (a) the pseudonymisation and encryption of personal data;

#### IN-DPDP-8-5 (India)

- Provision: DPDP Act 2023, Section 8(5)
- Requirement: Data Fiduciaries must protect personal data by taking reasonable security safeguards to prevent personal data breaches.
- Applicability: Data Fiduciaries subject to the DPDP Act.
- Temporal status: Not yet in force; applicable from 2027-05-13

Selected approved excerpt (source: regulatory_sources/India/DPDP_Act_2023.pdf, page 7, chunk DPDP_Act_2023-p7-c3):

> (5) A Data Fiduciary shall protect personal data in its possession or under its control, including in respect of any processing undertaken by it or on its behalf by a Data Processor, by taking reasonable security safeguards to prevent personal data breach.

#### IN-DPDP-RULE-6 (India)

- Provision: DPDP Rules 2025, Rule 6
- Requirement: Reasonable security safeguards must include appropriate data security measures such as encryption, masking, obfuscation or tokenisation, together with applicable access controls and other safeguards.
- Applicability: Data Fiduciaries subject to the applicable security safeguard requirements.
- Temporal status: Not yet in force; applicable from 2027-05-13

Selected approved excerpt (source: regulatory_sources/India/DPDP_Rules_2025.pdf, page 26, chunk DPDP_Rules_2025-p26-c1):

> appropriate data security measures, such as securing of personal data through encryption, obfuscation, masking or the use of virtual tokens mapped to that personal data;

#### Preliminary IRAC analysis

**Legally unvalidated. Citation checks do not validate legal reasoning.**

Not requested in offline mode.

## Unresolved questions

- Does the detected pattern fall within the rule applicability conditions?
- Will the future rule apply to the detected finding when effective?

## Recommended actions

- Review preparedness for mapped future obligations and their applicability.
- Review the detected finding, applicability, safeguards and any relevant exceptions.

## Future regulatory obligations

- IN-DPDP-8-5, applicable from 2027-05-13: Data Fiduciaries must protect personal data by taking reasonable security safeguards to prevent personal data breaches. Applicability: Data Fiduciaries subject to the DPDP Act.
- IN-DPDP-RULE-6, applicable from 2027-05-13: Reasonable security safeguards must include appropriate data security measures such as encryption, masking, obfuscation or tokenisation, together with applicable access controls and other safeguards. Applicability: Data Fiduciaries subject to the applicable security safeguard requirements.

These entries are future obligations according to supplied metadata; they are not current violations.

## Limitations and disclaimer

- Assessment is limited to patterns detected by the static analyzer and the mapped rules.
- Legal applicability, exceptions and legal reasoning have not been independently established.
- A Passed outcome means no findings were detected within the assessed scope; it is not a compliance certification.
- Approved excerpts are selected passages and may not contain the complete provision.
- This preliminary assessment is not legal advice or a certification of compliance.
