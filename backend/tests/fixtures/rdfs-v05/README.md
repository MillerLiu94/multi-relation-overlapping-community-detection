# Independent RDFS acceptance fixture, Section 1 v0.5

This folder keeps the hand-authored input separate from the fixed acceptance schema and the saved stage results. `schema-v0.5.ttl` is the independent v0.5 acceptance schema from Section 6.4; it is not the production schema selected by the inference module. `raw.ttl` has exactly eight asserted triples and deliberately declares only B as `ex:Student` and Group1 as `foaf:Group`.

## Recompute the instance-level reference

From `backend/`, install the test runner with `python -m pip install pytest`, then run `python -m pytest tests/test_rdfs_v05_fixture.py`. The fixture check applies the standard RDFS rules needed by this example (domain, range, subclass, subproperty, and their transitive closure). It excludes generic RDF/RDFS vocabulary axioms and universal `rdfs:Resource` typing from saved results. It then applies the two explicit R1/R2 rules and runs the same RDFS closure again. This is an acceptance reference, not the product inference workflow.

Saved outputs are `schema-rdfs-delta.ttl` (8 transitive schema facts), `standard-rdfs-delta.ttl` (9 case facts), `custom-rules-delta.ttl` (4 directional triples for two symmetric pairs), and `post-rules-rdfs-delta.ttl` (5 case facts). The JSON records checks separately from counts; the 26 cumulative new triples are 8 + 9 + 4 + 5. Of these, 18 are case-instance facts. A-to-B `ex:personRelation` is already present after the first RDFS stage and is not counted again; B-to-A is newly inferred after R1/R2.

## T01–T10 reference

`expected-results.json` records the raw check and the standard RDFS result separately. T01–T03 cover subclass, domain/range, and the sibling-to-kinship hierarchy. T04 lists facts standard RDFS must not add: common-course or common-group relations, friendship, or the inverse sibling edge. T05 records R1 (`ex:coStudiesWith`) with Course1 evidence and R2 (`ex:sharesGroupWith`) with Group1 evidence; T excludes from both, and no self-pair is emitted. T06 records the second RDFS closure. T07 records preservation, rerun equivalence, and the complete scoped delta count. T08 shows R1/R2/R4 weights 1/2/5 and distance 1/8. T09 fixes the objects and columns for type and relation comparisons; `foaf:member` remains Group1 → person in RDF and is read in reverse in the membership table. T10 records A's missing student type in the raw input and its inferred type.

The six existing context tables remain `people`, `courses`, `communities`, `enrollment`, `teaching`, and `membership`, as detailed in `.scratch/dataset-generator/vocabulary-inventory.md`. R1/R2 and R4 are downstream relationship references, not new base context tables. FOAF and AIISO external definitions are not fetched or validated by this fixture.
