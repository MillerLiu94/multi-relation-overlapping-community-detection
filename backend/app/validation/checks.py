"""Validate the RDF data used by the relational context."""
from rdflib import URIRef
from rdflib.namespace import RDF
from ..generation import vocabulary as v
from ..formal_contexts.tables import attribute_values
from ..ontology.friends import FRIEND_OF

KINDS = {'人物': v.FOAF.Person, '課程': v.AIISO.Course, '社團': v.COMMUNITY}
ATTRIBUTES = {
    v.INTEREST: ('人物', 'interests'), v.EXPERTISE: ('人物', 'expertise'),
    v.FIELD: ('課程', 'fields'), v.DIFFICULTY: ('課程', 'course_difficulty'),
    v.TEACHING_METHOD: ('課程', 'methods'), v.COMMUNITY_TYPE: ('社團', 'community_type'),
    v.THEME: ('社團', 'themes'), v.ACTIVITY: ('社團', 'activities'),
}
DERIVED_PERSON_RELATIONS = (v.EX.sharedCourseWith, v.EX.sharedCommunityWith)
SYMMETRIC_PERSON_RELATIONS = (*DERIVED_PERSON_RELATIONS, FRIEND_OF,
                              v.BLOOD_RELATED_TO, v.BIOLOGICAL_SIBLING_OF)
PERSON_RELATIONS = (*SYMMETRIC_PERSON_RELATIONS, v.BIOLOGICAL_PARENT_OF)
RELATIONS = {
    v.ENROLLED_IN: ('人物', '課程', v.STUDENT),
    v.TEACHES_COURSE: ('人物', '課程', v.TEACHER),
    v.FOAF.member: ('社團', '人物', None),
    **dict.fromkeys(PERSON_RELATIONS, ('人物', '人物', None)),
}


def _has_shared_evidence(graph, predicate, source, target):
    if predicate == v.EX.sharedCourseWith:
        if (source, RDF.type, v.STUDENT) not in graph or (target, RDF.type, v.STUDENT) not in graph:
            return False
        shared = set(graph.objects(source, v.ENROLLED_IN)).intersection(graph.objects(target, v.ENROLLED_IN))
        evidence_type = v.AIISO.Course
    else:
        shared = set(graph.subjects(v.FOAF.member, source)).intersection(graph.subjects(v.FOAF.member, target))
        evidence_type = v.COMMUNITY
    return any((evidence, RDF.type, evidence_type) in graph for evidence in shared)


def validate(graph):
    issues = []
    def add(severity, code, message, **location):
        issues.append({'severity': severity, 'code': code, 'message': message, **location})
    entities = {name: set(graph.subjects(RDF.type, kind)) for name, kind in KINDS.items()}
    for name, members in entities.items():
        if not members:
            add('error', 'empty_type', f'沒有{name}物件', kind=name)
        for entity in sorted(members, key=str):
            if not isinstance(entity, URIRef):
                add('error', 'non_uri', '物件必須使用 URI', entity=str(entity), kind=name)
            if not list(graph.objects(entity, v.FOAF.name)):
                add('warning', 'missing_name', '物件沒有名稱', entity=str(entity), kind=name)
            other = [key for key, values in entities.items() if key != name and entity in values]
            if other:
                add('error', 'overlapping_types', '物件類型互斥', entity=str(entity), kind=name, other_types=other)
    for predicate, (kind, field) in ATTRIBUTES.items():
        allowed = set(attribute_values(field))
        for subject, value in graph.subject_objects(predicate):
            location = {'entity': str(subject), 'predicate': str(predicate), 'value': str(value)}
            if subject not in entities[kind]:
                add('error', 'attribute_subject', f'屬性僅適用於{kind}', **location)
            if value not in allowed:
                add('error', 'attribute_value', '屬性值不在允許範圍', **location)
    for role in (v.STUDENT, v.TEACHER):
        for subject in graph.subjects(RDF.type, role):
            if subject not in entities['人物']:
                add('error', 'role_subject', '身分僅適用於人物', entity=str(subject), value=str(role))
    related = set()
    for predicate, (source_kind, target_kind, role) in RELATIONS.items():
        for source, target in graph.subject_objects(predicate):
            location = {'predicate': str(predicate), 'source': str(source), 'target': str(target)}
            related.update((source, target))
            if source not in entities[source_kind]:
                add('error', 'relation_source', f'關係起點不是存在的{source_kind}', **location)
            if target not in entities[target_kind]:
                add('error', 'relation_target', f'關係終點不是存在的{target_kind}', **location)
            if role and (source, RDF.type, role) not in graph:
                add('error', 'relation_role', '關係起點缺少必要身分', **location, required_role=str(role))
            if predicate not in PERSON_RELATIONS:
                continue
            if source == target:
                add('error', 'person_relation_self', '人物間關係的起點與終點必須不同', **location)
                continue
            if (predicate in SYMMETRIC_PERSON_RELATIONS and str(source) > str(target)
                    and (target, predicate, source) in graph):
                add('error', 'person_relation_duplicate', '同一對人物的對稱關係以兩個方向重複記錄', **location)
            if predicate in DERIVED_PERSON_RELATIONS and not _has_shared_evidence(graph, predicate, source, target):
                add('error', 'person_relation_evidence', '共同關係缺少對應的原始修課或社團成員事實', **location)
    for kind, members in entities.items():
        for entity in sorted(members - related, key=str):
            add('warning', 'unrelated', '物件沒有任何關係', entity=str(entity), kind=kind)
    return issues
