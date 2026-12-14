# CareerIntel – O*NET and ESCO Taxonomy Research

Research date: 14 December 2026

## 1. Purpose

CareerIntel may use occupational taxonomies to normalize job titles,
skills and responsibilities. Taxonomies are reference resources.
They do not prove that an individual possesses a skill, qualification
or work experience.

## 2. O*NET

O*NET is a US occupational information resource maintained by the
National Center for O*NET Development.

Relevant information includes:
- Occupation titles and descriptions
- Essential and transferable skills
- Software skills and technology skills
- Tasks and work activities
- Knowledge, abilities and work styles

Access formats include CSV, JSON, Excel, SQL-compatible database
downloads, RDF and web services.

Current database identified during research: O*NET 31.0.

Official resources:
- https://www.onetcenter.org/database.html
- https://services.onetcenter.org/about
- https://services.onetcenter.org/reference/start/overview

The database is available under Creative Commons Attribution 4.0,
subject to the resource's stated exceptions and attribution conditions.

## 3. ESCO

ESCO means European Skills, Competences, Qualifications and Occupations.
It is developed by the European Commission.

Relevant information includes:
- Occupation concepts and descriptions
- Skills and competences
- Knowledge concepts
- Relationships between occupations and skills
- Multilingual preferred and alternative labels
- Stable concept URIs

Access formats include CSV, RDF/Turtle, ODS and JSON-LD.
ESCO also provides web-service and local APIs.

Current classification identified during research: ESCO v1.2.1.

Official resources:
- https://esco.ec.europa.eu/en/about-esco/what-esco
- https://esco.ec.europa.eu/en/use-esco/download
- https://esco.ec.europa.eu/en/use-esco/use-esco-services-api
- https://esco.ec.europa.eu/en/classification

## 4. O*NET and ESCO comparison

O*NET is primarily oriented toward the US labour market.
ESCO is designed to support the European labour market and
multilingual interoperability.

Both can support:
- Job title normalization
- Skill vocabulary normalization
- Occupation-to-skill mapping
- Career search and job matching
- Standardized labels for career evidence

The European Commission publishes an official O*NET–ESCO
occupation crosswalk:
https://esco.ec.europa.eu/en/use-esco/other-crosswalks

A crosswalk is a mapping aid, not proof that two occupation
concepts are perfectly equivalent.

## 5. Proposed CareerIntel integration

Future integration should:

1. Preserve the candidate's original claim statement.
2. Suggest matching O*NET or ESCO concepts.
3. Store the taxonomy name, version and concept identifier.
4. Keep the original evidence source and quoted span.
5. Allow the user or reviewer to accept or reject a suggestion.
6. Never infer missing experience or qualifications.
7. Never treat a taxonomy match as verification or approval.

## 6. Round 2 scope decision

Taxonomy integration is research and future enhancement only.
The current Round 2 implementation remains PostgreSQL-based.
No O*NET or ESCO API integration is claimed as implemented.

## 7. References

- O*NET Database: https://www.onetcenter.org/database.html
- O*NET Web Services: https://services.onetcenter.org/about
- ESCO classification: https://esco.ec.europa.eu/en/classification
- ESCO downloads: https://esco.ec.europa.eu/en/use-esco/download
- ESCO API: https://esco.ec.europa.eu/en/use-esco/use-esco-services-api
- O*NET–ESCO crosswalk:
  https://esco.ec.europa.eu/en/use-esco/other-crosswalks
