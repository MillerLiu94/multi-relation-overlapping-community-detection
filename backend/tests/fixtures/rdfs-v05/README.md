# Independent RDFS acceptance fixture, Section 1 v0.5

This folder keeps the hand-authored input separate from the fixed acceptance schema and the saved stage results. `schema-v0.5.ttl` is the independent v0.5 acceptance schema from Section 6.4; it is not the production schema selected by the inference module. `raw.ttl` has exactly eight asserted triples and deliberately declares only B as `ex:Student` and Group1 as `foaf:Group`.

## Recompute the instance-level reference

From `backend/`, install the fixture test dependencies with `python -m pip install -r requirements-rdfs-fixture.txt`, then run `python -m pytest tests/test_rdfs_v05_fixture.py`. The test runs the project validator on the raw graph for T10 and uses OWL-RL `RDFS_Semantics` with axiomatic and datatype triples enabled for the full standard closure. It then applies the two explicit R1/R2 rules and runs the same RDFS closure again. This is an acceptance reference, not the product inference workflow.

Saved outputs include `raw-check-results.json` (the executed T10 finding), `standard-rdfs-full-delta.ttl` (all 450 first-stage RDFS additions), `standard-rdfs-delta.ttl` (9 required case facts), `schema-rdfs-delta.ttl` (7 non-reflexive candidate hierarchy facts), `custom-rules-delta.ttl` (4 directional triples for two symmetric pairs), and `post-rules-rdfs-delta.ttl` (3 second-stage additions). T07 records the complete final delta: 457 triples, with a 487-triple final closure. A-to-B `ex:personRelation` is already present after the first RDFS stage and is not counted again; B-to-A is newly inferred after R1/R2.

## T01–T10 reference

`expected-results.json` records the raw check and standard RDFS result separately, and repeats the T01–T06 contract as `required`／`forbidden` fact lists tagged with the stage they apply to (`standard_rdfs`, `custom_rules`, `post_rules_rdfs`). `tests/test_rdfs_v05_stages.py` recomputes those three stages and checks every listed fact, so the contract cannot drift from the saved closure. T01–T03 cover subclass, domain/range, and the sibling-to-kinship hierarchy. T04 lists facts standard RDFS must not add: common-course or common-group relations, friendship, or the inverse sibling edge. T05 records R1 (`ex:sharedCourseWith`) with Course1 evidence and R2 (`ex:sharedCommunityWith`) with Group1 evidence; T excludes from both, and no self-pair is emitted. T06 records the second RDFS closure. T07 records preservation, rerun equivalence, and the full closure delta count. T08 shows R1/R2/R4 weights 1/2/5 and distance 1/8. T09 fixes the objects and columns for type and relation comparisons; `foaf:member` remains Group1 → person in RDF and is read in reverse in the membership table. T10 is computed by the raw data validator and records A's missing student type before inference.

The six existing context tables remain `people`, `courses`, `communities`, `enrollment`, `teaching`, and `membership`, as detailed in `.scratch/dataset-generator/vocabulary-inventory.md`. R1/R2 and R4 are downstream relationship references, not new base context tables. FOAF and AIISO external definitions are not fetched or validated by this fixture.

## Stage-weight acceptance input

`standard-acceptance.ttl` is the tracked ten-triple input used by the backend stage-weight tests and the frontend stage-weight regression. It keeps the same `test:` IRIs as `raw.ttl` and adds `A rel:friendOf T` plus `T ex:biologicalParentOf B`. The product inference job still applies `standard-rdfs-v1.ttl`, not `schema-v0.5.ttl`; this file replaces the cleaned `data/datasets/rdfsV05acceptance.ttl` dependency for tests.
